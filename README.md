# scout-report-assistant

Plain-English player search with the evidence behind every score, built on public data.

Type "creative midfielder" and get a ranked list. Click any row to see why: each stat, its value, its percentile among peers, its weight, and the points it adds. The points sum to the score.

Inspired by Sevilla FC's Scout Advisor, rebuilt on public data so anyone can inspect the method.

## Two modes
- **Current (live):** Premier League 2026/27, read from the public Fantasy Premier League feed each time the page loads. Only players the feed lists at a current club appear, so squads follow the feed after transfer windows. Nothing from the feed is stored in this repo or on the server. Players need 450+ minutes to be ranked.
- **Historical:** 2015/16 La Liga, Ligue 1, Premier League and Serie A from [StatsBomb open data](https://github.com/statsbomb/open-data), under its open-data terms with attribution. It is labelled as 2015/16 and does not show current squads.

## Read this before trusting a score
- A ranking is a screening aid for where to look, not a verdict on a player.
- Live mode has only the stats the feed carries. It has no progressive passes, carries, pressures or dribbles, and the page says so when a query needs them.
- The season is young, so percentiles move a lot with small samples.
- Percentiles are within the dataset being shown, by position, not across world football.
- Historical goals from shot events run about 3% below scoreboard goals (own goals are not shots).
- Reports in historical mode are templates, not an LLM. A sentence only exists if its numbers exist.

See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for the sources compared and what each can and cannot measure.

## Method
Per-90 stats, percentiles within position groups, weights taken from a documented plain-English parser that shows how it read your query. Score = sum of weight x percentile.

## Built by
Aksh Kaushik, BITS Pilani. Part of a football analytics portfolio alongside setpiece-press-miner and wind-wc26.
