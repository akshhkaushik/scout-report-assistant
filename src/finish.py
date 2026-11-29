"""Phase 2-3: percentiles + reports + index artifacts from player_season.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb, percentiles, report
OUT = os.path.join(sb.ROOT, "data", "out")
seasons = json.load(open(os.path.join(OUT, "player_season.json")))
names = {}
for c in sb.competitions(): names[(c["competition_id"], c["season_id"])] = (c["competition_name"], c["season_name"])
percentiles.add_percentiles(seasons)
scope = "within position peers (min 450 minutes) in the 2015/16 La Liga, Ligue 1, Premier League and Serie A open data, not world football"
players, reports, index = [], {}, []
for i, r in enumerate(seasons):
    cn, sn = names[(r["competition_id"], r["season_id"])]
    r["id"] = f"{r['player_id']}-{r['competition_id']}-{r['season_id']}"
    r["competition"], r["season"] = cn, sn
    reports[r["id"]] = report.make_report(r, cn, sn, scope)
    players.append(r)
    index.append({"id": r["id"], "name": r["player_name"], "team": " / ".join(r["teams"]), "comp": cn, "season": sn,
                  "pos": r["position_bucket"], "min": r["minutes"], "eligible": r["eligible"], "pct": r["pct"],
                  "p90": {s: r.get(s) for s in percentiles.PCT_STATS}})
json.dump(players, open(os.path.join(OUT, "players.json"), "w"))
json.dump(reports, open(os.path.join(OUT, "reports.json"), "w"))
json.dump(index, open(os.path.join(OUT, "index.json"), "w"))
print(len(players), "players;", sum(1 for p in players if p["eligible"]), "eligible")
