"""Collect NBA trades from ESPN's public transactions feed for the "return to former team" signal.

  python nba/fetch_trades.py         # daily: adds new trades to output/nba_trades.json

The feed lists signings, waivers, assignments and trades as one line of text per move (date, team,
description), 25 rows a page, newest first. Only lines that name BOTH teams of a trade are kept
("Acquired G X from the Y", "Traded F X to the Y"): a free-agent signing never counts, and a line
that does not parse is skipped, never guessed. The cache lives in output/ (the daily job commits it),
so each run reads only the pages newer than what it has already seen; the first run reads them all.
Field names and the line wording come from summaries of the feed, not a live run: the first real run
is the test, and a run that finds 0 trades says so in "warnings". Requests are 4 seconds apart and
the script exits 0 on any failure so nothing else is blocked.
"""
import json, re, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "nba_trades.json"
URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/transactions"
HEADERS = {"User-Agent": "personal-match-recommender/0.1 (personal use)"}
DELAY = 4
MAX_PAGES = 20          # 450 rows = 18 pages at the time of writing
KEEP_DAYS = 400         # older trades can never matter again
POS = r"(?:(?:PG|SG|SF|PF|G|F|C)(?:-(?:PG|SG|SF|PF|G|F|C))?\s+)?"
ACQUIRED = re.compile(r"^\s*(?:acquired|traded for)\s+" + POS + r"(?P<player>.+?)\s+from\s+(?:the\s+)?(?P<other>[A-Za-z .'\-]+?)(?:\s+(?:in|for|with|along|and)\b.*)?\.?\s*$", re.I)
TRADED = re.compile(r"^\s*traded\s+" + POS + r"(?P<player>.+?)\s+to\s+(?:the\s+)?(?P<other>[A-Za-z .'\-]+?)(?:\s+(?:in|for|with|along|and)\b.*)?\.?\s*$", re.I)


def parse_trade(desc, team_name):
    """One transaction line + the team the row belongs to -> {player, new_team_text, old_team_text} or None.
    The team texts are raw; the scorer matches them to the 30 clubs and drops what it cannot place."""
    m = ACQUIRED.match(desc or "")
    if m:
        return {"player": m["player"].strip(), "new_team": team_name, "old_team_text": m["other"].strip()}
    m = TRADED.match(desc or "")
    if m:
        return {"player": m["player"].strip(), "new_team_text": m["other"].strip(), "old_team": team_name}
    return None


def parse_page(payload):
    """-> (rows, page_count). A row is {date, team, description}."""
    rows = []
    for t in payload.get("transactions") or []:
        team = (t.get("team") or {}).get("displayName")
        if t.get("date") and t.get("description") and team:
            rows.append({"date": t["date"], "team": team, "description": t["description"]})
    return rows, payload.get("pageCount") or 1


def main():
    now = datetime.now(timezone.utc)
    warnings, trades, seen_until = [], [], None
    try:
        cache = json.loads(OUT.read_text(encoding="utf-8"))
        trades, seen_until = cache.get("trades", []), cache.get("seen_until")
    except (OSError, ValueError):
        pass
    s = requests.Session()
    s.headers.update(HEADERS)
    stop = (datetime.fromisoformat(seen_until.replace("Z", "+00:00")) - timedelta(days=3)) if seen_until else now - timedelta(days=KEEP_DAYS)
    first_row, newest, fetched, page = None, None, 0, 1
    try:
        while page <= MAX_PAGES:
            r = s.get(URL, params={"page": page, "pageIndex": page}, timeout=30)
            r.raise_for_status()
            rows, count = parse_page(r.json())
            if not rows:
                break
            if first_row is not None and rows[0] == first_row:
                warnings.append("paging parameter ignored by ESPN: only the newest page was read")
                break
            first_row = first_row or rows[0]
            fetched += len(rows)
            for row in rows:
                d = datetime.fromisoformat(row["date"].replace("Z", "+00:00"))
                newest = max(newest, d) if newest else d
                t = parse_trade(row["description"], row["team"])
                if t:
                    t["date"] = d.date().isoformat()
                    trades.append(t)
            if datetime.fromisoformat(rows[-1]["date"].replace("Z", "+00:00")) < stop or page >= count:
                break
            page += 1
            time.sleep(DELAY)
    except Exception as e:
        warnings.append(f"transactions: {e}")
    cutoff = (now - timedelta(days=KEEP_DAYS)).date().isoformat()
    uniq = {(t["date"], t["player"], t.get("new_team") or t.get("new_team_text"), t.get("old_team") or t.get("old_team_text")): t
            for t in trades if t["date"] >= cutoff}
    kept = sorted(uniq.values(), key=lambda t: t["date"], reverse=True)
    if fetched and not kept:
        warnings.append(f"{fetched} transaction rows read, 0 trades recognised: check the wording with a sample of the feed")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched_at": now.isoformat(), "seen_until": (newest or (datetime.fromisoformat(seen_until.replace("Z", "+00:00")) if seen_until else now)).isoformat(),
                               "trades": kept, "warnings": warnings}, ensure_ascii=False), encoding="utf-8")
    print(f"{fetched} transaction rows read, {len(kept)} trades kept")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
