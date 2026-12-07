"""Matchday squads from ESPN's public summary feed, so a revenge line is only shown for a player who is in the squad.

An hour or so before kickoff ESPN lists both squads (starters and bench). For a match about to start,
if that list is published and a flagged player is not on it, he is not playing: his revenge flag is dropped
(see revenge.py). A bench player stays flagged, he can still come on. No list yet means nothing changes.

Only used by the 30-minute refresh job (EYEBALL_LINEUPS=1 in build.py), for matches kicking off within the
next WINDOW_MINUTES, at most a handful of requests per run.

  python scripts/lineups.py --probe     # print the shape of a finished match's squads, to check the parser
"""
import re
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone

import requests

BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
WINDOW_MINUTES = 150
MIN_FULL_SQUAD = 32  # both teams together; fewer means ESPN only has the starting XIs, so nothing is concluded
HEADERS = {"User-Agent": "eyeball.observer (hello via eyeball.observer@gmail.com)"}


def tokens(name):
    base = unicodedata.normalize("NFKD", name or "")
    base = "".join(c for c in base if not unicodedata.combining(c)).lower()
    return [t for t in re.split(r"[^a-z]+", base) if t]


def squad_names(summary):
    """Every player named in the summary's squad lists, or None when it is not a full squad list yet."""
    names = []
    for side in summary.get("rosters") or []:
        for p in side.get("roster") or []:
            a = p.get("athlete") or {}
            name = a.get("displayName") or a.get("fullName")
            if name:
                names.append(name)
    return names if len(names) >= MIN_FULL_SQUAD else None


def in_squad(person, squad):
    """True when someone on the list shares a name part of 4+ letters with the person ('Rodri' v 'Rodri')."""
    mine = {t for t in tokens(person) if len(t) >= 4}
    if not mine:
        return True  # nothing to compare: never drop a flag on a guess
    return any(mine & {t for t in tokens(n) if len(t) >= 4} for n in squad)


def fetch(espn_ids, matches, now, warnings=None, get=requests.get, sleep=time.sleep):
    """{our match id: [names]} for matches about to kick off whose squads ESPN has published."""
    out, asked = {}, 0
    for m in matches:
        info = espn_ids.get(m["id"])
        if not info or not (now - timedelta(minutes=10) <= m["kickoff_utc"] <= now + timedelta(minutes=WINDOW_MINUTES)):
            continue
        if asked:
            sleep(2)
        asked += 1
        try:
            r = get(f"{BASE}/{info['league']}/summary", params={"event": info["id"]}, headers=HEADERS, timeout=30)
            r.raise_for_status()
            squad = squad_names(r.json())
        except (requests.RequestException, ValueError) as e:
            if warnings is not None:
                warnings.append(f"Lineups: {m['home']} v {m['away']} not checked ({e})")
            continue
        if squad:
            out[m["id"]] = squad
    return out


def probe():
    """Print what a finished Champions League match's summary holds, to confirm the parser reads it."""
    day = sys.argv[sys.argv.index("--probe") + 1] if len(sys.argv) > sys.argv.index("--probe") + 1 else "20261125"
    resp = requests.get(f"{BASE}/uefa.champions/scoreboard", params={"dates": day}, headers=HEADERS, timeout=30)
    print("scoreboard status", resp.status_code, resp.headers.get("content-type"), resp.text[:200].replace("\n", " "))
    board = resp.json()
    events = board.get("events") or []
    print(f"{len(events)} events on {day}")
    for ev in events[:2]:
        s = requests.get(f"{BASE}/uefa.champions/summary", params={"event": ev["id"]}, headers=HEADERS, timeout=30).json()
        print(ev.get("name"), "| top-level keys:", sorted(s.keys()))
        for side in s.get("rosters") or []:
            roster = side.get("roster") or []
            starters = sum(1 for p in roster if p.get("starter"))
            print("  side", side.get("homeAway"), "entries", len(roster), "starters", starters,
                  "sample", [(p.get("athlete") or {}).get("displayName") for p in roster[:3]])
        names = squad_names(s)
        print("  parsed squad:", None if names is None else len(names))
        time.sleep(2)


if __name__ == "__main__":
    if "--probe" in sys.argv:
        probe()
