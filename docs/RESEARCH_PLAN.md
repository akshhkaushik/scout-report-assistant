# Research plan: AI scout-report assistant

## Problem
Recruitment analysts at clubs read hundreds of scouting reports to shortlist players.
Sevilla FC showed the shape of the solution with Scout Advisor: a search assistant over
~300k internal scouting reports, built on Llama, that answers plain-English questions
like "a winger who beats his man and works back". Their reports are private. The open
equivalent: compute the reports from open event data and search them in plain English.

## What this project is
A public tool that:
1. Builds structured, per-season player profiles from StatsBomb open data
   (every number reproducible from the raw event files).
2. Generates a written scouting report per player-season from those numbers
   (template-based generation, deterministic: same data, same report).
3. Lets a user search players in plain English ("progressive ball-carrying
   midfielder under high press") or by filters (position, league, minutes,
   stat thresholds), and compare players side by side.

## Why it is in demand (grounded Nov 30, 2026)
- AI mentions in soccer/sports analytics job ads went from 8% (Jul-Dec 2025)
  to 30% (Jul-Oct 2026) (SportsJobs Online, 1,870 postings).
- Clubs are shipping LLM/RAG tools in production: Sevilla Scout Advisor
  (Meta Llama case study). A working public clone is direct portfolio evidence
  for the exact thing clubs are paying for.
- Free tracking data exists (SkillCorner open data, Metrica sample data), so a
  later phase can extend reports with tracking-derived metrics.

## Data
- StatsBomb open data (github.com/statsbomb/open-data): 3,961 matches,
  80 competition-seasons. Scope for v1: men's top-5 European leagues +
  Champions League where available (approx 2,200 matches).
- Licence: StatsBomb open-data terms, non-commercial use with attribution.
  Attribution is shown in the app and README. Raw data is NOT redistributed;
  the repo carries only derived aggregates.
- Known gaps, stated honestly in the UI: no ages for most players, mixed
  season coverage per league (La Liga coverage is Messi-era heavy), open data
  is not the current season. Percentiles are within the dataset, not world football.

## Method
1. Parse events + lineups per match into player-match stats
   (minutes from lineup position intervals, not event timestamps).
2. Aggregate to player-season per-90 numbers.
3. Percentiles computed within position buckets (GK/DF/MF/FW) within the dataset.
4. Report generator: deterministic templates. Every sentence carries its numbers.
   No LLM in the core path; an optional LLM "polish" layer is a documented
   plug-in for later (needs a key the project does not ship).
5. Search: two routes into the same index.
   a. Structured: filters on league/position/minutes/stat thresholds.
   b. Plain English: a query parser maps football phrases to stats and weights
      (documented synonym table, e.g. "presses a lot" -> pressures per 90 and
      pressure regains), then ranks by a transparent score. No black box.

## Validation rules (hard requirements, from his standing rule: no fake numbers)
- Every stat in a report links to the match IDs it came from.
- Coverage report per competition-season: matches parsed vs matches expected.
- Cross-checks on known anchors: total goals in dataset vs published season
  totals; a top scorer's xG within a sensible band of public references.
- Missing values render as "n/a", never interpolated silently.

## Phases
- Phase 1: data pipeline (fetch, parse, aggregate, validate). Local, tested.
- Phase 2: percentile engine + player profile JSON.
- Phase 3: report generator (templates) + report JSON.
- Phase 4: search (structured filters + plain-English parser + ranking).
- Phase 5: web app (static frontend, prebuilt JSON; deploy to Vercel; public repo).
- Phase 6 (stretch): tracking-data metrics from SkillCorner open data;
  optional LLM polish layer; player comparison page.

## Deliverable
Public repo + live site. README states data scope, licence, method, and the
honesty rules above.
