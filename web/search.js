// Plain-English query parser + transparent ranking. Works in browser and node.
const SYNONYMS = [
  [/\b(goal ?scorer|scores? (a lot|goals)|clinical|finisher|prolific)\b/, {goals_p90:.5, xg_p90:.5}, "finishing"],
  [/\b(creative|playmaker|chance creat\w*|assist\w*|key pass\w*)\b/, {xa_p90:.4, key_passes_p90:.4, assists_p90:.2}, "chance creation"],
  [/\b(progressive|line[- ]breaking|forward pass\w*)\b/, {progressive_passes_p90:.6, touches_final_third_p90:.4}, "progressive passing"],
  [/\b(ball[- ]carr\w*|carries|carrier|driv\w+ with the ball)\b/, {progressive_carries_p90:.7, touches_final_third_p90:.3}, "ball carrying"],
  [/\b(dribbl\w*|beats? (his|a) man|take[- ]on\w*|winger)\b/, {dribbles_completed_p90:.7, fouls_won_p90:.3}, "dribbling"],
  [/\b(press\w*|high press|work rate|harry|harries)\b/, {pressures_p90:.5, pressure_regains_p90:.5}, "pressing"],
  [/\b(tackl\w*|ball[- ]winn\w*|destroyer|combative)\b/, {tackles_won_p90:.5, interceptions_p90:.3, pressure_regains_p90:.2}, "ball winning"],
  [/\b(intercept\w*|read(s|ing)? the game|sweeper)\b/, {interceptions_p90:.7, blocks_p90:.3}, "reading the game"],
  [/\b(clearances?|commanding|solid|no[- ]nonsense)\b/, {clearances_p90:.5, blocks_p90:.5}, "clearing and blocking"],
  [/\b(shooter|shoots? a lot|shot[- ]happy|volume shooter)\b/, {shots_p90:.7, xg_p90:.3}, "shooting volume"],
  [/\b(box presence|poacher|in the box)\b/, {touches_opp_box_p90:.6, xg_p90:.4}, "box presence"],
  [/\b(retains?|secure passer|safe passer|accurate pass\w*|passer)\b/, {pass_completion:1}, "pass accuracy"],
  [/\b(aerial|header|tall|physical)\b/, {aerial_win_pct:1}, "aerial ability"],
];
const POS = [[/\b(goalkeeper|keeper|gk)\b/, "GK"], [/\b(defender|centre[- ]back|center[- ]back|full[- ]?back|wing[- ]?back|cb)\b/, "DF"],
  [/\b(midfielder|midfield|playmaker|holding|number 10)\b/, "MF"], [/\b(forward|striker|winger|attacker|centre[- ]forward)\b/, "FW"]];
const COMPS = [[/premier league|epl|england/, "Premier League"], [/la ?liga|spain|spanish/, "La Liga"], [/serie a|italy|italian/, "Serie A"], [/ligue 1|france|french/, "Ligue 1"]];

// Which stat keys a data source can actually measure. Weights on missing stats are dropped and reported, never guessed.
const LIVE_ALIAS = { tackles_won_p90: "tackles_won_p90", clearances_p90: "clearances_p90", pressure_regains_p90: "recoveries_p90", interceptions_p90: "clearances_p90", blocks_p90: "clearances_p90", key_passes_p90: "creativity_p90", progressive_passes_p90: null, progressive_carries_p90: null, touches_final_third_p90: "threat_p90", touches_opp_box_p90: "threat_p90", dribbles_completed_p90: null, fouls_won_p90: null, shots_p90: null, pressures_p90: null, pass_completion: null, aerial_win_pct: null };
function adaptWeights(parsed, available) {
  const w = {}, dropped = [];
  for (const [k, v] of Object.entries(parsed.weights)) {
    const t = available.has(k) ? k : (LIVE_ALIAS[k] && available.has(LIVE_ALIAS[k]) ? LIVE_ALIAS[k] : null);
    if (t) w[t] = (w[t] || 0) + v; else dropped.push(k);
  }
  const tot = Object.values(w).reduce((a, b) => a + b, 0);
  for (const k in w) w[k] /= tot;
  return { ...parsed, weights: w, dropped };
}
function breakdown(row, weights, labels) {
  return Object.entries(weights).sort((a, b) => b[1] - a[1]).map(([k, w]) => ({ stat: k, label: (labels && labels[k]) || k, value: row.p90[k], pct: row.pct[k], peers: row.peers ? row.peers[k] : null, weight: w, points: w * row.pct[k] }));
}
function parseQuery(q) {
  q = (q || "").toLowerCase();
  const weights = {}, notes = [];
  for (const [re, w, label] of SYNONYMS) if (re.test(q)) { for (const k in w) weights[k] = (weights[k] || 0) + w[k]; notes.push(label); }
  let pos = null, comp = null;
  for (const [re, p] of POS) if (re.test(q)) { pos = p; break; }
  for (const [re, c] of COMPS) if (re.test(q)) { comp = c; break; }
  const tot = Object.values(weights).reduce((a, b) => a + b, 0);
  for (const k in weights) weights[k] = weights[k] / tot;
  return { weights, pos, comp, notes };
}
function rank(index, parsed, opts = {}) {
  const minMin = opts.minMinutes || 450;
  let rows = index.filter(r => r.eligible && r.min >= minMin);
  if (parsed.pos || opts.pos) rows = rows.filter(r => r.pos === (opts.pos || parsed.pos));
  if (parsed.comp || opts.comp) rows = rows.filter(r => r.comp === (opts.comp || parsed.comp));
  const ks = Object.keys(parsed.weights);
  if (!ks.length) return [];
  return rows.map(r => {
    let score = 0, ok = true;
    for (const k of ks) { const p = r.pct[k]; if (p == null) { ok = false; break; } score += parsed.weights[k] * p; }
    return ok ? { r, score } : null;
  }).filter(Boolean).sort((a, b) => b.score - a.score || a.r.name.localeCompare(b.r.name)).slice(0, opts.limit || 25);
}
function explain(parsed) {
  const ks = Object.entries(parsed.weights).sort((a, b) => b[1] - a[1]);
  if (!ks.length) return "No football phrase recognised. Try: creative, progressive, ball-carrying, pressing, tackling, finisher, dribbler, aerial.";
  return "Interpreting as: " + ks.map(([k, w]) => `${k.replace(/_p90$/, "").replace(/_/g, " ")} ${Math.round(w * 100)}%`).join(", ") +
    (parsed.pos ? `; position ${parsed.pos}` : "") + (parsed.comp ? `; league ${parsed.comp}` : "") + ". Score = weighted mean of percentiles.";
}
if (typeof module !== "undefined") module.exports = { parseQuery, rank, explain, adaptWeights, breakdown };
