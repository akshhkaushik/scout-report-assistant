"""Build pipeline: fetch -> parse -> aggregate -> data/out artifacts.
Phase 1 scope: player_match.jsonl + player_season.json + coverage.json."""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb, parse, aggregate

OUT = os.path.join(sb.ROOT, "data", "out")
WORK = os.path.join(sb.ROOT, "data", "work")

def download_all(index, workers=12):
    def job(m):
        mid = m["match_id"]
        sb.events_for(mid)
        sb.lineups_for(mid)
        return mid
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for _ in ex.map(job, index):
            done += 1
            if done % 50 == 0:
                print(f"downloaded {done}/{len(index)}", flush=True)

def parse_all(index):
    rows_out = []
    failures = []
    for i, m in enumerate(index):
        mid = m["match_id"]
        try:
            cp = os.path.join(WORK, "parsed", f"{mid}.json")
            if os.path.exists(cp):
                rows = {int(k): v for k, v in json.load(open(cp)).items()}
            else:
                ev = sb.events_for(mid)
                lu = sb.lineups_for(mid)
                rows = parse.parse_match(ev, lu)
                os.makedirs(os.path.dirname(cp), exist_ok=True)
                json.dump(rows, open(cp, "w"))
            for pid, r in rows.items():
                r.update(player_id=pid, match_id=mid,
                         competition_id=m["competition_id"],
                         competition_name=m["competition_name"],
                         season_id=m["season_id"], season_name=m["season_name"],
                         match_date=m["match_date"])
                rows_out.append(r)
        except Exception as e:
            failures.append({"match_id": mid, "error": str(e)})
        if (i + 1) % 100 == 0:
            print(f"parsed {i+1}/{len(index)}", flush=True)
    return rows_out, failures

def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    index = sb.scoped_match_index()
    print(f"scope: {len(index)} matches", flush=True)

    if "--fetch-only" not in sys.argv:
        download_all(index)

    rows, failures = parse_all(index)
    with open(os.path.join(WORK, "player_match.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    seasons = aggregate.aggregate(rows)
    with open(os.path.join(OUT, "player_season.json"), "w") as f:
        json.dump(seasons, f)

    import collections
    cov = collections.defaultdict(lambda: {"expected": 0, "parsed": 0})
    for m in index:
        cov[(m["competition_name"], m["season_name"])]["expected"] += 1
    for m in index:
        pass
    parsed_ids = {r["match_id"] for r in rows}
    for m in index:
        if m["match_id"] in parsed_ids:
            cov[(m["competition_name"], m["season_name"])]["parsed"] += 1
    coverage = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "matches_expected": len(index),
        "matches_parsed": len(parsed_ids),
        "player_match_rows": len(rows),
        "player_seasons": len(seasons),
        "failures": failures,
        "by_competition_season": {
            f"{k[0]} {k[1]}": v for k, v in sorted(cov.items())
        },
    }
    with open(os.path.join(OUT, "coverage.json"), "w") as f:
        json.dump(coverage, f, indent=1)
    print(json.dumps({k: v for k, v in coverage.items() if k != "failures" and k != "by_competition_season"}, indent=1))
    print("failures:", len(failures))

if __name__ == "__main__":
    main()
