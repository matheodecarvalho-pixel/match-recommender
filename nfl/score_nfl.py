"""Score every NFL game in the next 7 days, 0-100, and write output/nfl_matches_ranked.json.

  python nfl/score_nfl.py            # reads output/nfl_raw.json (written by fetch_nfl.py)

Same rules as the NBA: each signal 0-1, weighted by the game's profile (regular season or playoffs; each
profile sums to 120), plus a stage bonus, scaled by scale.reference and capped at 100. A signal with no data
scores 0 and is left out of the story; nothing is invented. Signals: stakes (playoff race from our own
conference ranking), quality (records), stars (best QB / rusher / receiver by yards per game, discounted by
injuries), closeness (spread), form (win streak), rivalry (hand-picked file plus divisional games), style
(bookmaker total).
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nba"))
from score_nba import clamp, scale, fresh_injuries, PARIS, NOTSTARTED, ROOT  # noqa: E402


def load_teams():
    rows = json.loads((ROOT / "nfl" / "data" / "teams.json").read_text(encoding="utf-8"))["teams"]
    return {"id": {t["espn_id"]: t for t in rows}, "abbr": {t["abbr"]: t for t in rows},
            "name": {t["name"].lower(): t for t in rows}}


def find_team(reg, side):
    return reg["id"].get(side["id"]) or reg["abbr"].get(side.get("abbr")) or reg["name"].get((side.get("name") or "").lower())


def profile_for(game):
    return "playoffs" if game.get("season_type") == 3 else "regular"


def games_played(row):
    if not row or row.get("wins") is None or row.get("losses") is None:
        return None
    return row["wins"] + row["losses"] + (row.get("ties") or 0)


def ranks(st, reg):
    """{espn id: rank in its conference}, ordered by win percentage then wins. Our own count, so it works
    whatever ESPN calls its seeding field; tie-break rules beyond wins are not applied."""
    out = {}
    for conf in ("AFC", "NFC"):
        rows = [(tid, v) for tid, v in st.items() if (reg["id"].get(tid) or {}).get("conference") == conf and v.get("win_pct") is not None]
        rows.sort(key=lambda x: (-x[1]["win_pct"], -(x[1].get("wins") or 0)))
        for i, (tid, _) in enumerate(rows, 1):
            out[tid] = i
    return out


def injury_factor(player, injuries, cfg):
    status = next((i.get("status") for i in injuries if i.get("player") == player), None)
    if not status:
        return 1.0, None
    low = status.lower()
    c = cfg["injury"]
    if low in ("out", "injured reserve", "suspension", "physically unable to perform", "non football injury"):
        return c["out_factor"], status
    if low == "doubtful":
        return c["doubtful_factor"], status
    return c["questionable_factor"], status


def star_value(side, row, injuries, cfg):
    """(value 0-1, (player, text, status) or None): the team's best QB, rusher or receiver by season yards per game,
    discounted by his injury status. Needs the games the team has played."""
    s = cfg["signals"]["stars"]
    gp = games_played(row)
    best = (0.0, None)
    if not gp:
        return best
    for key, lo, hi, w, label in (("passingYards", s["qb_floor_ypg"], s["qb_top_ypg"], 1.0, "passing"),
                                  ("rushingYards", s["rush_floor_ypg"], s["rush_top_ypg"], s["skill_weight"], "rushing"),
                                  ("receivingYards", s["rec_floor_ypg"], s["rec_top_ypg"], s["skill_weight"], "receiving")):
        lead = (side.get("leaders") or {}).get(key) or {}
        if lead.get("value") is None or not lead.get("player"):
            continue
        ypg = lead["value"] / gp
        f, status = injury_factor(lead["player"], injuries, cfg)
        v = scale(ypg, lo, hi) * w * f
        if v > best[0]:
            best = (v, (lead["player"], f"{ypg:.0f} {label} yds a game", status))
    return best


def streak_len(text):
    m = re.match(r"\s*([WL])\s*(\d+)", text or "")
    return (m.group(1), int(m.group(2))) if m else (None, 0)


def signals(game, st, rk, injuries, teams, rivalry, cfg, prof):
    sg = cfg["signals"]
    h, a = game["home"], game["away"]
    hs, as_ = st.get(h["id"], {}), st.get(a["id"], {})
    out = {}
    # stakes: how close each team's conference rank is to the playoff bubble
    if prof == "playoffs":
        out["stakes"] = (1.0, game.get("note") or "Playoff game")
    elif h["id"] in rk and a["id"] in rk and None not in teams:
        c = sg["stakes"]

        def v(tid, row):
            full = min(1.0, (games_played(row) or 0) / c["min_games_full"])
            return clamp(1 - abs(rk[tid] - c["bubble_center_rank"]) / c["spread_ranks"]) * full
        sv = (v(h["id"], hs) + v(a["id"], as_)) / 2
        reason = f"{teams[0]['conference']} #{rk[h['id']]} v #{rk[a['id']]} in the playoff race" if sv >= 0.6 and teams[0]["conference"] == teams[1]["conference"] else None
        same_div = teams[0]["division"] == teams[1]["division"]
        if same_div and hs.get("wins") is not None and as_.get("wins") is not None and abs(hs["wins"] - as_["wins"]) <= c["division_gap_games"] and rk[h["id"]] <= 8:
            if c["division_value"] > sv:
                sv, reason = c["division_value"], f"{teams[0]['division']} race: {int(hs['wins'])}-{int(hs['losses'])} v {int(as_['wins'])}-{int(as_['losses'])}"
        out["stakes"] = (sv, reason)
    else:
        out["stakes"] = (0.0, None)
    # quality: combined win percentage
    q = sg["quality"]
    if hs.get("win_pct") is not None and as_.get("win_pct") is not None:
        out["quality"] = (scale((hs["win_pct"] + as_["win_pct"]) / 2, q["floor_win_pct"], q["top_win_pct"]),
                          f"Records {h['record']} v {a['record']}" if h.get("record") and a.get("record") else None)
    else:
        out["quality"] = (0.0, None)
    # stars
    star = [star_value(side, row, injuries.get(side["id"], []), cfg) for side, row in ((h, hs), (a, as_))]
    names = [f"{x[1][0]} ({x[1][1]}{', ' + x[1][2] if x[1][2] else ''})" for x in star if x[1] and x[0] > 0.5]
    out["stars"] = (sum(x[0] for x in star) / 2, "Stars: " + " and ".join(names) if names else None)
    # closeness: the spread, else the records
    if game.get("spread") is not None:
        sp = abs(game["spread"])
        out["closeness"] = (clamp(1 - sp / sg["closeness"]["spread_zero_points"]),
                            "Too close to call" if sp <= 3 else None)
    elif hs.get("win_pct") is not None and as_.get("win_pct") is not None:
        gap = abs(hs["win_pct"] - as_["win_pct"])
        out["closeness"] = (clamp(1 - gap / 0.4), "Evenly matched" if gap < 0.1 else None)
    else:
        out["closeness"] = (0.0, None)
    # form: win streaks
    f = sg["form"]
    runs = []
    for side, row in ((h, hs), (a, as_)):
        kind, n = streak_len(row.get("streak"))
        runs.append((n if kind == "W" else 0, side))
    if any(r[0] for r in runs) or (hs.get("streak") and as_.get("streak")):
        best = max(runs, key=lambda r: r[0])
        out["form"] = (scale(sum(r[0] for r in runs) / 2, 0, f["streak_top"]),
                       f"{best[1]['name'].split()[-1]} on a {best[0]}-game win streak" if best[0] >= f["reason_from"] else None)
    else:
        out["form"] = (0.0, None)
    # rivalry: hand-built file, else a divisional game
    r = rivalry.get(frozenset((teams[0]["name"], teams[1]["name"]))) if None not in teams else None
    if r:
        out["rivalry"] = (sg["rivalry"]["tier_values"].get(str(r["tier"]), 0.0), f"{teams[0]['name'].split()[-1]} v {teams[1]['name'].split()[-1]} rivalry")
    elif None not in teams and teams[0]["division"] == teams[1]["division"]:
        out["rivalry"] = (sg["rivalry"]["divisional_value"], "Divisional game")
    else:
        out["rivalry"] = (0.0, None)
    # style: the bookmaker's total, else points for plus against
    s = sg["style"]
    total = game.get("over_under")
    if total is None and None not in (hs.get("points_for"), hs.get("points_against"), as_.get("points_for"), as_.get("points_against")):
        total = (hs["points_for"] + hs["points_against"] + as_["points_for"] + as_["points_against"]) / 2
    out["style"] = (scale(total, s["total_floor"], s["total_top"]), "High scoring expected" if total >= s["total_top"] - 5 else None) if total else (0.0, None)
    return out


def score_game(game, st, rk, injuries, reg, rivalry, cfg, now):
    prof = profile_for(game)
    teams = [find_team(reg, game["home"]), find_team(reg, game["away"])]
    sig = signals(game, st, rk, injuries, teams, rivalry, cfg, prof)
    weights = cfg["profiles"][prof]
    base = sum(weights[k] * sig[k][0] for k in weights)
    note = (game.get("note") or "").lower()
    bonus = cfg["bonus"].get("super_bowl" if "super bowl" in note else prof, 0)
    fav = any(t and t["name"] in cfg["favourites"]["teams"] for t in teams)
    boost = cfg["favourites"]["boost"] if fav else 0
    total = min(100, round(100 * (base + bonus) / cfg["scale"]["reference"]) + boost)
    breakdown = {k: {"value": round(sig[k][0], 3), "points": round(weights[k] * sig[k][0], 1),
                     **({"reason": sig[k][1]} if sig[k][1] else {})} for k in weights}
    top = sorted((k for k in breakdown if breakdown[k].get("reason") and breakdown[k]["points"] > 0),
                 key=lambda k: -breakdown[k]["points"])[:cfg["max_reasons"]]
    kick = datetime.fromisoformat(game["kickoff_utc"].replace("Z", "+00:00")).astimezone(PARIS)
    r = rivalry.get(frozenset(t["name"] for t in teams)) if None not in teams else None
    tier1 = bool(cfg["must_watch"].get("tier1_rivalry") and r and r["tier"] == 1)
    return {"id": f"nfl-{game['id']}", "sport": "nfl", "profile": prof, "competition": "NFL playoffs" if prof == "playoffs" else "NFL",
            "week": game.get("week"), "kickoff_paris": kick.isoformat(), "day": kick.date().isoformat(),
            "home": game["home"]["name"], "away": game["away"]["name"],
            "home_logo": game["home"].get("logo"), "away_logo": game["away"].get("logo"),
            "home_record": game["home"].get("record"), "away_record": game["away"].get("record"),
            "broadcasts": game.get("broadcasts", []), "note": game.get("note"),
            "score": total, "favourite": fav, "must_watch": total >= cfg["must_watch"]["threshold"] or tier1,
            "recommended": total >= cfg["recommended_threshold"],
            "story": " · ".join(breakdown[k]["reason"] for k in top), "breakdown": breakdown}


def build(raw=None, cfg=None, now=None):
    now = now or datetime.now(timezone.utc)
    cfg = cfg or json.loads((ROOT / "nfl" / "config" / "scoring.json").read_text(encoding="utf-8"))
    raw = raw or json.loads((ROOT / "output" / "nfl_raw.json").read_text(encoding="utf-8"))
    reg = load_teams()
    rv = json.loads((ROOT / "nfl" / "data" / "rivalries.json").read_text(encoding="utf-8"))["rivalries"]
    rivalry = {frozenset((r["a"], r["b"])): r for r in rv}
    st = raw.get("standings", {})
    rk = ranks(st, reg)
    injuries = fresh_injuries(raw.get("injuries", {}), now, cfg)
    warnings = list(raw.get("warnings", []))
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
                warnings.append(f"Team not in nfl/data/teams.json: {g[side].get('name')} ({g[side].get('id')})")
        m = score_game(g, st, rk, injuries, reg, rivalry, cfg, now)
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
            "weights": cfg["profiles"], "teams": sorted(t["name"] for t in reg["id"].values()),
            "matches": upcoming, "recent": recent,
            "recent_note": "Finished games, scored with today's standings, not the ones of the night.",
            "warnings": warnings}


if __name__ == "__main__":
    res = build()
    (ROOT / "output" / "nfl_matches_ranked.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(res['matches'])} NFL games ranked, {sum(m['must_watch'] for m in res['matches'])} must-watch")
    for m in res["matches"][:10]:
        print(f"{m['score']:3} {'*' if m['must_watch'] else ' '} {m['day']} {m['away']} @ {m['home']} | {m['story']}")
    for w in res["warnings"]:
        print("WARNING:", w, file=sys.stderr)
