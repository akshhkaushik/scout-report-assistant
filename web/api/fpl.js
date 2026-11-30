// Vercel function: forwards the public FPL feed (it has no CORS headers, so a browser cannot call it directly).
// Nothing is stored here. The CDN may cache the response for 10 minutes.
module.exports = async (req, res) => {
  try {
    const r = await fetch("https://fantasy.premierleague.com/api/bootstrap-static/", { headers: { "User-Agent": "scout-report-assistant (personal research tool)" } });
    if (!r.ok) { res.status(502).json({ error: "FPL feed returned " + r.status }); return; }
    const d = await r.json();
    res.setHeader("Cache-Control", "s-maxage=600, stale-while-revalidate=600");
    res.setHeader("X-Fetched-At", new Date().toISOString());
    res.status(200).json({ fetched_at: new Date().toISOString(), events: d.events.map(e => ({ id: e.id, name: e.name, deadline_time: e.deadline_time, finished: e.finished, is_current: e.is_current })),
      teams: d.teams.map(t => ({ id: t.id, name: t.name })), elements: d.elements });
  } catch (e) { res.status(502).json({ error: String(e) }); }
};
