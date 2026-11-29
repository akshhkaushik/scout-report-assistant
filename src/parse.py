"""Parse one StatsBomb match into player-match stat rows.

Definitions (kept here so a reader can audit them):
- minutes: sum over lineup position intervals; interval end falls back to the
  last event timestamp of that period. StatsBomb clock is absolute per period
  (period 2 starts at 45:00), so end - start within a period is elapsed minutes.
- progressive pass: completed open-play pass (not throw-in, corner, goal kick,
  kick-off, free kick) reducing distance-to-goal by >= 10 metres.
- progressive carry: carry reducing distance-to-goal by >= 10 metres or ending
  in the attacking third (x >= 80) having started outside it.
- pressure regain: a Ball Recovery, Interception or won Duel by the pressing
  player's team within 5 seconds of that player's Pressure event, while the
  pressure is the most recent one by that player.
- xA: statsbomb_xg of a shot credited (via key_pass_id) to the passer's pass.
- assist: the shot's outcome is Goal and the pass is the shot's key pass.
- tackle won: Duel of type Tackle with outcome Won or Success In Play.
- aerial: Duel of type Aerial; won/lost from outcome.
- touches: any on-ball event with a location (pass, carry, shot, receipt, etc.).
Pitch is 120 x 80; goal at x=120, y=40. Attacking third: x >= 80.
Opposition box: x >= 102 and 18 <= y <= 62.
"""
import math

GOAL = (120.0, 40.0)

def _dist_to_goal(loc):
    return math.hypot(GOAL[0] - loc[0], GOAL[1] - loc[1])

def _clock(ev):
    return ev["minute"] * 60 + ev["second"]

def _parse_clock(s):
    mm, ss = s.split(":")[:2]
    return int(mm) * 60 + int(ss)

def new_row():
    return {
        "minutes": 0.0, "goals": 0, "assists": 0, "xg": 0.0, "xa": 0.0,
        "shots": 0, "shots_on_target": 0, "key_passes": 0,
        "passes_completed": 0, "passes_attempted": 0,
        "progressive_passes": 0, "carries": 0, "progressive_carries": 0,
        "touches": 0, "touches_final_third": 0, "touches_opp_box": 0,
        "pressures": 0, "pressure_regains": 0,
        "tackles_won": 0, "interceptions": 0, "blocks": 0, "clearances": 0,
        "aerials_won": 0, "aerials_lost": 0,
        "dribbles_completed": 0, "dribbles_attempted": 0,
        "fouls_committed": 0, "fouls_won": 0,
        "yellow_cards": 0, "red_cards": 0,
    }

ON_BALL = {"Pass", "Carry", "Shot", "Ball Receipt*", "Dribble", "Miscontrol",
           "Dispossessed", "Clearance", "Block", "Goal Keeper", "Shield"}
PASS_LIKE_EXCLUDE = {"Throw-in", "Corner", "Goal Kick", "Kick Off", "Free Kick"}

def minutes_from_lineups(lineups, period_end):
    """period_end: {period: last event clock seconds}. Returns {player_id: minutes}."""
    out = {}
    for team in lineups:
        for p in team["lineup"]:
            secs = 0.0
            for pos in p.get("positions", []):
                start = _parse_clock(pos["from"])
                if pos.get("to"):
                    end = _parse_clock(pos["to"])
                else:
                    end = period_end.get(pos.get("to_period") or pos["from_period"], start)
                if end > start:
                    secs += end - start
            out[p["player_id"]] = secs / 60.0
    return out

def parse_match(events, lineups):
    """Returns {player_id: row} where row = new_row() + name/team/positions."""
    period_end = {}
    for ev in events:
        period_end[ev["period"]] = max(period_end.get(ev["period"], 0), _clock(ev))
    mins = minutes_from_lineups(lineups, period_end)

    meta = {}
    for team in lineups:
        for p in team["lineup"]:
            meta[p["player_id"]] = {
                "player_name": p["player_name"],
                "team": team["team_name"],
                "positions": sorted({q["position"] for q in p.get("positions", [])}),
            }

    rows = {pid: new_row() for pid in meta}
    for pid, m in mins.items():
        rows[pid]["minutes"] = round(m, 2)

    shots_by_keypass = {}  # key_pass_id -> shot event
    for ev in events:
        if ev["type"]["name"] == "Shot" and ev.get("shot", {}).get("key_pass_id"):
            shots_by_keypass[ev["shot"]["key_pass_id"]] = ev

    last_pressure = {}  # player_id -> (clock, team_id)
    for ev in events:
        t = ev["type"]["name"]
        p = ev.get("player")
        loc = ev.get("location")
        if not p:
            continue
        pid = p["id"]
        if pid not in rows:
            continue
        r = rows[pid]
        team_id = ev.get("team", {}).get("id")

        if loc and t in ON_BALL:
            r["touches"] += 1
            if loc[0] >= 80:
                r["touches_final_third"] += 1
            if loc[0] >= 102 and 18 <= loc[1] <= 62:
                r["touches_opp_box"] += 1

        if t == "Shot":
            s = ev["shot"]
            r["shots"] += 1
            r["xg"] += s.get("statsbomb_xg") or 0.0
            oc = s.get("outcome", {}).get("name", "")
            if oc == "Goal":
                r["goals"] += 1
                r["shots_on_target"] += 1
            elif oc in ("Saved", "Saved To Post"):
                r["shots_on_target"] += 1
        elif t == "Pass":
            ps = ev["pass"]
            r["passes_attempted"] += 1
            completed = "outcome" not in ps  # StatsBomb: no outcome = complete
            if completed:
                r["passes_completed"] += 1
            end = ps.get("end_location")
            ptype = ps.get("type", {}).get("name", "")
            if completed and loc and end and ptype not in PASS_LIKE_EXCLUDE:
                if _dist_to_goal(loc) - _dist_to_goal(end) >= 10:
                    r["progressive_passes"] += 1
            if ev["id"] in shots_by_keypass:
                shot = shots_by_keypass[ev["id"]]
                r["key_passes"] += 1
                r["xa"] += shot["shot"].get("statsbomb_xg") or 0.0
                if shot["shot"].get("outcome", {}).get("name") == "Goal":
                    r["assists"] += 1
        elif t == "Carry":
            r["carries"] += 1
            end = ev.get("carry", {}).get("end_location")
            if loc and end:
                if _dist_to_goal(loc) - _dist_to_goal(end) >= 10 or (loc[0] < 80 <= end[0]):
                    r["progressive_carries"] += 1
        elif t == "Pressure":
            r["pressures"] += 1
            last_pressure[pid] = (_clock(ev), team_id)
        elif t in ("Ball Recovery", "Interception"):
            if t == "Interception":
                r["interceptions"] += 1
            for ppid, (pc, pteam) in last_pressure.items():
                if pteam == team_id and 0 <= _clock(ev) - pc <= 5:
                    rows[ppid]["pressure_regains"] += 1
                    del last_pressure[ppid]
                    break
        elif t == "Duel":
            d = ev["duel"]
            dtype = d.get("type", {}).get("name", "")
            oc = d.get("outcome", {}).get("name", "")
            won = oc in ("Won", "Success In Play")
            if dtype == "Tackle" and won:
                r["tackles_won"] += 1
            elif dtype == "Aerial":
                r["aerials_won" if won else "aerials_lost"] += 1
            if won:
                for ppid, (pc, pteam) in last_pressure.items():
                    if pteam == team_id and 0 <= _clock(ev) - pc <= 5:
                        rows[ppid]["pressure_regains"] += 1
                        del last_pressure[ppid]
                        break
        elif t == "Block":
            r["blocks"] += 1
        elif t == "Clearance":
            r["clearances"] += 1
        elif t == "Dribble":
            r["dribbles_attempted"] += 1
            if ev["dribble"].get("outcome", {}).get("name") == "Complete":
                r["dribbles_completed"] += 1
        elif t == "Foul Committed":
            r["fouls_committed"] += 1
            card = ev.get("foul_committed", {}).get("card", {}).get("name", "")
            if "Yellow" in card:
                r["yellow_cards"] += 1
            elif "Red" in card:
                r["red_cards"] += 1
        elif t == "Foul Won":
            r["fouls_won"] += 1

    for pid, r in rows.items():
        r.update(meta[pid])
        r["xg"] = round(r["xg"], 4)
        r["xa"] = round(r["xa"], 4)
    return rows
