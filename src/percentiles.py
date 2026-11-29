"""Percentiles within position bucket (min 450 minutes), per competition-season."""
import bisect, collections

MIN_MINUTES = 450
PCT_STATS = ["goals_p90","xg_p90","xa_p90","shots_p90","key_passes_p90","assists_p90",
    "progressive_passes_p90","progressive_carries_p90","touches_final_third_p90","touches_opp_box_p90",
    "pressures_p90","pressure_regains_p90","tackles_won_p90","interceptions_p90","blocks_p90",
    "clearances_p90","dribbles_completed_p90","fouls_won_p90","pass_completion","aerial_win_pct","dribble_success_pct"]

def add_percentiles(seasons):
    peers = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in seasons:
        if r["minutes"] >= MIN_MINUTES:
            for s in PCT_STATS:
                if r.get(s) is not None:
                    peers[r["position_bucket"]][s].append(r[s])
    for b in peers:
        for s in peers[b]:
            peers[b][s].sort()
    for r in seasons:
        r["pct"] = {}
        r["eligible"] = r["minutes"] >= MIN_MINUTES
        if not r["eligible"]:
            continue
        for s in PCT_STATS:
            v = r.get(s)
            arr = peers[r["position_bucket"]][s]
            if v is None or not arr:
                r["pct"][s] = None
            else:
                r["pct"][s] = round(100.0 * bisect.bisect_right(arr, v) / len(arr), 1)
    return seasons
