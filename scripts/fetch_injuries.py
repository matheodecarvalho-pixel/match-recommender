"""Fetch current injuries and suspensions from API-Football (free plan, 100 requests a day).

Needs the API_FOOTBALL_KEY environment variable. Without it the script says so and exits 0, so the
daily job never fails because the key is missing. Ten requests per run, one per competition.

NOT YET TESTED against the live API: the response shape below follows API-Football's v3 docs as
remembered, and the parser is deliberately tolerant. Run it once with --probe after adding the key
and check the printed sample. A player is only ever marked "out" when the feed says he misses a fixture.

Writes output/injuries.json: {"fetched_at", "players": [{"name", "team", "status", "reason"}]}
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

OUTPUT = Path(__file__).resolve().parent.parent / "output"
BASE = "https://v3.football.api-sports.io"
# API-Football league ids: PL, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie, Primeira Liga, UCL, UEL, UECL
LEAGUES = {39: "Premier League", 140: "La Liga", 135: "Serie A", 78: "Bundesliga", 61: "Ligue 1",
           88: "Eredivisie", 94: "Primeira Liga", 2: "Champions League", 3: "Europa League", 848: "Conference League"}
OUT_TYPES = {"missing fixture"}  # "Questionable" means doubtful: never treated as out


def season_for(now):
    return now.year if now.month >= 7 else now.year - 1


def parse(payload, now=None):
    """Rows from one API response -> [{'name','team','status','reason'}].

    With `now`, rows tied to a fixture that already kicked off more than a day ago are skipped, so an
    old injury that the feed still lists never marks a recovered player as out.
    """
    rows = []
    for item in payload.get("response", []):
        player, team = item.get("player") or {}, item.get("team") or {}
        when = (item.get("fixture") or {}).get("date")
        if now and when:
            try:
                if (now - datetime.fromisoformat(when.replace("Z", "+00:00"))).days >= 1:
                    continue
            except ValueError:
                pass
        name = player.get("name")
        if not name:
            continue
        kind = (player.get("type") or "").strip().lower()
        rows.append({"name": name, "team": team.get("name", ""),
                     "status": "out" if kind in OUT_TYPES else "doubtful",
                     "reason": player.get("reason") or ""})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true", help="print the first raw rows and stop")
    args = ap.parse_args()
    key = os.environ.get("API_FOOTBALL_KEY")
    if not key:
        print("API_FOOTBALL_KEY not set: injuries not fetched (the site still builds without them)")
        return 0
    now = datetime.now(timezone.utc)
    players, failures = {}, 0
    for league, label in LEAGUES.items():
        try:
            r = requests.get(f"{BASE}/injuries", params={"league": league, "season": season_for(now)},
                             headers={"x-apisports-key": key}, timeout=30)
            r.raise_for_status()
            payload = r.json()
        except (requests.RequestException, ValueError) as e:
            failures += 1
            print(f"{label}: failed ({e})", file=sys.stderr)
            continue
        if payload.get("errors"):
            failures += 1
            print(f"{label}: API errors {payload['errors']}", file=sys.stderr)
            continue
        if args.probe:
            print(json.dumps(payload.get("response", [])[:2], ensure_ascii=False, indent=1))
            return 0
        for row in parse(payload, now):
            players[(row["name"], row["team"])] = row
        print(f"{label}: {len(payload.get('response', []))} rows")
        time.sleep(2)
    if failures == len(LEAGUES):
        print("every request failed: keeping the previous injuries.json", file=sys.stderr)
        return 0  # never overwrite good data with nothing, never fail the job
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "injuries.json").write_text(
        json.dumps({"fetched_at": now.isoformat(), "players": sorted(players.values(), key=lambda p: p["name"])},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(players)} players written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
