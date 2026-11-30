// Builds a scouting index from the live FPL feed. Pure functions, no storage. Works in browser and node.
const LIVE_MIN_MINUTES = 450;
const LIVE_STATS = {
  goals_p90: "goals", xg_p90: "expected goals (xG)", xa_p90: "expected assists (xA)", assists_p90: "assists",
  threat_p90: "FPL threat index", creativity_p90: "FPL creativity index",
  tackles_won_p90: "tackles", recoveries_p90: "ball recoveries", clearances_p90: "clearances + blocks + interceptions",
  defensive_contribution_p90: "FPL defensive contributions",
};
const LIVE_POS = { 1: "GK", 2: "DF", 3: "MF", 4: "FW" };
function seasonLabel(events) {
  const d = new Date(events[0].deadline_time); const y = d.getUTCMonth() >= 5 ? d.getUTCFullYear() : d.getUTCFullYear() - 1;
  return `${y}/${String(y + 1).slice(2)}`;
}
function buildLive(feed) {
  const teams = Object.fromEntries(feed.teams.map(t => [t.id, t.name]));
  const finished = feed.events.filter(e => e.finished).length;
  const rows = feed.elements.filter(e => e.status !== "u").map(e => {
    const m = e.minutes, per = v => (m > 0 ? +(Number(v) * 90 / m).toFixed(3) : null);
    return {
      id: "fpl-" + e.id, name: `${e.first_name} ${e.second_name}`.trim(), web_name: e.web_name, team: teams[e.team], comp: "Premier League",
      season: seasonLabel(feed.events), pos: LIVE_POS[e.element_type], min: m, eligible: m >= LIVE_MIN_MINUTES,
      joined: e.team_join_date, status: e.status, news: e.news || "",
      raw: { minutes: m, starts: e.starts, goals: e.goals_scored, assists: e.assists, xg: +e.expected_goals, xa: +e.expected_assists, tackles: e.tackles, recoveries: e.recoveries, cbi: e.clearances_blocks_interceptions, defcon: e.defensive_contribution, threat: +e.threat, creativity: +e.creativity },
      p90: { goals_p90: per(e.goals_scored), xg_p90: per(e.expected_goals), xa_p90: per(e.expected_assists), assists_p90: per(e.assists),
        threat_p90: per(e.threat), creativity_p90: per(e.creativity), tackles_won_p90: per(e.tackles), recoveries_p90: per(e.recoveries),
        clearances_p90: per(e.clearances_blocks_interceptions), defensive_contribution_p90: per(e.defensive_contribution) },
    };
  });
  const peers = {};
  for (const r of rows) if (r.eligible) for (const s in r.p90) (peers[r.pos + "|" + s] = peers[r.pos + "|" + s] || []).push(r.p90[s]);
  for (const k in peers) peers[k].sort((a, b) => a - b);
  const upper = (arr, v) => { let lo = 0, hi = arr.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid] <= v) lo = mid + 1; else hi = mid; } return lo; };
  for (const r of rows) { r.pct = {}; r.peers = {};
    if (!r.eligible) continue;
    for (const s in r.p90) { const arr = peers[r.pos + "|" + s]; r.peers[s] = arr.length; r.pct[s] = r.p90[s] == null ? null : +(100 * upper(arr, r.p90[s]) / arr.length).toFixed(1); } }
  return { rows, meta: { fetched_at: feed.fetched_at, season: seasonLabel(feed.events), gameweeks_finished: finished, clubs: feed.teams.length, players_in_feed: feed.elements.length, listed: rows.length, left_or_unavailable_excluded: feed.elements.length - rows.length, eligible: rows.filter(r => r.eligible).length } };
}
if (typeof module !== "undefined") module.exports = { buildLive, LIVE_STATS, LIVE_MIN_MINUTES };
