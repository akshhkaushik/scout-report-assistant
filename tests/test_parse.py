import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import parse, aggregate, percentiles

def ev(t, **k):
    base = {"id": k.pop("id", "x"), "type": {"name": t}, "minute": k.pop("minute", 1), "second": 0, "period": 1,
            "player": {"id": k.pop("pid", 1)}, "team": {"id": 1}}
    base.update(k); return base

LU = [{"team_name": "A", "lineup": [{"player_id": 1, "player_name": "P1", "positions": [
    {"position": "Center Forward", "from": "00:00", "to": None, "from_period": 1, "to_period": None}]}]}]

class T(unittest.TestCase):
    def test_goal_xg_assist(self):
        events = [ev("Pass", id="p1", pid=1, location=[60, 40])]
        events[0]["pass"] = {"end_location": [90, 40]}
        events.append(ev("Shot", pid=1, location=[100, 40], shot={"statsbomb_xg": 0.3, "outcome": {"name": "Goal"}, "key_pass_id": "p1"}, minute=2))
        r = parse.parse_match(events, LU)[1]
        self.assertEqual((r["goals"], r["assists"], r["key_passes"], r["shots_on_target"]), (1, 1, 1, 1))
        self.assertAlmostEqual(r["xg"], 0.3); self.assertAlmostEqual(r["xa"], 0.3)
        self.assertEqual((r["passes_attempted"], r["passes_completed"], r["progressive_passes"]), (1, 1, 1))
    def test_minutes(self):
        self.assertAlmostEqual(parse.parse_match([ev("Carry", minute=90, location=[1,1], carry={"end_location":[2,2]})], LU)[1]["minutes"], 90.0)
    def test_per90_and_bucket(self):
        rows = [{"player_id": 1, "competition_id": 1, "season_id": 1, "match_id": m, "player_name": "P", "team": "A",
                 "positions": ["Goalkeeper"], "minutes": 45.0, "xg": 0.1, "xa": 0.0, **{s: 1 for s in aggregate.COUNTING_STATS}} for m in (1, 2)]
        out = aggregate.aggregate(rows)[0]
        self.assertEqual(out["position_bucket"], "GK"); self.assertEqual(out["goals_p90"], 2.0)
    def test_percentile_bounds(self):
        s = [{"minutes": 900, "position_bucket": "FW", **{k: float(i) for k in percentiles.PCT_STATS}} for i in range(1, 11)]
        percentiles.add_percentiles(s)
        self.assertEqual(s[-1]["pct"]["goals_p90"], 100.0); self.assertEqual(s[0]["pct"]["goals_p90"], 10.0)
if __name__ == "__main__": unittest.main()
