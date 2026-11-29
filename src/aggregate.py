"""Aggregate player-match rows into player-season per-90 records."""
import collections

COUNTING_STATS = [
    "goals", "assists", "shots", "shots_on_target", "key_passes",
    "passes_completed", "passes_attempted", "progressive_passes",
    "carries", "progressive_carries", "touches", "touches_final_third",
    "touches_opp_box", "pressures", "pressure_regains", "tackles_won",
    "interceptions", "blocks", "clearances", "aerials_won", "aerials_lost",
    "dribbles_completed", "dribbles_attempted", "fouls_committed", "fouls_won",
    "yellow_cards", "red_cards",
]

POSITION_BUCKET = {}
def _fill(names, bucket):
    for n in names:
        POSITION_BUCKET[n] = bucket
_fill(["Goalkeeper"], "GK")
_fill(["Right Back", "Left Back", "Right Center Back", "Left Center Back",
       "Center Back", "Right Wing Back", "Left Wing Back"], "DF")
_fill(["Right Defensive Midfield", "Left Defensive Midfield", "Center Defensive Midfield",
       "Right Midfield", "Left Midfield", "Right Center Midfield", "Left Center Midfield",
       "Center Midfield", "Right Attacking Midfield", "Left Attacking Midfield",
       "Center Attacking Midfield"], "MF")
_fill(["Right Wing", "Left Wing", "Center Forward", "Right Center Forward",
       "Left Center Forward", "Secondary Striker", "Striker"], "FW")

def bucket_for(positions):
    counts = collections.Counter(POSITION_BUCKET.get(p, "MF") for p in positions)
    return counts.most_common(1)[0][0] if counts else "MF"

def aggregate(player_match_rows):
    """player_match_rows: iterable of dicts from parse.parse_match plus
    match_id/competition_id/season_id. Returns list of player-season records."""
    groups = collections.defaultdict(list)
    for row in player_match_rows:
        key = (row["player_id"], row["competition_id"], row["season_id"])
        groups[key].append(row)

    out = []
    for (pid, cid, sid), rows in groups.items():
        minutes = sum(r["minutes"] for r in rows)
        rec = {
            "player_id": pid, "competition_id": cid, "season_id": sid,
            "player_name": rows[-1]["player_name"],
            "teams": sorted({r["team"] for r in rows}),
            "matches": len(rows), "minutes": round(minutes, 1),
            "position_bucket": bucket_for([p for r in rows for p in r.get("positions", [])]),
            "match_ids": sorted(r["match_id"] for r in rows),
            "xg": round(sum(r["xg"] for r in rows), 3),
            "xa": round(sum(r["xa"] for r in rows), 3),
        }
        for s in COUNTING_STATS:
            rec[s] = sum(r[s] for r in rows)
        if minutes > 0:
            for s in COUNTING_STATS + ["xg", "xa"]:
                rec[f"{s}_p90"] = round(rec[s] * 90.0 / minutes, 3)
            rec["pass_completion"] = round(rec["passes_completed"] / rec["passes_attempted"], 4) if rec["passes_attempted"] else None
            rec["aerial_win_pct"] = round(rec["aerials_won"] / (rec["aerials_won"] + rec["aerials_lost"]), 4) if (rec["aerials_won"] + rec["aerials_lost"]) else None
            rec["dribble_success_pct"] = round(rec["dribbles_completed"] / rec["dribbles_attempted"], 4) if rec["dribbles_attempted"] else None
        out.append(rec)
    return sorted(out, key=lambda r: (r["competition_id"], r["season_id"], -r["minutes"]))
