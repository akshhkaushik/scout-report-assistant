"""Deterministic scouting-report text. A sentence exists only if its numbers exist."""
LABELS = {"goals_p90":"goals","xg_p90":"xG","xa_p90":"xA","shots_p90":"shots","key_passes_p90":"key passes",
 "progressive_passes_p90":"progressive passes","progressive_carries_p90":"progressive carries",
 "touches_final_third_p90":"final-third touches","touches_opp_box_p90":"touches in the opposition box",
 "pressures_p90":"pressures","pressure_regains_p90":"pressure regains","tackles_won_p90":"tackles won",
 "interceptions_p90":"interceptions","blocks_p90":"blocks","clearances_p90":"clearances",
 "dribbles_completed_p90":"completed dribbles","fouls_won_p90":"fouls won","assists_p90":"assists"}
POS = {"GK":"goalkeeper","DF":"defender","MF":"midfielder","FW":"forward"}

def _ord(p):
    n = int(round(p)); suf = "th" if 10 <= n % 100 <= 20 else {1:"st",2:"nd",3:"rd"}.get(n % 10, "th")
    return f"{n}{suf}"

def _line(r, stats, scope):
    parts = []
    for s in stats:
        v, p = r.get(s), r["pct"].get(s)
        if v is not None and p is not None and s in LABELS:
            parts.append(f"{v:.2f} {LABELS[s]} per 90 ({_ord(p)} percentile)")
    return ("; ".join(parts) + ".") if parts else None

def make_report(r, comp_label, season_label, scope):
    team = " / ".join(r["teams"])
    head = (f"{r['player_name']} ({team}, {comp_label} {season_label}): {POS[r['position_bucket']]}, "
            f"{r['matches']} matches, {r['minutes']:.0f} minutes. {r['goals']} goals, {r['assists']} assists, "
            f"{r['xg']:.1f} xG, {r['xa']:.1f} xA.")
    secs = [head]
    if not r["eligible"]:
        secs.append("Fewer than 450 minutes, so no percentile ranks are shown.")
        return " ".join(secs)
    for title, stats in [("Attacking", ["goals_p90","xg_p90","shots_p90","touches_opp_box_p90","assists_p90"]),
                         ("Creation and progression", ["xa_p90","key_passes_p90","progressive_passes_p90","progressive_carries_p90","touches_final_third_p90","dribbles_completed_p90"]),
                         ("Defending and pressing", ["pressures_p90","pressure_regains_p90","tackles_won_p90","interceptions_p90","blocks_p90","clearances_p90"])]:
        l = _line(r, stats, scope)
        if l: secs.append(f"{title}: {l}")
    hi = sorted([(p, s) for s, p in r["pct"].items() if p is not None and p >= 85 and s in LABELS], reverse=True)[:3]
    lo = sorted([(p, s) for s, p in r["pct"].items() if p is not None and p <= 15 and s in LABELS])[:2]
    if hi: secs.append("Strengths vs position peers: " + ", ".join(f"{LABELS[s]} ({_ord(p)})" for p, s in hi) + ".")
    if lo: secs.append("Low relative to peers: " + ", ".join(f"{LABELS[s]} ({_ord(p)})" for p, s in lo) + ".")
    secs.append(f"All percentiles are {scope}.")
    if r.get("pass_completion") is not None:
        secs.append(f"Pass completion {100*r['pass_completion']:.1f}% ({r['passes_completed']}/{r['passes_attempted']}).")
    secs.append(f"Source: {len(r['match_ids'])} StatsBomb open-data matches (IDs in the player record).")
    return " ".join(secs)
