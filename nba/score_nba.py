"""Score every NBA game in the next 7 days, 0-100, and write output/nba_matches_ranked.json.

  python nba/score_nba.py            # reads output/nba_raw.json (written by fetch_nba.py)

Same rules as football: each signal 0-1, weighted by the game's profile (regular season, NBA Cup
knockout, playoffs; every profile sums to 120), plus a stage bonus, scaled by scale.reference and
capped at 100. A signal with no data scores 0 and is left out of the story; nothing is invented.
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PARIS = ZoneInfo("Europe/Paris")
NOTSTARTED = {"STATUS_SCHEDULED"}
CUP_KO = ("quarterfinal", "semifinal", "final", "championship")


def clamp(x):
    return max(0.0, min(1.0, x))


def scale(x, lo, hi):
    return clamp((x - lo) / (hi - lo)) if hi > lo else 0.0


def load_teams():
    rows = json.loads((ROOT / "nba" / "data" / "teams.json").read_text(encoding="utf-8"))["teams"]
    return {"id": {t["espn_id"]: t for t in rows}, "abbr": {t["abbr"]: t for t in rows},
            "name": {t["name"].lower(): t for t in rows}}


def load_list(name, cfg, now):
    """A weekly list (MVP ladder, power rankings), or empty when missing, undated or older than max_age_days."""
    path = ROOT / "nba" / "data" / name
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        age = (now.date() - datetime.fromisoformat(data["published"]).date()).days
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return data.get("entries", []) if 0 <= age <= cfg["weekly_lists"]["max_age_days"] else []


def fresh_injuries(injuries, now, cfg):
    """Drop day-to-day style entries older than injury.max_age_days (usually forgotten). "Out" entries stay however
    old, since long injuries are listed once. An entry with no usable date is kept."""
    limit, out = cfg["injury"]["max_age_days"], {}
    for tid, rows in injuries.items():
        keep = []
        for r in rows:
            try:
                age = (now - datetime.fromisoformat(str(r["date"]).replace("Z", "+00:00"))).days
            except (KeyError, ValueError, TypeError):
                age = 0
            if age <= limit or str(r.get("status") or "").lower() in ("out", "suspension", "injured reserve"):
                keep.append(r)
        out[tid] = keep
    return out


def team_in_text(reg, text):
    """The club a free-text team name points to ("the Boston Celtics", "Celtics"), or None."""
    low = (text or "").lower()
    for t in reg["id"].values():
        if t["name"].lower() in low or re.search(r"\b" + re.escape(t["name"].split()[-1].lower()) + r"\b", low):
            return t
    return None


def load_trades():
    try:
        return json.loads((ROOT / "output" / "nba_trades.json").read_text(encoding="utf-8")).get("trades", [])
    except (OSError, ValueError):
        return []


def find_team(reg, side):
    return reg["id"].get(side["id"]) or reg["abbr"].get(side.get("abbr")) or reg["name"].get((side.get("name") or "").lower())


def profile_for(game):
    """regular | cup_knockout | playoffs, from the season type and the ESPN game note."""
    note = (game.get("note") or "").lower()
    if game.get("season_type") == 3 and "play-in" not in note:
        return "playoffs"
    if "nba cup" in note and any(k in note for k in CUP_KO):
        return "cup_knockout"
    return "regular"


def record_wins(rec):
    try:
        return int(str(rec).split("-")[0])
    except (ValueError, IndexError):
        return None


def injury_factor(player, injuries, cfg):
    status = next((i.get("status") for i in injuries if i.get("player") == player), None)
    if not status:
        return 1.0, None
    low = status.lower()
    return (cfg["injury"]["out_factor"] if low in ("out", "suspension") else cfg["injury"]["day_to_day_factor"]), status


def star_value(side, injuries, cfg, ladder):
    """(value 0-1, (player, text, status) or None): the team's best star, discounted by his injury status.
    A star is the points leader (scaled by scoring average) or a player on the MVP ladder (top 10)."""
    s = cfg["signals"]["stars"]
    best = (0.0, None)
    lead = (side.get("leaders") or {}).get("points") or (side.get("leaders") or {}).get("pointsPerGame") or {}
    if lead.get("value") is not None and lead.get("player"):
        f, status = injury_factor(lead["player"], injuries, cfg)
        best = (scale(lead["value"], s["points_floor"], s["points_star"]) * f, (lead["player"], f"{lead['value']:.0f} ppg", status))
    for e in ladder:
        if e.get("team") == side.get("name"):
            f, status = injury_factor(e["player"], injuries, cfg)
            v = max(0.0, s["ladder_top_value"] - (e["rank"] - 1) * s["ladder_step"]) * f
            if v > best[0]:
                best = (v, (e["player"], f"#{e['rank']} on the MVP ladder", status))
    return best


def signals(game, st, injuries, teams, rivalry, cfg, prof, lists):
    """{signal: (value 0-1, reason or None)} for one game."""
    sg = cfg["signals"]
    h, a = game["home"], game["away"]
    hs, as_ = st.get(h["id"], {}), st.get(a["id"], {})
    out = {}
    # stakes
    if prof != "regular":
        out["stakes"] = (1.0, game.get("note") or ("Playoff game" if prof == "playoffs" else None))
    elif hs.get("seed") and as_.get("seed"):
        def band(seed):
            return 1.0 if seed <= sg["stakes"]["seed_cutoff"] else 0.6 if seed <= sg["stakes"]["playin_cutoff"] else 0.1
        v = (band(hs["seed"]) + band(as_["seed"])) / 2
        both_top = hs["seed"] <= sg["stakes"]["seed_cutoff"] and as_["seed"] <= sg["stakes"]["seed_cutoff"]
        out["stakes"] = (v, f"#{int(hs['seed'])} v #{int(as_['seed'])} in the conference" if v >= 0.6 else None)
        if both_top:
            out["stakes"] = (v, f"Top-{sg['stakes']['seed_cutoff']} seeds meet: #{int(hs['seed'])} v #{int(as_['seed'])}")
    else:
        out["stakes"] = (0.0, None)
    # quality: combined win percentage, blended with the weekly power rankings when we have them
    q = sg["quality"]
    ranks = {e["team"]: e["rank"] for e in lists["power"]}
    pr = [ranks.get(h.get("name")), ranks.get(a.get("name"))]
    if hs.get("win_pct") is not None and as_.get("win_pct") is not None:
        v = scale((hs["win_pct"] + as_["win_pct"]) / 2, q["floor_win_pct"], q["top_win_pct"])
        reason = f"Records {h['record'] or '?'} v {a['record'] or '?'}" if h.get("record") and a.get("record") else None
        if None not in pr:
            pv = ((30 - pr[0]) + (30 - pr[1])) / 58
            v = (1 - q["power_rank_share"]) * v + q["power_rank_share"] * clamp(pv)
            reason = f"Power rankings #{pr[0]} v #{pr[1]}"
        out["quality"] = (v, reason)
    else:
        out["quality"] = (0.0, None)
    # stars
    sv = [star_value(side, injuries.get(side["id"], []), cfg, lists["ladder"]) for side in (h, a)]
    names = [f"{x[1][0]} ({x[1][1]}{', ' + x[1][2] if x[1][2] else ''})" for x in sv if x[1] and x[0] > 0.5]
    out["stars"] = (sum(x[0] for x in sv) / 2, "Stars: " + " and ".join(names) if names else None)
    # closeness: spread if listed, else records
    if game.get("spread") is not None:
        out["closeness"] = (clamp(1 - abs(game["spread"]) / sg["closeness"]["spread_zero_points"]),
                            "Expected to be tight" if abs(game["spread"]) <= 4 else None)
    elif hs.get("win_pct") is not None and as_.get("win_pct") is not None:
        gap = abs(hs["win_pct"] - as_["win_pct"])
        out["closeness"] = (clamp(1 - gap / 0.4), "Evenly matched" if gap < 0.1 else None)
    else:
        out["closeness"] = (0.0, None)
    # form: last-10 wins
    f = sg["form"]
    l10 = [record_wins(hs.get("l10")), record_wins(as_.get("l10"))]
    if None not in l10:
        out["form"] = (scale(sum(l10) / 2, f["l10_floor"], f["l10_top"]), f"Last 10: {hs['l10']} v {as_['l10']}")
    else:
        out["form"] = (0.0, None)
    # rivalry (hand-built file)
    r = rivalry.get(frozenset((teams[0]["name"], teams[1]["name"]))) if None not in teams else None
    tier_val = {1: 1.0, 2: 0.7, 3: 0.4}
    out["rivalry"] = (tier_val.get(r["tier"], 0.0), f"{teams[0]['name'].split()[-1]} v {teams[1]['name'].split()[-1]} rivalry") if r else (0.0, None)
    # style: expected game total (bookmaker line, else points for + against)
    s = sg["style"]
    total = game.get("over_under")
    if total is None and None not in (hs.get("points_for"), hs.get("points_against"), as_.get("points_for"), as_.get("points_against")):
        total = (hs["points_for"] + hs["points_against"] + as_["points_for"] + as_["points_against"]) / 2
    out["style"] = (scale(total, s["total_floor"], s["total_top"]), "High scoring expected" if total and total >= s["total_top"] - 8 else None) if total else (0.0, None)
    out["former_team"] = former_team(game, teams, injuries, cfg, lists)
    out["surprise"] = surprise(game, st, cfg, lists)
    return out


def former_team(game, teams, injuries, cfg, lists):
    """A player who changed clubs by trade meets the club he left. Only trades that name both clubs count
    (nba/fetch_trades.py); a player listed Out does not count. Star players (points leader or MVP ladder) score
    full value, the rest the rotation value."""
    c = cfg["signals"]["former_team"]
    if None in teams:
        return 0.0, None
    best = (0.0, None)
    for side, other in ((game["home"], teams[1]), (game["away"], teams[0])):
        me = teams[0] if side is game["home"] else teams[1]
        for t in lists.get("trades", []):
            if t.get("new") != me["name"] or t.get("old") != other["name"]:
                continue
            if any(i.get("player") == t["player"] and str(i.get("status") or "").lower() in ("out", "suspension")
                   for i in injuries.get(side["id"], [])):
                continue
            lead = ((side.get("leaders") or {}).get("points") or {}).get("player")
            star = t["player"] == lead or any(e.get("player") == t["player"] for e in lists.get("ladder", []))
            v = c["star_value"] if star else c["rotation_value"]
            if v > best[0]:
                best = (v, f"{t['player']} faces his former team")
    return best


def surprise(game, st, cfg, lists):
    """A team far above last season's winning percentage (needs last season's table, min games played)."""
    c = cfg["signals"]["surprise"]
    prior, best, parts = lists.get("prior", {}), [], []
    for side in (game["home"], game["away"]):
        now, old = st.get(side["id"], {}), prior.get(side["id"])
        if not old or old.get("win_pct") is None or now.get("win_pct") is None or None in (now.get("wins"), now.get("losses")):
            continue
        if now["wins"] + now["losses"] < c["min_games"]:
            continue
        delta = now["win_pct"] - old["win_pct"]
        best.append(scale(delta, c["delta_floor"], c["delta_top"]))
        if delta >= c["delta_floor"]:
            parts.append((delta, f"{side['name'].split()[-1]} {int(now['wins'])}-{int(now['losses'])} after {int(old['wins'])}-{int(old['losses'])} last season"))
    if not best:
        return 0.0, None
    return sum(best) / 2, (max(parts)[1] if parts and max(best) >= 0.5 else None)


def score_game(game, st, injuries, reg, rivalry, cfg, now, lists):
    prof = profile_for(game)
    teams = [find_team(reg, game["home"]), find_team(reg, game["away"])]
    sig = signals(game, st, injuries, teams, rivalry, cfg, prof, lists)
    weights = cfg["profiles"][prof]
    base = sum(weights[k] * sig[k][0] for k in weights)
    bonus = cfg["bonus"].get(prof, 0)
    fav = any(t and t["name"] in cfg["favourites"]["teams"] for t in teams)
    boost = cfg["favourites"]["boost"] if fav else 0
    total = min(100, round(100 * (base + bonus) / cfg["scale"]["reference"]) + boost)
    breakdown = {k: {"value": round(sig[k][0], 3), "points": round(weights[k] * sig[k][0], 1),
                     **({"reason": sig[k][1]} if sig[k][1] else {})} for k in weights}
    top = sorted((k for k in breakdown if breakdown[k].get("reason") and breakdown[k]["points"] > 0),
                 key=lambda k: -breakdown[k]["points"])[:cfg["max_reasons"]]
    kick = datetime.fromisoformat(game["kickoff_utc"].replace("Z", "+00:00")).astimezone(PARIS)
    known = None not in teams
    r = rivalry.get(frozenset(t["name"] for t in teams)) if known else None
    tier1 = bool(r and r["tier"] == 1)
    return {"id": f"nba-{game['id']}", "sport": "nba", "profile": prof, "competition": "NBA Cup" if prof == "cup_knockout" else "NBA",
            "kickoff_paris": kick.isoformat(), "day": kick.date().isoformat(),
            "home": game["home"]["name"], "away": game["away"]["name"],
            "home_logo": game["home"].get("logo"), "away_logo": game["away"].get("logo"),
            "home_record": game["home"].get("record"), "away_record": game["away"].get("record"),
            "broadcasts": game.get("broadcasts", []), "note": game.get("note"),
            "score": total, "favourite": fav, "must_watch": total >= cfg["must_watch"]["threshold"] or tier1,
            "recommended": total >= cfg["recommended_threshold"],
            "story": " · ".join(breakdown[k]["reason"] for k in top), "breakdown": breakdown}


def build(raw=None, cfg=None, now=None):
    now = now or datetime.now(timezone.utc)
    cfg = cfg or json.loads((ROOT / "nba" / "config" / "scoring.json").read_text(encoding="utf-8"))
    raw = raw or json.loads((ROOT / "output" / "nba_raw.json").read_text(encoding="utf-8"))
    reg = load_teams()
    rv = json.loads((ROOT / "nba" / "data" / "rivalries.json").read_text(encoding="utf-8"))["rivalries"]
    rivalry = {frozenset((r["a"], r["b"])): r for r in rv}
    lists = {"ladder": load_list("mvp_ladder.json", cfg, now), "power": load_list("power_rankings.json", cfg, now)}
    reg_ = reg
    trades = []
    for t in (raw["trades"] if "trades" in raw else load_trades()):
        new = t.get("new_team") and team_in_text(reg_, t["new_team"]) or (t.get("new_team_text") and team_in_text(reg_, t["new_team_text"]))
        old = t.get("old_team") and team_in_text(reg_, t["old_team"]) or (t.get("old_team_text") and team_in_text(reg_, t["old_team_text"]))
        age = (now.date() - datetime.fromisoformat(t["date"]).date()).days
        if new and old and new is not old and 0 <= age <= cfg["signals"]["former_team"]["max_age_days"]:
            trades.append({"player": t["player"], "new": new["name"], "old": old["name"]})
    lists["trades"], lists["prior"] = trades, raw.get("prior_standings", {})
    injuries = fresh_injuries(raw.get("injuries", {}), now, cfg)
    warnings = list(raw.get("warnings", []))
    for name, key in (("MVP ladder", "ladder"), ("power rankings", "power")):
        if not lists[key]:
            warnings.append(f"{name}: no fresh weekly list, signal uses the other data only")
    upcoming, recent = [], []
    for g in raw["games"]:
        if not g.get("kickoff_utc"):
            continue
        kick = datetime.fromisoformat(g["kickoff_utc"].replace("Z", "+00:00"))
        ahead = (kick - now).total_seconds()
        if g.get("status") in NOTSTARTED and 0 <= ahead <= cfg["window_days"] * 86400:
            bucket = upcoming
        elif g.get("status") == "STATUS_FINAL" and -cfg["recent_hours"] * 3600 <= ahead <= 0:
            bucket = recent
        else:
            continue
        for side in ("home", "away"):
            if not find_team(reg, g[side]):
                warnings.append(f"Team not in nba/data/teams.json: {g[side].get('name')} ({g[side].get('id')})")
        m = score_game(g, raw.get("standings", {}), injuries, reg, rivalry, cfg, now, lists)
        if bucket is recent:
            m["final"] = {"home": g["home"].get("score"), "away": g["away"].get("score")}
        m["home_form"], m["away_form"] = raw.get("form", {}).get(g["home"]["id"]), raw.get("form", {}).get(g["away"]["id"])
        bucket.append(m)
    upcoming.sort(key=lambda m: (not m["must_watch"], -m["score"], m["kickoff_paris"]))
    recent.sort(key=lambda m: -m["score"])
    return {"generated_at": now.astimezone(PARIS).isoformat(), "window_days": cfg["window_days"],
            "must_watch_threshold": cfg["must_watch"]["threshold"], "recommended_threshold": cfg["recommended_threshold"],
            "ring_bands": cfg.get("ring_bands"),
            "favourite_boost": cfg["favourites"]["boost"], "scale_reference": cfg["scale"]["reference"],
            "weights": cfg["profiles"], "teams": [t["name"] for t in reg["id"].values()],
            "matches": upcoming, "recent": recent,
            "recent_note": "Finished games, scored with today's standings and lists, not the ones of the night.",
            "lists": {"mvp_ladder": bool(lists["ladder"]), "power_rankings": bool(lists["power"])}, "warnings": warnings}


if __name__ == "__main__":
    res = build()
    (ROOT / "output" / "nba_matches_ranked.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(res['matches'])} NBA games ranked, {sum(m['must_watch'] for m in res['matches'])} must-watch")
    for m in res["matches"][:10]:
        print(f"{m['score']:3} {'*' if m['must_watch'] else ' '} {m['day']} {m['away']} @ {m['home']} | {m['story']}")
    for w in res["warnings"]:
        print("WARNING:", w, file=sys.stderr)
