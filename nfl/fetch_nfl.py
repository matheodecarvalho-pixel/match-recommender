"""Fetch NFL games, standings and injuries from ESPN's public JSON feed (no key, unofficial).

  python nfl/fetch_nfl.py            # next 7 days + standings + injuries -> output/nfl_raw.json
  python nfl/fetch_nfl.py --debug    # also dumps every raw response to output/nfl_debug/

Same approach as nba/fetch_nba.py, which supplies the HTTP client, the scoreboard parser and the injury
parser (ESPN uses one feed shape for every sport). Only the standings differ: the NFL has ties and
divisions. The scoreboard shape and the 32 team ids were read from the live feed on 9 Dec 2026; the
standings field names were not, so the parser is defensive (a missing field is None, never a guess) and
logs an outline of the payload when it finds nothing. Exits 0 even on failure.
"""
import argparse, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nba"))
import fetch_nba as base  # noqa: E402

ROOT = base.ROOT
OUT = ROOT / "output" / "nfl_raw.json"
DEBUG = ROOT / "output" / "nfl_debug"
SITE = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
STANDINGS = "https://site.api.espn.com/apis/v2/sports/football/nfl/standings"
num = base.num


def parse_standings(payload):
    """-> {espn_team_id: {abbr, name, wins, losses, ties, win_pct, points_for, points_against, streak, seed}}.
    Points are per game (ESPN's avg fields, else totals divided by games played)."""
    rows = {}
    for _conf, e in base.walk_entries(payload):
        team = e.get("team") or {}
        tid = str(team.get("id") or "")
        if not tid:
            continue
        s = base.stat_map(e)
        streak = None
        for st in e.get("stats") or []:
            if (st.get("name") or "").lower() == "streak" or (st.get("type") or "").lower() == "streak":
                streak = st.get("displayValue") or (str(st.get("value")) if st.get("value") is not None else None)
        w, l, t = num(s.get("wins")), num(s.get("losses")), num(s.get("ties")) or 0.0
        gp = (w + l + t) if None not in (w, l) else None
        pf, pa = num(s.get("avgPointsFor")), num(s.get("avgPointsAgainst"))
        if pf is None and gp:
            tot = num(s.get("pointsFor"))
            pf = tot / gp if tot is not None else None
        if pa is None and gp:
            tot = num(s.get("pointsAgainst"))
            pa = tot / gp if tot is not None else None
        pct = num(s.get("winPercent"))
        if pct is None and gp:
            pct = (w + 0.5 * t) / gp
        rows[tid] = {"abbr": team.get("abbreviation"), "name": team.get("displayName"), "wins": w, "losses": l,
                     "ties": t, "win_pct": pct, "points_for": pf, "points_against": pa, "streak": streak,
                     "seed": num(s.get("playoffSeed"))}
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--days", type=int, default=7)
    args = ap.parse_args()
    base.DEBUG = DEBUG
    f, warnings = base.Fetcher(args.debug), []
    games, standings, injuries = [], {}, {}
    today = datetime.now(timezone.utc).date()
    # Thursday/Sunday/Monday games finish late US time; ESPN groups by US date, so start one day back.
    for d in range(-1, args.days + 1):
        day = (today + timedelta(days=d)).strftime("%Y%m%d")
        try:
            games += base.parse_scoreboard(f.get(f"{SITE}/scoreboard", f"scoreboard-{day}", dates=day))
        except Exception as e:
            warnings.append(f"scoreboard {day}: {e}")
    try:
        raw = f.get(STANDINGS, "standings")
        standings = parse_standings(raw)
        if not standings:
            warnings.append("standings outline: " + " / ".join(base.sketch(raw)))
    except Exception as e:
        warnings.append(f"standings: {e}")
    try:
        injuries = base.parse_injuries(f.get(f"{SITE}/injuries", "injuries"))
    except Exception as e:
        warnings.append(f"injuries: {e}")
    form = base.recent_form(f, SITE, 42, "form", warnings, cache=ROOT / ".cache" / "form" / "nfl.json", skip_weekdays=(1, 2))
    seen, uniq = set(), []
    for g in games:
        if g["id"] not in seen:
            seen.add(g["id"])
            uniq.append(g)
    if not uniq:
        warnings.append("0 games parsed: run with --debug and check output/nfl_debug/ (an off-season gives 0 too)")
    if not standings:
        warnings.append("0 standings rows parsed")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched_at": datetime.now(timezone.utc).isoformat(), "games": uniq,
                               "standings": standings, "injuries": injuries, "form": form, "warnings": warnings},
                              ensure_ascii=False), encoding="utf-8")
    print(f"{len(uniq)} games, {len(standings)} standings rows, {len(injuries)} teams with injury lists")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
