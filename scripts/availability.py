"""Who is out: a hand-kept list plus the injuries feed, used to drop revenge flags for absent players.

Two sources, both optional:
- data/unavailable.json: entries kept by hand. Each needs an "until" date, so a forgotten entry
  cannot hide a player forever.
- output/injuries.json: written by fetch_injuries.py (API-Football). Ignored when older than
  MAX_FEED_AGE_DAYS, so a broken fetch never freezes stale news into the site.

Only players the sources call out. A player who is fit but benched still counts: he can come on.
"""
import json
import unicodedata
from datetime import date, datetime, timezone

MAX_FEED_AGE_DAYS = 3


def norm(name):
    """Lowercase, accents stripped, letters and single spaces only: 'Šeško' -> 'sesko'."""
    base = unicodedata.normalize("NFKD", name or "")
    base = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join("".join(c if c.isalpha() else " " for c in base.lower()).split())


def same_person(a, b):
    """Full names match, or surname and first initial match ('B. Sesko' v 'Benjamin Sesko')."""
    a, b = norm(a).split(), norm(b).split()
    if not a or not b:
        return False
    if a == b:
        return True
    return a[-1] == b[-1] and a[0][0] == b[0][0] and (len(a[0]) == 1 or len(b[0]) == 1)


class Availability:
    def __init__(self, manual=None, feed=None, today=None, warnings=None):
        self.today = today or date.today()
        self.entries = []  # (name, until date or None, reason, source)
        for e in (manual or {}).get("players", []):
            try:
                until = date.fromisoformat(e["until"])
            except (KeyError, ValueError):
                if warnings is not None:
                    warnings.append(f"unavailable.json: '{e.get('name')}' has no valid 'until' date, ignored")
                continue
            self.entries.append((e["name"], until, e.get("reason", ""), "manual"))
        if feed:
            fetched = datetime.fromisoformat(feed["fetched_at"])
            age = (datetime.now(timezone.utc) - fetched.astimezone(timezone.utc)).days
            if age > MAX_FEED_AGE_DAYS:
                if warnings is not None:
                    warnings.append(f"injuries.json is {age} days old: injuries feed ignored")
            else:
                for p in feed.get("players", []):
                    if p.get("status") == "out":
                        self.entries.append((p["name"], None, p.get("reason", ""), "feed"))

    def is_out(self, name, on_day):
        """True when a source says this player misses a match on on_day (a date)."""
        for entry, until, _reason, _source in self.entries:
            if until is not None and on_day > until:
                continue
            if same_person(entry, name):
                return True
        return False


def load(root, today=None, warnings=None):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return Availability(read(root / "data" / "unavailable.json"),
                        read(root / "output" / "injuries.json"), today, warnings)
