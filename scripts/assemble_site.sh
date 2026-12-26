#!/usr/bin/env bash
# Builds the folder that goes online: the website, the match data, team pages and calendars.
# Used by both deploy jobs (.github/workflows/daily.yml and refresh.yml), so they can never differ.
# Usage: bash scripts/assemble_site.sh [folder, default _site] [version, default the current commit]
set -euo pipefail
out="${1:-_site}"
version="${2:-$(git rev-parse --short=7 HEAD)}"

mkdir -p "$out"
cp -r site/* "$out"/
cp output/matches_ranked.json output/results.json data/broadcasters.json "$out"/
cp output/nba_matches_ranked.json "$out"/ 2>/dev/null || true
cp output/nfl_matches_ranked.json "$out"/ 2>/dev/null || true
# One subscribable season calendar per team (calendars/<team>.ics).
python scripts/calendars.py "$out/calendars"
# One page of data per team for the My team tab (teams/<team>.json).
python scripts/team_pages.py "$out/teams"
# Every page asks for its own version of our CSS and JS, so browsers never mix old and new files after a deploy.
find "$out" -name "*.html" -exec sed -i -E "s/(href|src)=\"([^\":?]+\.(css|js))\"/\1=\"\2?v=$version\"/g" {} +
