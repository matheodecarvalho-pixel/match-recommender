from datetime import datetime, timedelta, timezone

from lineups import fetch, in_squad, squad_names

NOW = datetime(2026, 12, 8, 19, 30, tzinfo=timezone.utc)


def summary(n_per_side):
    side = lambda tag: {"homeAway": tag, "roster": [{"athlete": {"displayName": f"{tag} Player {i}"}, "starter": i < 11}
                                                   for i in range(n_per_side)]}
    return {"rosters": [side("home"), side("away")]}


def test_only_a_full_squad_list_counts():
    assert len(squad_names(summary(20))) == 40
    assert squad_names(summary(11)) is None  # starting XIs only: no conclusion about the bench
    assert squad_names({}) is None


def test_name_matching_is_loose_enough_for_short_names_and_accents():
    squad = ["Rodri", "Robert Lewandowski", "Benjamin Šeško"]
    assert in_squad("Rodri", squad)
    assert in_squad("Benjamin Sesko", squad)
    assert not in_squad("Marcus Rashford", squad)
    assert in_squad("Li", squad)  # nothing to compare: never dropped on a guess


class FakeResponse:
    def __init__(self, data): self.data = data
    def raise_for_status(self): pass
    def json(self): return self.data


def test_fetch_only_asks_for_matches_about_to_start():
    soon = {"id": "fd-1", "home": "A", "away": "B", "kickoff_utc": NOW + timedelta(minutes=60)}
    later = {"id": "fd-2", "home": "C", "away": "D", "kickoff_utc": NOW + timedelta(hours=6)}
    unknown = {"id": "fd-3", "home": "E", "away": "F", "kickoff_utc": NOW + timedelta(minutes=30)}
    ids = {"fd-1": {"league": "uefa.champions", "id": "1"}, "fd-2": {"league": "uefa.champions", "id": "2"}}
    calls = []

    def get(url, **kw):
        calls.append(kw["params"]["event"])
        return FakeResponse(summary(20))

    out = fetch(ids, [soon, later, unknown], NOW, get=get, sleep=lambda s: None)
    assert calls == ["1"] and list(out) == ["fd-1"]
