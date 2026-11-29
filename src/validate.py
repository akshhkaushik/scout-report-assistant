"""Coverage + anchor checks. Exit 1 on failure."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
OUT = os.path.join(sb.ROOT, "data", "out")
cov = json.load(open(os.path.join(OUT, "coverage.json")))
ps = json.load(open(os.path.join(OUT, "players.json")))
ok = True
def check(name, cond, detail=""):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name, detail)
check("all scoped matches parsed", cov["matches_parsed"] == cov["matches_expected"], f'{cov["matches_parsed"]}/{cov["matches_expected"]}')
check("no parse failures", not cov["failures"])
idx = {m["match_id"]: m for m in sb.scoped_match_index()}
board = sum((m["home_score"] or 0) + (m["away_score"] or 0) for m in idx.values())
ev = sum(p["goals"] for p in ps)
check("event goals within 5% of scoreboard (own goals are not shots)", 0.95 <= ev / board <= 1.0, f"{ev}/{board}")
top = max(ps, key=lambda p: p["goals"])
check("top scorer plausible (Suarez 40)", top["goals"] == 40 and "Suárez" in top["player_name"], f'{top["player_name"]} {top["goals"]}')
check("minutes per match sane (<=100 per player)", all(p["minutes"] / max(p["matches"], 1) <= 100 for p in ps))
sys.exit(0 if ok else 1)
