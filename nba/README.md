# NBA section (eyeball.observer/nba/)

Same idea as football: every game in the next 7 days scored 0-100 with the reasons in one line.

## Pipeline
- `nba/fetch_nba.py`: ESPN public JSON (scoreboard, standings, injuries) -> `output/nba_raw.json`. `--debug` dumps raw responses to `output/nba_debug/`. Runs in the 30-minute and daily jobs, allowed to fail so football is never blocked.
- `nba/score_nba.py`: scores games -> `output/nba_matches_ranked.json` (upcoming `matches`, finished `recent`).
- `nba/config/scoring.json`: every number. Three profiles, each summing to 120: `regular`, `cup_knockout`, `playoffs`. Stage bonus, injury factors (Out = 0, Day-To-Day = 0.6), `scale.reference` (copied from football, 92, **still to calibrate on a real week**).

## Signals
stakes, quality (win % blended with ESPN Power Rankings), stars (points leader or MVP ladder top 10, discounted by injuries), closeness (spread, else record gap), form (last 10), rivalry (`data/rivalries.json`, hand-picked, to review), style and pace (bookmaker total, else points for plus against). Return to former team: a trade between exactly these two clubs, read from ESPN's transactions feed by `fetch_trades.py` (daily; only lines naming both clubs count, signings never do; a player listed Out is skipped). Surprise team: win % now against last season's final table, from ESPN standings for last season (accepted only if all 30 teams show a complete 82-game record), after 10 games. Injury entries older than 45 days are ignored unless the player is Out. If a feed changes shape, the signal scores 0 and a warning is logged; nothing is guessed.

## Weekly lists (updated by two scheduled tasks)
- `data/mvp_ladder.json`: NBA.com Kia MVP Ladder (Shaun Powell), Fridays.
- `data/power_rankings.json`: ESPN NBA Power Rankings, Wednesdays.
A list older than 21 days is ignored, so a missed week never feeds stale data into scores.

## Known limits
ESPN is unofficial and may change. Team ids in `data/teams.json` were written from memory (the first run logs any miss). Injury feed freshness is unmeasured. "Last night" games are scored with today's standings and lists.
