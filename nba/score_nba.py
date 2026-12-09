"""Score every NBA game in the next 7 days, 0-100, and write output/nba_matches_ranked.json.

  python nba/score_nba.py            # reads output/nba_raw.json (written by fetch_nba.py)

Same rules as football: each signal 0-1, weighted by the game's profile (regular season, NBA Cup
knockout, playoffs; every profile sums to 120), plus a stage bonus, scaled by scale.reference and
capped at 100. A signal with no data scores 0 and is left out of the story; nothing is invented.
"""
import json, sys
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


def star_value(side, injuries, cfg):
    """(value 0-1, reason or None). Uses the team's points leader; injuries discount him."""
    lead = (side.get("leaders") or {}).get("points") or (side.get("leaders") or {}).get("pointsPerGame") or {}
    pts, name = lead.get("value"), lead.get("player")
    if pts is None or not name:
        return 0.0, None
    s = cfg["signals"]["stars"]
    v = scale(pts, s["points_floor"], s["points_star"])
    status = next((i.get("status") for i in injuries if i.get("player") == name), None)
    factor = 1.0
    if status:
        low = status.lower()
        factor = cfg["injury"]["out_factor"] if low in ("out", "suspension") else cfg["injury"]["day_to_day_factor"]
    return v * factor, (name, pts, status)


def signals(game, st, injuries, teams, rivalry, cfg, prof):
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
    # quality: combined win percentage
    q = sg["quality"]
    if hs.get("win_pct") is not None and as_.get("win_pct") is not None:
        out["quality"] = (scale((hs["win_pct"] + as_["win_pct"]) / 2, q["floor_win_pct"], q["top_win_pct"]),
                          f"Records {h['record'] or '?'} v {a['record'] or '?'}" if h.get("record") and a.get("record") else None)
    else:
        out["quality"] = (0.0, None)
    # stars
    sv = [star_value(side, injuries.get(side["id"], []), cfg) for side in (h, a)]
    names = [f"{x[1][0]} ({x[1][1]:.0f} ppg)" for x in sv if x[1] and x[0] > 0.5]
    out["stars"] = (sum(x[0] for x in sv) / 2, "Stars: " + " and ".join(names) if names else None)
    # closeness: spread if listed, else records
    if game.get("spread") is not None:
        out["closeness"] = (clamp(1 - abs(game["spread"]) / sg["closeness"]["spread_zero_points"]),
                            f"Spread only {abs(game['spread']):g}" if abs(game["spread"]) <= 4 else None)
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
    out["style"] = (scale(total, s["total_floor"], s["total_top"]), f"High scoring: total around {total:g}" if total and total >= s["total_top"] - 8 else None) if total else (0.0, None)
    # no verified source yet
    out["former_team"] = (0.0, None)
    out["surprise"] = (0.0, None)
    return out


def score_game(game, st, injuries, reg, rivalry, cfg, now):
    prof = profile_for(game)
    teams = [find_team(reg, game["home"]), find_team(reg, game["away"])]
    sig = signals(game, st, injuries, teams, rivalry, cfg, prof)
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
    warnings = list(raw.get("warnings", []))
    out = []
    for g in raw["games"]:
        if g.get("status") not in NOTSTARTED or not g.get("kickoff_utc"):
            continue
        kick = datetime.fromisoformat(g["kickoff_utc"].replace("Z", "+00:00"))
        if not 0 <= (kick - now).total_seconds() <= cfg["window_days"] * 86400:
            continue
        for side in ("home", "away"):
            if not find_team(reg, g[side]):
                warnings.append(f"Team not in nba/data/teams.json: {g[side].get('name')} ({g[side].get('id')})")
        out.append(score_game(g, raw.get("standings", {}), raw.get("injuries", {}), reg, rivalry, cfg, now))
    out.sort(key=lambda m: (not m["must_watch"], -m["score"], m["kickoff_paris"]))
    return {"generated_at": now.astimezone(PARIS).isoformat(), "window_days": cfg["window_days"],
            "must_watch_threshold": cfg["must_watch"]["threshold"], "recommended_threshold": cfg["recommended_threshold"],
            "scale_reference": cfg["scale"]["reference"], "weights": cfg["profiles"], "matches": out, "warnings": warnings}


if __name__ == "__main__":
    res = build()
    (ROOT / "output" / "nba_matches_ranked.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(res['matches'])} NBA games ranked, {sum(m['must_watch'] for m in res['matches'])} must-watch")
    for m in res["matches"][:10]:
        print(f"{m['score']:3} {'*' if m['must_watch'] else ' '} {m['day']} {m['away']} @ {m['home']} | {m['story']}")
    for w in res["warnings"]:
        print("WARNING:", w, file=sys.stderr)
