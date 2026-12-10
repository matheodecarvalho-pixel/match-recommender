# NFL section

Every NFL game in the next 7 days, scored 0-100 like the NBA section. Page: `site/nfl/`, data: `output/nfl_matches_ranked.json`.

- `fetch_nfl.py`: ESPN's public feed (scoreboard, standings, injuries) -> `output/nfl_raw.json`. Reuses the HTTP client and parsers of `nba/fetch_nba.py`. `--debug` dumps raw responses to `output/nfl_debug/`.
- `score_nfl.py`: seven signals (on the line, quality, star players, closeness, form, rivalry, scoring), weights in `config/scoring.json`. Two profiles: regular season and playoffs (each sums to 120).
- `data/teams.json`: 32 teams (ESPN ids, conference, division). `data/rivalries.json`: 10 hand-picked rows, to be reviewed; any other divisional game gets a smaller rivalry value.

Honest status (10 Dec 2026): the scoreboard shape and team ids were read from the live feed. The standings field names (wins, losses, ties, streak, points) were not verified, and the sandbox cannot reach ESPN, so the first real check is the first GitHub Actions run (see the warnings in `nfl_matches_ranked.json`). `scale.reference` (92) is copied from the NBA and needs calibrating on real weeks: with sample data a big game already reaches 97. Playoff seeding is our own count by win percentage, not the NFL tie-break rules. Visible wording avoids betting terms ("On the line", "Expected to be tight").
