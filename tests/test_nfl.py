import json, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "nfl"))
import fetch_nfl, score_nfl

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
CFG = json.loads((ROOT / "nfl" / "config" / "scoring.json").read_text(encoding="utf-8"))


def side(i, abbr, name, rec, **leaders):
    lead = {k: {"player": p, "value": v} for k, (p, v) in leaders.items()}
    return {"id": i, "abbr": abbr, "name": name, "logo": None, "record": rec, "leaders": lead}


def game(**kw):
    g = {"id": "1", "kickoff_utc": "2026-12-13T18:00:00Z", "status": "STATUS_SCHEDULED", "season_type": 2, "week": 14, "note": None,
         "home": side("12", "KC", "Kansas City Chiefs", "10-3", passingYards=("Patrick Mahomes", 3380)),
         "away": side("2", "BUF", "Buffalo Bills", "10-3", passingYards=("Josh Allen", 3250)),
         "spread": -2.5, "over_under": 49.5, "broadcasts": ["CBS"]}
    g.update(kw)
    return g


def row(w, l, pct, streak="W3", pf=26.0, pa=20.0):
    return {"wins": w, "losses": l, "ties": 0, "win_pct": pct, "points_for": pf, "points_against": pa, "streak": streak}


# AFC: KC 1st, BUF 2nd by win pct, plus fillers so ranks are meaningful
STANDINGS = {"12": row(10, 3, 0.769), "2": row(10, 3, 0.769, "W4"), "17": row(4, 9, 0.308, "L2"), "20": row(3, 10, 0.231, "L5")}


FILLERS = {i: row(8, 5, 0.6) for i in ("33", "4", "5", "7", "34", "11", "30", "13", "24", "15", "23", "10")}


def run(g, standings=None, injuries=None):
    raw = {"games": [g], "standings": STANDINGS if standings is None else standings, "injuries": injuries or {}}
    return score_nfl.build(raw, CFG, NOW)["matches"]


def test_profiles_sum_to_120():
    assert all(sum(p.values()) == 120 for p in CFG["profiles"].values())


def test_team_file_is_complete():
    reg = score_nfl.load_teams()
    assert len(reg["id"]) == 32
    assert sum(1 for t in reg["id"].values() if t["conference"] == "AFC") == 16
    assert all(t["division"].startswith(t["conference"]) for t in reg["id"].values())


def test_big_game_scores_high_and_has_reasons():
    m = run(game())[0]
    assert m["score"] >= 70 and m["competition"] == "NFL" and m["week"] == 14
    assert m["story"] and m["breakdown"]["closeness"]["value"] > 0.7


def test_bad_teams_far_from_the_race_score_low():
    g = game(home=side("17", "NE", "New England Patriots", "4-9"), away=side("20", "NYJ", "New York Jets", "3-10"), spread=-9.0, over_under=38.0)
    m = run(g, standings={**STANDINGS, **FILLERS})[0]
    assert m["score"] < 45 and m["breakdown"]["stakes"]["value"] < 0.5


def test_star_qb_out_removes_the_star_points():
    inj = {"12": [{"player": "Patrick Mahomes", "status": "Out", "date": "2026-12-08T00:00Z"}],
           "2": [{"player": "Josh Allen", "status": "Out", "date": "2026-12-08T00:00Z"}]}
    assert run(game(), injuries=inj)[0]["breakdown"]["stars"]["value"] == 0.0
    assert run(game())[0]["breakdown"]["stars"]["value"] > 0.7


def test_doubtful_discounts_and_questionable_less():
    d = {"12": [{"player": "Patrick Mahomes", "status": "Doubtful", "date": "2026-12-08T00:00Z"}]}
    q = {"12": [{"player": "Patrick Mahomes", "status": "Questionable", "date": "2026-12-08T00:00Z"}]}
    assert run(game(), injuries=d)[0]["breakdown"]["stars"]["value"] < run(game(), injuries=q)[0]["breakdown"]["stars"]["value"] < run(game())[0]["breakdown"]["stars"]["value"]


def test_injured_reserve_entry_stays_however_old():
    inj = {"12": [{"player": "Patrick Mahomes", "status": "Injured Reserve", "date": "2026-09-20T00:00Z"}]}
    assert run(game(), injuries=inj)[0]["breakdown"]["stars"]["value"] < run(game())[0]["breakdown"]["stars"]["value"]


def test_divisional_game_and_hand_picked_rivalry():
    chi = game(home=side("3", "CHI", "Chicago Bears", "8-5"), away=side("9", "GB", "Green Bay Packers", "9-4"))
    assert run(chi)[0]["breakdown"]["rivalry"]["value"] == 1.0  # hand-picked tier 1
    mia = game(home=side("15", "MIA", "Miami Dolphins", "6-7"), away=side("20", "NYJ", "New York Jets", "3-10"))
    b = run(mia)[0]["breakdown"]["rivalry"]
    assert b["value"] == 0.5 and b["reason"] == "Divisional game"
    assert run(game())[0]["breakdown"]["rivalry"]["value"] == 0.8  # Chiefs v Bills, hand-picked tier 2


def test_win_streak_reason():
    b = run(game())[0]["breakdown"]["form"]
    assert b["value"] > 0.4 and "4-game win streak" in b["reason"]


def test_playoffs_use_their_profile_and_super_bowl_bonus():
    m = run(game(season_type=3, note="Super Bowl LXI"))[0]
    assert m["profile"] == "playoffs" and m["competition"] == "NFL playoffs" and m["breakdown"]["stakes"]["value"] == 1.0
    assert m["score"] >= run(game())[0]["score"] and m["score"] == 100  # capped


def test_missing_data_scores_zero_and_never_crashes():
    g = game(spread=None, over_under=None, home=side("12", "KC", "Kansas City Chiefs", None), away=side("2", "BUF", "Buffalo Bills", None))
    m = run(g, standings={})[0]
    assert m["breakdown"]["stakes"]["value"] == 0.0 and m["breakdown"]["style"]["value"] == 0.0
    assert 0 <= m["score"] <= 100


def test_only_scheduled_games_inside_the_window_are_ranked_and_finals_go_to_recent():
    res = score_nfl.build({"games": [game(id="2", kickoff_utc="2026-12-25T18:00:00Z"), game(id="3", status="STATUS_FINAL", kickoff_utc="2026-12-08T18:00:00Z")],
                           "standings": STANDINGS, "injuries": {}}, CFG, NOW)
    assert res["matches"] == [] and len(res["recent"]) == 1 and "final" in res["recent"][0]


def test_conference_ranks_are_our_own_count():
    reg = score_nfl.load_teams()
    rk = score_nfl.ranks(STANDINGS, reg)
    assert rk["12"] == 1 and rk["2"] == 2 and rk["20"] == 4


def test_parse_standings_nested_with_ties_and_totals():
    payload = {"children": [{"name": "American Football Conference", "children": [{"name": "AFC East", "standings": {"entries": [
        {"team": {"id": "2", "abbreviation": "BUF", "displayName": "Buffalo Bills"},
         "stats": [{"name": "wins", "value": 10}, {"name": "losses", "value": 2}, {"name": "ties", "value": 1},
                   {"name": "pointsFor", "value": 390}, {"name": "pointsAgainst", "value": 260},
                   {"name": "streak", "displayValue": "W4", "value": 4}]}]}}]}]}
    r = fetch_nfl.parse_standings(payload)["2"]
    assert r["wins"] == 10 and r["ties"] == 1 and r["streak"] == "W4"
    assert abs(r["points_for"] - 30.0) < 1e-9 and abs(r["win_pct"] - 10.5 / 13) < 1e-9


def _form_games():
    fin = lambda i, day, hs, as_: {"id": i, "kickoff_utc": f"2026-12-{day:02d}T18:00:00Z", "status": "STATUS_FINAL",
                                   "home": {"id": "1", "abbr": "AAA", "score": hs}, "away": {"id": "2", "abbr": "BBB", "score": as_}}
    return [fin(str(d), d, 20 + d % 3, 20) for d in range(1, 8)] + [fin("x", 9, 17, 17),
            {"id": "y", "kickoff_utc": "2026-12-10T18:00:00Z", "status": "STATUS_SCHEDULED", "home": {"id": "1", "score": None}, "away": {"id": "2", "score": None}}]


def test_recent_form_keeps_last_five_oldest_first_and_handles_ties(monkeypatch):
    import fetch_nba
    games = _form_games()
    monkeypatch.setattr(fetch_nba, "parse_scoreboard", lambda payload: games if payload.get("first") else [])
    calls = []
    class F:
        def get(self, url, tag, **p):
            calls.append(p["dates"]); return {"first": len(calls) == 1}
    w = []
    out = fetch_nba.recent_form(F(), "x", 6, "t", w)
    assert len(calls) == 7 and all(len(d) == 8 for d in calls)  # one request per day, today included
    assert len(out["1"]) == 5 and out["1"][-1] == ["D", "17-17", "BBB"] and out["2"][-1][0] == "D"
    assert w == []


def test_recent_form_skips_weekdays_and_gives_nothing_if_a_day_fails(monkeypatch, tmp_path):
    import fetch_nba
    monkeypatch.setattr(fetch_nba, "parse_scoreboard", lambda payload: _form_games())
    calls = []
    class Ok:
        def get(self, url, tag, **p): calls.append(p["dates"]); return {}
    fetch_nba.recent_form(Ok(), "x", 13, "t", [], skip_weekdays=(1, 2))
    assert len(calls) == 14 - 4  # two weeks, no Tuesdays or Wednesdays
    class Bad:
        n = 0
        def get(self, url, tag, **p):
            Bad.n += 1
            if Bad.n == 3: raise RuntimeError("400")
            return {}
    w = []
    assert fetch_nba.recent_form(Bad(), "x", 6, "t", w, cache=tmp_path / "c.json") == {} and "400" in w[0]
    assert not (tmp_path / "c.json").exists()


def test_recent_form_is_cached_between_runs(monkeypatch, tmp_path):
    import fetch_nba
    monkeypatch.setattr(fetch_nba, "parse_scoreboard", lambda payload: _form_games())
    calls = []
    class F:
        def get(self, url, tag, **p): calls.append(1); return {}
    cache = tmp_path / "form" / "t.json"
    first = fetch_nba.recent_form(F(), "x", 3, "t", [], cache=cache)
    n = len(calls)
    assert first and cache.exists() and fetch_nba.recent_form(F(), "x", 3, "t", [], cache=cache) == first and len(calls) == n


def test_scored_games_carry_both_teams_form():
    raw = {"games": [game()], "standings": STANDINGS, "injuries": {}, "form": {"12": [["W", "27-20", "LV"]], "2": [["L", "17-24", "MIA"]]}}
    m = score_nfl.build(raw, CFG, NOW)["matches"][0]
    assert m["home_form"] == [["W", "27-20", "LV"]] and m["away_form"][0][0] == "L"
    assert score_nfl.build({"games": [game()], "standings": STANDINGS, "injuries": {}}, CFG, NOW)["matches"][0]["home_form"] is None
