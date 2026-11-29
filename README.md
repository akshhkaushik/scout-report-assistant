# scout-report-assistant

Scouting reports and plain-English player search built entirely on open data.

Type "progressive ball-carrying midfielder" and get ranked players with a written report for each: attacking output, passing and progression, defensive work, and style flags, every number reproducible from the raw event files.

Inspired by Sevilla FC's Scout Advisor, rebuilt on public data so anyone can inspect the method.

## Data and honesty rules
- Source: [StatsBomb open data](https://github.com/statsbomb/open-data), used under their open-data terms (non-commercial, with attribution). Raw data is not redistributed; only derived aggregates ship.
- Coverage: 1,517 matches, the full 2015/16 seasons of La Liga, Ligue 1, Premier League and Serie A. Not current-season data.
- Percentiles are computed within this dataset, not world football, and say so.
- Goals from shot events run about 3% below scoreboard goals (own goals are not shots).
- Player ages are mostly absent, so no age filters.
- Reports are deterministic templates, not an LLM. A sentence only exists if its numbers exist.

## Method
Parse events and lineups, aggregate to per-90 player-seasons, percentiles within position buckets (min 450 minutes), template reports with the source match IDs behind every stat, and a documented plain-English search parser that shows how it read your query.

## Built by
Aksh Kaushik, BITS Pilani. Part of a football analytics portfolio alongside setpiece-press-miner and wind-wc26.
