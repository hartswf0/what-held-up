#!/usr/bin/env python3
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

CANDIDATES = [
    # 1. Brooklyn Bridge George Floyd (2020)
    "8y9osVz-_QI", "4414k6Krd8w", "cksoCaodVOE", "QOF5hCV7lvE", "nIUfWSxJSuU", "WvgeFsKo6Ys",
    # 2. Foley Square Stop Asian Hate (2021-2022)
    "9PX_k_lt-Os", "3lmBk98MVvE", "eOA0zHwFyhg", "UbFfFV4Fbh0", "dBAcvHvShP0",
    # 3. Foley Square / NYC Anti-ICE after Minneapolis killings (Jan 2026)
    "LHc-RmcH8DQ", "oxfXy9kJxfs", "MTJfUQ3z-Wk", "KgikM8IhaZk", "jsqgg0PGQqY",
    # 4. Brooklyn Bridge Gaza & Hostage marches
    "qC8WDjOnIfo", "8EzEaG0uJjA", "RMBsUb5eh4U", "FbATMxTcz0Q", "Pzu6E1ju4FE",
    # 5. Atlanta Spa Shootings Capitol Rally (March 2021)
    "0DQg6ojHHTE", "DurYeeS6tWI", "zhRiy2Qla5o",
    # 6. Channel 5 / AGNB street embeds
    "kZPeD2miyF8", "hO0XM3c1Uf0", "6kqOnZaL3Tg", "TqAg6DXdQIk",
]

def probe(vid):
    p = subprocess.run(
        ["yt-dlp", "--skip-download", "--dump-json", "--no-warnings", f"https://www.youtube.com/watch?v={vid}"],
        capture_output=True, text=True
    )
    if p.returncode != 0 or not p.stdout.strip():
        return {"id": vid, "err": p.stderr.strip()[:120]}
    d = json.loads(p.stdout.splitlines()[0])
    return {
        "id": vid,
        "date": d.get("upload_date"),
        "dur": d.get("duration"),
        "views": int(d.get("view_count") or 0),
        "res": f"{d.get('width')}x{d.get('height')}",
        "ch": d.get("uploader") or d.get("channel") or "",
        "title": d.get("title") or "",
        "desc": (d.get("description") or "").replace("\n", " ")[:220],
    }

with ThreadPoolExecutor(max_workers=8) as ex:
    rows = list(ex.map(probe, CANDIDATES))

with open("/Users/gaia/what held up/scratch/audited_candidates.json", "w") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

for r in rows:
    if "err" in r:
        print(f"ERR {r['id']}: {r['err']}")
    else:
        print(f"{r['id']} | {r['date']} | {str(r['dur']):>5s}s | {r['res']:>9s} | {r['views']:>9,d}v | {r['ch'][:20]:20s} | {r['title'][:58]}")
        print(f"    DESC: {r['desc']}")
