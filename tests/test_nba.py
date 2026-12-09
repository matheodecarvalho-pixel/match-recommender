import json, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "nba"))
import fetch_nba, score_nba, fetch_trades

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
CFG = json.loads((ROOT / "nba" / "config" / "scoring.json").read_text(encoding="utf-8"))


def side(i, abbr, name, rec, pts=None, who=None):
    lead = {"points": {"player": who, "value": pts}} if who else {}
    return {"id": i, "abbr": abbr, "name": name, "logo": None, "record": rec, "leaders": lead}


def game(**kw):
    g = {"id": "1", "kickoff_utc": "2026-12-10T01:00:00Z", "status": "STATUS_SCHEDULED", "season_type": 2, "note": None,
         "home": side("13", "LAL", "Los Angeles Lakers", "18-5", 28, "Star A"),
         "away": side("2", "BOS", "Boston Celtics", "17-6", 27, "Star B"), "spread": -2.5, "over_under": 238.0, "broadcasts": ["ESPN"]}
    g.update(kw)
    return g


STANDINGS = {"13": {"seed": 2, "win_pct": 0.78, "l10": "8-2", "points_for": 118, "points_against": 112},
             "2": {"seed": 3, "win_pct": 0.74, "l10": "7-3", "points_for": 117, "points_against": 110}}


NO_LISTS = {**CFG, "weekly_lists": {"max_age_days": -1}}  # ignore the seeded weekly lists in these tests


def run(g, injuries=None, cfg=NO_LISTS, trades=None, prior=None, standings=None):
    raw = {"games": [g], "standings": standings or STANDINGS, "injuries": injuries or {}, "trades": trades or [],
           "prior_standings": prior or {}}
    return score_nba.build(raw, cfg, NOW)["matches"]


def test_profiles_sum_to_120():
    assert all(sum(p.values()) == 120 for p in CFG["profiles"].values())


def test_profile_detection():
    assert score_nba.profile_for(game()) == "regular"
    assert score_nba.profile_for(game(season_type=3)) == "playoffs"
    assert score_nba.profile_for(game(note="Emirates NBA Cup - Semifinals")) == "cup_knockout"
    assert score_nba.profile_for(game(note="Emirates NBA Cup - East Group A")) == "regular"


def test_big_game_scores_high_and_is_capped():
    m = run(game())[0]
    assert 70 <= m["score"] <= 100 and m["must_watch"]  # Lakers v Celtics is a tier-1 rivalry
    assert m["story"] and all(len(m["story"].split(" · ")) <= 3 for _ in [0])


def test_out_star_loses_points_and_day_to_day_is_discounted():
    base = run(game())[0]["breakdown"]["stars"]["points"]
    dtd = run(game(), {"13": [{"player": "Star A", "status": "Day-To-Day"}]})[0]["breakdown"]["stars"]["points"]
    out = run(game(), {"13": [{"player": "Star A", "status": "Out"}]})[0]["breakdown"]["stars"]["points"]
    assert base > dtd > out


def test_missing_data_scores_zero_and_is_not_in_story():
    g = game(spread=None, over_under=None)
    g["home"]["leaders"], g["away"]["leaders"] = {}, {}
    m = run(g)[0]
    assert m["breakdown"]["stars"]["points"] == 0 and "reason" not in m["breakdown"]["stars"]
    assert m["breakdown"]["former_team"]["points"] == 0


def test_past_and_far_games_are_skipped():
    assert run(game(status="STATUS_FINAL")) == []
    assert run(game(kickoff_utc="2026-12-30T01:00:00Z")) == []


def test_paris_day_is_the_paris_date():
    assert run(game(kickoff_utc="2026-12-10T01:00:00Z"))[0]["day"] == "2026-12-10"
    assert run(game(kickoff_utc="2026-12-10T00:30:00Z"))[0]["kickoff_paris"].endswith("+01:00")


def test_unknown_team_is_logged_not_dropped():
    g = game()
    g["home"]["id"], g["home"]["abbr"], g["home"]["name"] = "999", "XXX", "Seattle Foo"
    res = score_nba.build({"games": [g], "standings": STANDINGS, "injuries": {}}, CFG, NOW)
    assert len(res["matches"]) == 1 and any("Seattle Foo" in w for w in res["warnings"])


def test_parsers_survive_empty_and_odd_payloads():
    assert fetch_nba.parse_scoreboard({}) == [] and fetch_nba.parse_standings({}) == {} and fetch_nba.parse_injuries({}) == {}
    ev = {"events": [{"id": 5, "date": "2026-12-10T01:00:00Z", "competitions": [{"competitors": [
        {"homeAway": "home", "team": {"id": 13, "abbreviation": "LAL", "displayName": "Los Angeles Lakers"}},
        {"homeAway": "away", "team": {"id": 2, "abbreviation": "BOS", "displayName": "Boston Celtics"}}]}]}]}
    g = fetch_nba.parse_scoreboard(ev)[0]
    assert g["home"]["id"] == "13" and g["spread"] is None and g["broadcasts"] == []


def test_teams_file_has_30_unique_teams():
    reg = score_nba.load_teams()
    assert len(reg["id"]) == len(reg["abbr"]) == 30


def test_standings_parser_handles_nested_divisions_and_l10_summary():
    entry = {"team": {"id": "15", "abbreviation": "MIL", "displayName": "Milwaukee Bucks"},
             "stats": [{"name": "wins", "type": "wins", "value": 14}, {"name": "winPercent", "value": 0.6},
                       {"name": "playoffSeed", "value": 3}, {"name": "Last Ten Games", "type": "lasttengames", "summary": "4-6"}]}
    flat = {"children": [{"name": "Eastern Conference", "standings": {"entries": [entry]}}]}
    nested = {"children": [{"name": "Eastern Conference", "children": [{"name": "Central", "standings": {"entries": [entry]}}]}]}
    for payload in (flat, nested):
        row = fetch_nba.parse_standings(payload)["15"]
        assert row["conference"] == "East" and row["seed"] == 3 and row["l10"] == "4-6" and row["win_pct"] == 0.6


def test_mvp_ladder_makes_a_star_and_injury_discounts_him(tmp_path, monkeypatch):
    g = game()
    g["home"]["leaders"], g["away"]["leaders"] = {}, {}
    ladder = [{"rank": 1, "player": "Star A", "team": "Los Angeles Lakers"}]
    base = score_nba.star_value(g["home"], [], CFG, ladder)[0]
    out = score_nba.star_value(g["home"], [{"player": "Star A", "status": "Out"}], CFG, ladder)[0]
    assert base == 1.0 and out == 0.0
    assert score_nba.star_value(g["away"], [], CFG, ladder)[0] == 0.0


def test_stale_or_missing_weekly_list_is_ignored():
    assert score_nba.load_list("does_not_exist.json", CFG, NOW) == []
    old = datetime(2027, 3, 1, tzinfo=timezone.utc)  # far past max_age_days after the seeded ladder
    assert score_nba.load_list("mvp_ladder.json", CFG, old) == []
    assert len(score_nba.load_list("mvp_ladder.json", CFG, NOW)) == 10


def test_power_rankings_blend_into_quality():
    lists = {"ladder": [], "power": [{"rank": 1, "team": "Los Angeles Lakers"}, {"rank": 2, "team": "Boston Celtics"}]}
    g = game()
    sig = score_nba.signals(g, STANDINGS, {}, [None, None], {}, CFG, "regular", lists)
    assert "Power rankings #1 v #2" in sig["quality"][1]


def test_finished_games_go_to_recent_with_final_score():
    g = game(status="STATUS_FINAL", kickoff_utc="2026-12-09T01:00:00Z")
    g["home"]["score"], g["away"]["score"] = 110, 104
    res = score_nba.build({"games": [g], "standings": STANDINGS, "injuries": {}}, CFG, NOW)
    assert res["matches"] == [] and res["recent"][0]["final"] == {"home": 110, "away": 104}


# --- injury age, surprise, former team, trade parsing -------------------------------------------------

def test_stale_day_to_day_is_dropped_but_old_out_stays():
    inj = {"13": [{"player": "Star A", "status": "Day-To-Day", "date": "2026-09-01T00:00Z"}]}
    assert score_nba.fresh_injuries(inj, NOW, CFG)["13"] == []
    inj = {"13": [{"player": "Star A", "status": "Out", "date": "2026-09-01T00:00Z"}]}
    assert len(score_nba.fresh_injuries(inj, NOW, CFG)["13"]) == 1
    inj = {"13": [{"player": "Star A", "status": "Day-To-Day", "date": "2026-12-07T00:00Z"}]}
    assert len(score_nba.fresh_injuries(inj, NOW, CFG)["13"]) == 1


def test_surprise_needs_last_season_and_games_played():
    st = {"13": {**STANDINGS["13"], "wins": 18, "losses": 5, "win_pct": 0.78},
          "2": {**STANDINGS["2"], "wins": 17, "losses": 6, "win_pct": 0.74}}
    assert run(game(), standings=st)[0]["breakdown"]["surprise"]["value"] == 0.0  # no prior table
    prior = {"13": {"wins": 30, "losses": 52, "win_pct": 0.366}, "2": {"wins": 60, "losses": 22, "win_pct": 0.73}}
    b = run(game(), standings=st, prior=prior)[0]["breakdown"]["surprise"]
    assert b["value"] > 0.3 and "Lakers 18-5 after 30-52 last season" in b["reason"]
    few = {k: {**v, "wins": 4, "losses": 4} for k, v in st.items()}
    assert run(game(), standings=few, prior=prior)[0]["breakdown"]["surprise"]["value"] == 0.0


def test_former_team_only_for_a_trade_between_these_two_clubs():
    t = [{"player": "Star A", "new_team": "Los Angeles Lakers", "old_team_text": "the Boston Celtics", "date": "2026-07-20"}]
    b = run(game(), trades=t)[0]["breakdown"]["former_team"]
    assert b["value"] == 1.0 and b["reason"] == "Star A faces his former team"  # points leader
    other = [{"player": "Star A", "new_team": "Los Angeles Lakers", "old_team_text": "the Miami Heat", "date": "2026-07-20"}]
    assert run(game(), trades=other)[0]["breakdown"]["former_team"]["value"] == 0.0
    old = [{**t[0], "date": "2025-01-01"}]
    assert run(game(), trades=old)[0]["breakdown"]["former_team"]["value"] == 0.0


def test_former_team_skips_injured_out_player_and_rotation_player_scores_less():
    t = [{"player": "Role Guy", "new_team": "Los Angeles Lakers", "old_team_text": "Celtics", "date": "2026-10-01"}]
    assert run(game(), trades=t)[0]["breakdown"]["former_team"]["value"] == 0.4
    out = {"13": [{"player": "Role Guy", "status": "Out", "date": "2026-12-08T00:00Z"}]}
    assert run(game(), trades=t, injuries=out)[0]["breakdown"]["former_team"]["value"] == 0.0


def test_parse_trade_lines():
    import fetch_trades as ft
    a = ft.parse_trade("Acquired G Jane Doe from the Boston Celtics in exchange for a 2029 second-round pick", "Los Angeles Lakers")
    assert a == {"player": "Jane Doe", "new_team": "Los Angeles Lakers", "old_team_text": "Boston Celtics"}
    b = ft.parse_trade("Traded F John Roe to the Miami Heat for cash", "Boston Celtics")
    assert b == {"player": "John Roe", "new_team_text": "Miami Heat", "old_team": "Boston Celtics"}
    assert ft.parse_trade("Signed G Cam Thomas to a rest-of-season deal and waived C Tony Bradley", "Utah Jazz") is None
    assert ft.parse_trade("Assigned C Moussa Cisse to the G-League", "Dallas Mavericks") is None


def test_full_season_check():
    ok = {str(i): {"wins": 40, "losses": 42} for i in range(30)}
    assert fetch_nba.full_season(ok)
    assert not fetch_nba.full_season({str(i): {"wins": 10, "losses": 12} for i in range(30)})
    assert not fetch_nba.full_season({})
