# Eyeball: build brief

A personal website that answers one question: **which football matches are worth watching this week, and why?**
It ranks every match from the competitions below with a 0-100 "watchability" score and shows the reasons in one line.

Owner: Matheo. Personal use only. **Everything must stay free** (no paid APIs, no paid hosting).

## V1 scope

Competitions:
- Leagues: Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie, Primeira Liga
- Europe: Champions League, Europa League, Conference League

Signals (see `config/scoring.json` for every number):
form, stakes, entertainment, rivalry, closeness, records, revenge games, plus favourite teams and a must-watch override.

**Out of scope for V1:** domestic cups (V2), notifications, paid data.

**Accounts (added Dec 2026, optional):** sign in by email to sync My Feed, My Style, favourites and filters across devices. Supabase free tier (project "Eyeball", EU), schema in `supabase/schema.sql`, client in `site/js/shared/account.js`, details in `supabase/README.md`. The site must keep working fully without an account.

## Stack

- **Data pipeline:** Python 3.11+. Scripts in `scripts/`, output JSON in `output/`.
- **Website:** static site in `site/` (plain HTML, CSS, vanilla JS; no build step). Reads `output/matches_ranked.json`.
- **Schedule:** GitHub Actions, once a day (around 06:00 Paris). Commits fresh JSON; site served by GitHub Pages.
- **Secrets:** `FOOTBALL_DATA_TOKEN` (free key from football-data.org) as an environment variable / repo secret. Never commit it.

## Repo layout

```
CLAUDE.md               this brief
DATA_SOURCES.md         where every piece of data comes from, and what is verified
config/scoring.json     weights, thresholds, story templates (all tunable)
data/rivalries.json     209 rivalries, tier 1-3, with source per row
data/records.json       70 records (holder, value, metric to track, source)
data/teams.csv          201 clubs: canonical name, aliases, provider ID columns
scripts/match_teams.py  fills provider IDs in teams.csv from a provider team list
scripts/scrape_europe.py  daily Europa + Conference League fixtures/results
scripts/build_teams.py  regenerates teams.csv from the data files
scripts/scrape_transfermarkt.py  squads + managers with previous club (twice a season)
scripts/revenge.py      revenge flags from the newest Transfermarkt snapshot
nba/                    NBA section: fetch_nba.py, score_nba.py, config, data (see nba/README.md)
nfl/                    NFL section: fetch_nfl.py, score_nfl.py, config, data (see nfl/README.md)
brand/                  logo files (SVG/PNG) and BRAND.md: colours, fonts, usage
output/                 generated JSON (pipeline writes here)
site/                   the website (map below)
scripts/assemble_site.sh  builds the folder that goes online; both deploy jobs use it
tests/                  run with `python -m pytest -q tests`
```

## Website map: where to change what

Pages: `site/index.html` (football), `site/nba/index.html`, `site/nfl/index.html`, and the legal pages. No build step: each page lists its files in order, `main.js` last.

| To change | Edit |
|---|---|
| A football match card | `site/js/football/cards.js`, look in `site/css/cards.css` |
| Football "This week" list, reel, Best match button | `site/js/football/week.js` |
| Results tab / My team tab | `site/js/football/results.js` / `my-team.js` |
| My Feed / My Style: questions, sliders, texts | `site/js/football/feed-options.js` / `style-options.js` |
| My Feed / My Style: how the panels work | `site/js/football/my-feed.js` / `my-style.js` |
| How a score is personalised on the device | `site/js/football/scoring.js` |
| TV channels | `site/js/football/watch.js` |
| Tabs, sort, competitions, favourites | `site/js/football/filters.js` |
| Football live scores / stats in an open card | `site/js/football/live.js` / `match-centre.js` |
| Home page | `site/js/football/landing.js`, `site/css/landing.css` |
| Only the NBA, or only the NFL (names, labels, colours) | `site/js/us-sports/nba.js` or `nfl.js`, `site/css/theme-nba.css` or `theme-nfl.css` |
| Both NBA and NFL | the other files in `site/js/us-sports/` |
| Saving and loading (settings, data files) | `site/js/shared/storage.js` |
| Dates, form dots, reel, score ring, Live now button | `site/js/shared/` (one file each) |
| Sign-in and sync | `site/js/shared/account.js`, `supabase/schema.sql` |
| Buttons, colours, fonts, dialogs | `site/css/base.css` |
| Animations and "reduce motion" | `site/css/motion.css` |

## Data sources (details in DATA_SOURCES.md)

| Data | Source | Cadence |
|---|---|---|
| 7 leagues + Champions League: fixtures, results, standings, top scorers | football-data.org v4, free tier (10 requests/min, delayed scores) | Daily |
| Europa League + Conference League: fixtures, results, league-phase table | ESPN public JSON feed via `scripts/scrape_europe.py` (Football Web Pages is behind Cloudflare) | Daily |
| Revenge games: player and manager moves | Transfermarkt, scraped (no official API) | Twice a season, after each transfer window closes |
| Rivalries | `data/rivalries.json` | Static |
| Records | `data/records.json` | Refresh at season start |

Rules for scraping: identify the client in the User-Agent, wait at least 4 seconds between requests, cache everything, never re-fetch what hasn't changed. Respect football-data.org's 10 requests/min limit with a client-side throttle.

## Pipeline (daily run)

1. **Fetch** fixtures/results/standings/scorers for the 8 football-data.org competitions; run `scrape_europe.py` for Europa/Conference League.
2. **Normalise team names** to `data/teams.csv` canonical names (match by provider ID, else by alias). Log any unmatched name; never silently drop a match.
3. **Compute per-team stats:** last-N form (points per game), goals for/against, table position, points gaps, current win and unbeaten streaks.
4. **Track records:**
   - Team records (streaks, points/goals pace): compute from results.
   - Player season goals: from football-data.org `scorers`.
   - Player scoring streaks: compare today's `scorers` snapshot with the previous one (keep snapshots in `output/scorers_history/`). If a player's goal total rose after his team played, his streak continues; if his team played and it didn't rise, it resets.
   - Show **distance** to the record, never a prediction ("2 goals from the record", "needs to score in 2 more games").
5. **Revenge flags:** from the latest Transfermarkt snapshot, flag a match if a player or manager in one squad joined from the opponent within `transfer_window_months`.
6. **Score** every match in the next 7 days with `config/scoring.json`: each signal 0-1, weighted to 0-100, plus competition bonus and favourite boost, capped at 100.
7. **Must-watch:** score ≥ threshold or tier-1 rivalry. Must-watch matches always rank above favourite-team matches.
8. **Story line:** top `max_reasons` contributing signals, using the templates. Every reason must come from real data; if a value is missing, drop that reason rather than invent one.
9. **Write** `output/matches_ranked.json` (one object per match: competition, kickoff in Europe/Paris, teams, score, must_watch, story, and the per-signal breakdown).

## Website (V1)

- One page: this week's matches, ranked by score, grouped by day.
- Each card: kickoff (Paris time), competition, teams, score, must-watch badge, story line.
- Tap a card to see the score breakdown per signal (transparency is a core feature).
- Filter by competition. Favourite teams picker, saved in `localStorage` (wrap in try/catch).
- Works well on a phone.
- Use the identity in `brand/BRAND.md`: night background, chalk text, emerald accent, Bricolage Grotesque + Instrument Sans, `brand/logo.svg` in the header, `brand/favicon.svg` as favicon.
- Icons: one SVG per file in `site/icons/` (rules in `brand/icon-prompts.md`). After adding or editing one, run `python scripts/build_icons.py` to regenerate `site/js/shared/icons.js`; use it as `<span class="icon i-NAME" aria-hidden="true"></span>` in HTML or `icon("NAME")` in JavaScript.

## Build order

1. football-data.org client + throttle; fetch the 8 competitions; save raw JSON.
2. Run `scripts/match_teams.py` against each provider's team list; fix unmatched names in `data/teams.csv`.
3. Run `scripts/scrape_europe.py` once; if it finds 0 matches, use its `--debug` mode and fix the parser.
4. Stats + scoring engine + story lines, with unit tests on hand-made fixtures.
5. Record tracking (team records first, then the scorers-diff streaks).
6. Static site.
7. GitHub Actions daily job + GitHub Pages.
8. Transfermarkt scraper + revenge flags (last, since it runs twice a season).

## Known caveats (check before trusting output)

- `scrape_europe.py` and `match_teams.py` were tested only on sample data; their first real run is the true test.
- `data/records.json`: rows with a `note` flagged "verify" (all Ligue 1, 4 Serie A, Neuer's Bundesliga clean sheets) need checking against the live source. Serie A, Eredivisie and Primeira Liga are missing team records.
- ESPN kickoff times are UTC: convert with `zoneinfo` to Europe/Paris, never by adding a fixed hour. The ESPN feed is unofficial and may change.
- Transfermarkt has no official API and its terms on scraping weren't confirmed: fine for personal use, re-check before any public launch.

## Keep it tidy

- One job per file, named after what it does, with one line at the top saying so. No file over 300 lines (`tests/test_structure.py` checks). Five older Python files are over: they may not grow, and get split when next worked on.
- Before writing anything new, look in the map above and in `site/js/shared/` for something that already does it. Used by two pages: it goes in `shared/`.
- A new file goes in the page's script list (before `main.js`) and in the map above.
- Tidying never changes what the site does. Do it in its own pull request, one folder at a time.

## Accessibility rules

- Every button and field has a clear name, every image an `alt` (empty when decorative), and everything works with the keyboard alone.
- Text contrast is at least 4.5:1. Use `--link`, not `--accent`, for coloured text.
- Colour is never the only signal: add a word, a number or a shape (a loss in the form dots is an empty ring).
- No text under 12 px. Colours come from the variables in `base.css` and the two theme files.
- Nothing blinks or moves by itself for more than 5 seconds, and "reduce motion" switches movement off.
- Nothing runs past the edge at 320 px wide. No two elements share an `id`.
- After a visible change, run axe-core on the changed screens and fix every WCAG finding before merging.

## Security rules

- No secret ever goes in the repo, public or private, nor in `site/`, which every visitor can read. Secrets live in GitHub Actions secrets or a local `.env` (ignored by Git). The Supabase publishable key is public by design; the Supabase secret key is never used.
- Every Supabase table has row-level security on, and each policy checks `auth.uid()`. Never trust a user ID, price, role or limit sent by the browser: the database checks it.
- Text from people or feeds goes on the page with `el()` or `textContent`, never `innerHTML`. To refill a node use `fill()`, not `replaceChildren()` with empty slots (it prints "null").
- No analytics or tracking (removed 26 Dec 2026 to avoid needing consent). Adding any means updating the privacy and cookies pages and checking the CNIL consent rules first.
- No admin page, payments, uploads or AI chat today. Before adding one, plan its server-side checks first and ask Matheo.

## Working rules

- Free only. If a feature needs paid data, stop and say so instead of adding it.
- Never invent data. Missing data means the signal scores 0 and the story skips it.
- Keep every tunable number in `config/scoring.json`, not in code.
- Small commits, one step of the build order at a time.
