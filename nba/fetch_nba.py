"""Fetch NBA games, standings and injuries from ESPN's public JSON feed (no key, unofficial).

  python nba/fetch_nba.py            # next 7 days + standings + injuries -> output/nba_raw.json
  python nba/fetch_nba.py --debug    # also dumps every raw response to output/nba_debug/

Field names below come from reading ESPN's feed through summaries, never from a live run in the
sandbox (its network cannot reach ESPN). The parsers are therefore defensive: a missing field gives
None, never a guess, and anything unparsable is listed in "warnings". First real run = the real test.
Requests are 4 seconds apart. Exits 0 even on failure so the football job is never blocked.
"""
import argparse, json, sys, time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "nba_raw.json"
DEBUG = ROOT / "output" / "nba_debug"
SITE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
STANDINGS = "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings"
HEADERS = {"User-Agent": "personal-match-recommender/0.1 (personal use)"}
DELAY = 4


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def stat_map(entry):
    """ESPN standings entry -> {stat name: value}. Values may be numbers or strings."""
    out = {}
    for s in (entry.get("stats") or []):
        name = s.get("name") or s.get("type")
        if name:
            out[name] = s.get("value") if s.get("value") is not None else s.get("displayValue")
    return out


def conference_of(name):
    low = (name or "").lower()
    return "East" if "east" in low else "West" if "west" in low else None


def walk_entries(node, conf=None):
    """Every standings entry under `node`, however deep (ESPN nests divisions inside conferences)."""
    conf = conference_of(node.get("name")) or conf
    for e in (node.get("standings") or {}).get("entries") or []:
        yield conf, e
    for child in node.get("children") or []:
        yield from walk_entries(child, conf)


def parse_standings(payload):
    """-> {espn_team_id: {abbr, conference, wins, losses, win_pct, games_behind, streak, l10,
    points_for, points_against, seed}}. Missing values stay None.
    Checked on 8 Dec 2026 against ESPN's live shape: children[].standings.entries[], stats named
    wins, losses, winPercent, gamesBehind, streak, avgPointsFor, avgPointsAgainst, playoffSeed, and
    "Last Ten Games" (its text is in `summary`, e.g. "4-6")."""
    rows = {}
    for conf, e in walk_entries(payload):
        team = e.get("team") or {}
        tid = str(team.get("id") or "")
        if not tid:
            continue
        s = stat_map(e)
        l10 = None
        for st in e.get("stats") or []:
            if (st.get("type") or "").lower() == "lasttengames" or (st.get("name") or "").lower() == "last ten games":
                l10 = st.get("summary") or st.get("displayValue")
        rows[tid] = {"abbr": team.get("abbreviation"), "name": team.get("displayName"), "conference": conf,
                     "wins": num(s.get("wins")), "losses": num(s.get("losses")),
                     "win_pct": num(s.get("winPercent")), "games_behind": num(s.get("gamesBehind")),
                     "streak": s.get("streak"), "l10": l10,
                     "points_for": num(s.get("avgPointsFor")), "points_against": num(s.get("avgPointsAgainst")),
                     "seed": num(s.get("playoffSeed"))}
    return rows


def sketch(node, depth=0):
    """One-line-per-level outline of a payload, printed when parsing finds nothing."""
    if isinstance(node, dict):
        out = ["  " * depth + "keys: " + ", ".join(list(node)[:12])]
        for k in ("children", "standings", "entries"):
            v = node.get(k)
            if isinstance(v, list) and v:
                out += [f"{'  ' * depth}{k}[0]:"] + sketch(v[0], depth + 1)
            elif isinstance(v, dict):
                out += [f"{'  ' * depth}{k}:"] + sketch(v, depth + 1)
        return out
    return ["  " * depth + type(node).__name__]


def parse_scoreboard(payload):
    """-> list of games: id, kickoff_utc (ISO), status, season_type, note, teams (home/away dicts),
    spread, over_under, broadcasts, leaders."""
    games = []
    for ev in payload.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        sides = {}
        for c in comp.get("competitors") or []:
            team = c.get("team") or {}
            rec = next((r.get("summary") for r in (c.get("records") or []) if r.get("type") in ("total", None)), None)
            leaders = {}
            for l in c.get("leaders") or []:
                top = (l.get("leaders") or [{}])[0]
                ath = top.get("athlete") or {}
                leaders[l.get("name")] = {"player": ath.get("displayName"), "value": num(top.get("value")),
                                          "display": top.get("displayValue")}
            sides[c.get("homeAway")] = {"score": num(c.get("score")), "id": str(team.get("id") or ""), "abbr": team.get("abbreviation"),
                                        "name": team.get("displayName"), "logo": team.get("logo"),
                                        "record": rec, "leaders": leaders}
        if "home" not in sides or "away" not in sides:
            continue
        odds = (comp.get("odds") or [{}])[0]
        notes = [n.get("headline") for n in (comp.get("notes") or ev.get("notes") or []) if n.get("headline")]
        bcast = []
        for b in comp.get("broadcasts") or []:
            bcast += b.get("names") or []
        games.append({"id": str(ev.get("id")), "kickoff_utc": ev.get("date"),
                      "status": ((ev.get("status") or {}).get("type") or {}).get("name"),
                      "season_type": (ev.get("season") or {}).get("type"),
                      "note": " | ".join(notes) or None,
                      "home": sides["home"], "away": sides["away"],
                      "week": (ev.get("week") or {}).get("number"),
                      "spread": num(odds.get("spread")), "over_under": num(odds.get("overUnder")),
                      "broadcasts": bcast})
    return games


def parse_injuries(payload):
    """-> {espn_team_id: [{player, status, detail}]}. Status as ESPN writes it (Out, Day-To-Day...)."""
    out = {}
    for t in payload.get("injuries") or []:
        tid = str(t.get("id") or "")
        rows = []
        for i in t.get("injuries") or []:
            ath = i.get("athlete") or {}
            rows.append({"player": ath.get("displayName"), "status": i.get("status"), "date": i.get("date"),
                         "detail": (i.get("details") or {}).get("type") or i.get("shortComment")})
        if tid:
            out[tid] = rows
    return out


def full_season(table):
    """True when every team in a standings table has played a complete 82-game season."""
    rows = [(v.get("wins"), v.get("losses")) for v in table.values()]
    return len(rows) >= 28 and all(w is not None and l is not None and 80 <= w + l <= 82 for w, l in rows)


def prior_standings(f, today, warnings):
    """Last season's final table, for the surprise signal. ESPN names a season by the year it ends (docs, not
    a live run), so last season = this season's start year. The answer is accepted only when all teams have a
    complete 82-game record. If ESPN labels seasons differently the table is partial, the check fails and the
    signal stays off: a wrong year is never tried, because two seasons back would look just as complete."""
    year = today.year if today.month >= 9 else today.year - 1
    try:
        table = parse_standings(f.get(STANDINGS, f"standings-{year}", season=year))
    except Exception as e:
        warnings.append(f"prior standings {year}: {e}")
        return {}
    if not full_season(table):
        warnings.append(f"prior standings {year}: not a complete 82-game table, surprise signal off")
        return {}
    return {k: {"wins": v["wins"], "losses": v["losses"], "win_pct": v.get("win_pct")} for k, v in table.items()}


FORM_CACHE_HOURS = 6


def recent_form(f, site, days_back, tag, warnings, last=5, cache=None, skip_weekdays=()):
    """-> {espn_team_id: [[W|D|L, "score-score", opponent abbr], ...]} oldest first, the team's last `last` finished games.
    One scoreboard request per day: the date-range request (dates=A-B) was refused with HTTP 400 on the live feed.
    Days in `skip_weekdays` (Monday=0) are not asked for (NFL has no games on Tuesday or Wednesday).
    The result is cached for FORM_CACHE_HOURS in `cache` (a file), because it only changes when games finish and the
    requests are slow (4 s apart). If any day fails, nothing is returned (a missing day would give wrong dots)."""
    now = datetime.now(timezone.utc)
    if cache and Path(cache).exists():
        try:
            c = json.loads(Path(cache).read_text(encoding="utf-8"))
            age = (now - datetime.fromisoformat(c["fetched_at"])).total_seconds() / 3600
            if age < FORM_CACHE_HOURS and c.get("days_back") == days_back and c.get("form"):
                return c["form"]
        except Exception:
            pass  # unreadable cache: fetch again
    rows = {}
    for n in range(days_back, -1, -1):
        day = now.date() - timedelta(days=n)
        if day.weekday() in skip_weekdays:
            continue
        try:
            games = parse_scoreboard(f.get(f"{site}/scoreboard", tag, dates=day.strftime("%Y%m%d")))
        except Exception as e:
            warnings.append(f"form {day}: {e} (no form dots this run)")
            return {}
        for g in games:
            if g.get("status") != "STATUS_FINAL" or not g.get("kickoff_utc"):
                continue
            h, a = g["home"], g["away"]
            if h.get("score") is None or a.get("score") is None:
                continue
            for me, other in ((h, a), (a, h)):
                r = "W" if me["score"] > other["score"] else "L" if me["score"] < other["score"] else "D"
                rows.setdefault(me["id"], []).append((g["kickoff_utc"], [r, f"{me['score']:g}-{other['score']:g}", other.get("abbr") or other.get("name")]))
    out = {tid: [x[1] for x in sorted(v, key=lambda x: x[0])][-last:] for tid, v in rows.items()}
    if not out:
        warnings.append(f"form {days_back} days: no finished games parsed")
    elif cache:
        try:
            Path(cache).parent.mkdir(parents=True, exist_ok=True)
            Path(cache).write_text(json.dumps({"fetched_at": now.isoformat(), "days_back": days_back, "form": out}), encoding="utf-8")
        except Exception as e:
            warnings.append(f"form cache not saved: {e}")
    return out


class Fetcher:
    def __init__(self, debug):
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        self.last = 0.0
        self.debug = debug

    def get(self, url, tag, **params):
        wait = DELAY - (time.monotonic() - self.last)
        if wait > 0:
            time.sleep(wait)
        self.last = time.monotonic()
        r = self.s.get(url, params=params or None, timeout=30)
        r.raise_for_status()
        data = r.json()
        if self.debug:
            DEBUG.mkdir(parents=True, exist_ok=True)
            (DEBUG / f"{tag}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--days", type=int, default=7)
    args = ap.parse_args()
    f, warnings = Fetcher(args.debug), []
    games, standings, injuries, prior = [], {}, {}, {}
    today = datetime.now(timezone.utc).date()
    # NBA games tip off late evening US time = night in Paris; ESPN groups by US date, so start one day back.
    for d in range(-1, args.days + 1):
        day = (today + timedelta(days=d)).strftime("%Y%m%d")
        try:
            games += parse_scoreboard(f.get(f"{SITE}/scoreboard", f"scoreboard-{day}", dates=day))
        except Exception as e:
            warnings.append(f"scoreboard {day}: {e}")
    try:
        raw = f.get(STANDINGS, "standings")
        standings = parse_standings(raw)
        if not standings:
            warnings.append("standings outline: " + " / ".join(sketch(raw)))
    except Exception as e:
        warnings.append(f"standings: {e}")
    try:
        injuries = parse_injuries(f.get(f"{SITE}/injuries", "injuries"))
    except Exception as e:
        warnings.append(f"injuries: {e}")
    prior = prior_standings(f, today, warnings)
    form = recent_form(f, SITE, 16, "form", warnings, cache=ROOT / ".cache" / "form" / "nba.json")
    seen, uniq = set(), []
    for g in games:
        if g["id"] not in seen:
            seen.add(g["id"])
            uniq.append(g)
    if not uniq:
        warnings.append("0 games parsed: run with --debug and check output/nba_debug/")
    if not standings:
        warnings.append("0 standings rows parsed")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched_at": datetime.now(timezone.utc).isoformat(), "games": uniq,
                               "standings": standings, "prior_standings": prior, "injuries": injuries, "form": form, "warnings": warnings},
                              ensure_ascii=False), encoding="utf-8")
    print(f"{len(uniq)} games, {len(standings)} standings rows, {len(prior)} prior-season rows, {len(injuries)} teams with injury lists")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
