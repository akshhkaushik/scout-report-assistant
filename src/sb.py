"""Shared helpers: StatsBomb open-data fetch with disk cache, competition scope."""
import json, os, time, urllib.request, urllib.error

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

# v1 scope: men's top-5 leagues + Champions League (matched by name).
SCOPE_COMPETITIONS = {
    "La Liga", "Premier League", "Ligue 1", "Serie A",
    "1. Bundesliga", "Champions League",
}
MIN_MATCHES_PER_SEASON = 200  # drop heavily partial seasons (documented in coverage.json)

def cache_path(kind, *parts):
    p = os.path.join(RAW, kind, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p

def fetch_json(url, dest, retries=3):
    """Download JSON to dest (skip if cached). Returns parsed JSON."""
    if os.path.exists(dest) and os.path.getsize(dest) > 2:
        with open(dest) as f:
            return json.load(f)
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "scout-report-assistant"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            obj = json.loads(data)
            tmp = dest + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
            return obj
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"fetch failed {url}: {last}")

def competitions():
    return fetch_json(f"{BASE}/competitions.json", cache_path("competitions.json"))

def matches_for(comp_id, season_id):
    return fetch_json(f"{BASE}/matches/{comp_id}/{season_id}.json",
                      cache_path("matches", str(comp_id), f"{season_id}.json"))

def events_for(match_id):
    return fetch_json(f"{BASE}/events/{match_id}.json", cache_path("events", f"{match_id}.json"))

def lineups_for(match_id):
    return fetch_json(f"{BASE}/lineups/{match_id}.json", cache_path("lineups", f"{match_id}.json"))

def scoped_match_index():
    """List of dicts: match_id, competition_id, competition_name, season_id,
    season_name, match_date, home, away, home_score, away_score.
    Only scoped competitions and seasons with >= MIN_MATCHES_PER_SEASON."""
    out = []
    for c in competitions():
        cname = c["competition_name"]
        if cname not in SCOPE_COMPETITIONS or c["competition_gender"] != "male":
            continue
        ms = matches_for(c["competition_id"], c["season_id"])
        if len(ms) < MIN_MATCHES_PER_SEASON:
            continue
        for m in ms:
            out.append({
                "match_id": m["match_id"],
                "competition_id": c["competition_id"],
                "competition_name": cname,
                "season_id": c["season_id"],
                "season_name": c["season_name"],
                "match_date": m["match_date"],
                "home": m["home_team"]["home_team_name"],
                "away": m["away_team"]["away_team_name"],
                "home_score": m.get("home_score"),
                "away_score": m.get("away_score"),
            })
    return out
