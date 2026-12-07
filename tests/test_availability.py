from datetime import date, datetime, timedelta, timezone

from availability import Availability, norm, same_person
from fetch_injuries import parse
from revenge import Revenge
from teams import Registry

DAY = date(2026, 12, 8)


def test_accents_and_initials_match():
    assert norm("Benjamin Šeško") == "benjamin sesko"
    assert same_person("B. Sesko", "Benjamin Šeško")
    assert not same_person("A. Sesko", "Benjamin Šeško")
    assert not same_person("Benjamin Sesko", "Benjamin Silva")


def test_manual_entry_expires_and_needs_a_date():
    warnings = []
    a = Availability({"players": [{"name": "Benjamin Sesko", "until": "2026-12-31"},
                                  {"name": "No Date"}]}, warnings=warnings)
    assert a.is_out("Benjamin Šeško", DAY)
    assert not a.is_out("Benjamin Šeško", date(2027, 1, 3))
    assert not a.is_out("No Date", DAY)
    assert any("No Date" in w for w in warnings)


def feed(age_days, status="out"):
    return {"fetched_at": (datetime.now(timezone.utc) - timedelta(days=age_days)).isoformat(),
            "players": [{"name": "R. Rodriguez", "team": "Man City", "status": status}]}


def test_feed_only_counts_when_fresh_and_out():
    assert Availability(feed=feed(1)).is_out("Rodri Rodriguez", DAY)
    assert not Availability(feed=feed(1, "doubtful")).is_out("Rodri Rodriguez", DAY)
    warnings = []
    assert not Availability(feed=feed(9), warnings=warnings).is_out("Rodri Rodriguez", DAY)
    assert any("ignored" in w for w in warnings)


def test_parse_marks_only_missing_fixture_as_out_and_skips_old_rows():
    now = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    payload = {"response": [
        {"player": {"name": "A One", "type": "Missing Fixture", "reason": "Knee"}, "team": {"name": "X"},
         "fixture": {"date": "2026-12-08T20:00:00+00:00"}},
        {"player": {"name": "B Two", "type": "Questionable", "reason": "Knock"}, "team": {"name": "Y"},
         "fixture": {"date": "2026-12-09T20:00:00+00:00"}},
        {"player": {"name": "C Old", "type": "Missing Fixture", "reason": "Back"}, "team": {"name": "Z"},
         "fixture": {"date": "2026-10-01T20:00:00+00:00"}},
    ]}
    rows = {r["name"]: r["status"] for r in parse(payload, now)}
    assert rows == {"A One": "out", "B Two": "doubtful"}
