# Architecture: scout-report-assistant

## Shape
Batch pipeline (Python, stdlib-first) produces static JSON artifacts.
The web app is a static site that loads those artifacts. No server, no
database in production, no secrets. Everything reproducible from raw data.

```
statsbomb/open-data (raw JSON over HTTP, cached on disk)
        |
        v
[src/fetch.py]    match list + events + lineups, cached in data/raw/
        |
        v
[src/parse.py]    player-match stat rows  (one row per player per match)
        |
        v
[src/aggregate.py] player-season per-90 aggregates, position bucket
        |
        v
[src/percentiles.py] percentile per stat within position bucket
        |
        v
[src/report.py]   report text per player-season (templates, numbers inline)
        |
        v
data/out/*.json   players.json, reports.json, index.json, coverage.json
        |
        v
web/              static site (vanilla JS), loads data/out artifacts
                  deploy: Vercel
```

## Data layout
- data/raw/matches/{competition_id}/{season_id}.json   (source of truth, cached)
- data/raw/events/{match_id}.json
- data/raw/lineups/{match_id}.json
- data/work/player_match.parquet-or-jsonl  (intermediate)
- data/out/*.json  (shipped to the web app; the only derived data in the repo)

## Player-match stats (v1)
minutes (from lineup position intervals), goals, assists (key pass to a goal),
xG (sum of shot statsbomb_xg), xA (xG of shots off a player's key passes),
shots, shots on target, key passes, passes (completed/attempted), pass
completion, progressive passes (StatsBomb carry/pass definition documented in
code: pass advancing the ball >= 25% of remaining distance to goal, or into
the box), progressive carries, touches in final third, touches in opp box,
pressures, pressure regains (possession won within 5s of a pressure),
tackles, interceptions, blocks, clearances, aerials won/lost, dribbles
completed/attempted, fouls committed/won, cards. Goalkeeper stats deferred
to phase 2 (separate template).

## Position bucket
From lineup positions: mode of positions played across the season mapped to
GK / DF / MF / FW. Wingback counted as DF. Documented mapping table in code.

## Percentiles
Within position bucket, players with >= 450 minutes (5 full matches).
Percentile = share of peers at or below the value, 0-99, one decimal.
Dataset scope is printed next to every percentile ("within 2015/16-2020/21
top-5 league open data").

## Report generation
Jinja-free, plain Python string templates with slots. Each paragraph:
profile summary, attacking output, passing/progression, defensive work,
style flags (percentile >= 85 or <= 15, phrased carefully), data-quality
line (matches, minutes, coverage). Deterministic: sorted iteration, no RNG.

## Search
- Structured filters: league, season, position, min minutes, per-stat min/max.
- Plain English: synonym table maps phrases to stat weights, e.g.
  "creative" -> key_passes 0.4 + xA 0.4 + progressive_passes 0.2.
  Score = weighted sum of percentiles. The parsed interpretation is shown
  with results ("interpreting as: key passes 40%, xA 40%, ...").
- Index prebuilt into index.json (player id, name, team, season, percentiles).
  Ranking runs client-side; no server.

## Web app
- web/index.html: search box + filters + ranked table.
- web/player.html?id=: profile page, percentile bars, full report text,
  match-level source list.
- Vanilla JS, no build step. artifacts fetched as static JSON.
- Deploy to Vercel as a static project (mirrors setpiece-press-miner).

## Testing
- tests/ run with unittest (stdlib): parser on a fixed 3-match fixture with
  hand-checked numbers; aggregator math; template render snapshot.
- validate.py: coverage report + anchor cross-checks (see research plan).

## What is NOT in v1
- No ages (not in open data for most players).
- No current-season data.
- No LLM calls anywhere in the pipeline.
- Goalkeeper template is basic until phase 2.
