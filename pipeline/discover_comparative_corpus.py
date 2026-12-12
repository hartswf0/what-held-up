#!/usr/bin/env python3
"""
Concurrently queries YouTube via yt-dlp --flat-playlist to build a verified,
multi-angle comparative protest video index anchored on shared physical routes
(Brooklyn Bridge / Foley Square, Atlanta Capitol / Bridges, Minneapolis, and Channel 5 street embeds).
"""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

QUERIES = [
    ("BB_BLM_2020", "Same Route: Brooklyn Bridge (NYC)", "Killing of George Floyd (May 2020)", "ytsearch6:George Floyd protest march across Brooklyn Bridge 2020"),
    ("BB_GARNER_NEELY_NYC", "Same Route: Brooklyn Bridge / NYC Subway", "Killings of Eric Garner (2014) & Jordan Neely (2023)", "ytsearch6:Jordan Neely Eric Garner protest march Brooklyn Bridge NYC subway"),
    ("NYC_ASIAN_HATE_2021_2022", "Same Route: Foley Square / Chinatown / Brooklyn Bridge (NYC)", "Atlanta Spa Shootings & NYC Killings of Yao Pan Ma, Michelle Go, Christina Yuna Lee (2021-2022)", "ytsearch6:Stop Asian Hate rally Foley Square Chinatown Brooklyn Bridge NYC 2021 2022"),
    ("BB_GAZA_ISRAEL_2023_2025", "Same Route: Brooklyn Bridge (NYC)", "Gaza War Civilian Killings & Oct 7 Hostage Vigils (2023-2025)", "ytsearch6:protesters march across Brooklyn Bridge Gaza Israel ceasefire hostages"),
    ("NYC_ICE_FOLEY_BRIDGE_2025_2026", "Same Route: Foley Square / Brooklyn Bridge (NYC)", "ICE Enforcement Shootings & Detention Deaths (2025-2026)", "ytsearch6:ICE protest Foley Square Brooklyn Bridge New York 2025 2026"),
    ("NYC_NO_KINGS_2025_2026", "Same City / Spine: NYC Fifth Ave to Lower Manhattan", "2025-2026 'No Kings' Mass Mobilizations (19-21M cumulative, 8M on Mar 28, 2026)", "ytsearch6:No Kings protest march New York City 2025 2026"),
    ("ATL_SPA_CAPITOL_2021", "Sister Corridor: Liberty Plaza / Georgia State Capitol (Atlanta)", "2021 Atlanta Spa Shootings (8 killed, including 6 Asian women)", "ytsearch5:Stop Asian Hate rally Georgia State Capitol Atlanta March 2021"),
    ("ATL_RAYSHARD_BROOKS_2020", "Sister Corridor: Downtown Atlanta / University Ave / Capitol", "Killing of Rayshard Brooks & Ahmaud Arbery (Georgia, 2020)", "ytsearch5:Rayshard Brooks protest march Atlanta 2020"),
    ("ATL_MINN_RENEE_GOOD_ICE_2026", "Trigger & Sister Corridors: Minneapolis & Atlanta 17th St Bridge / Buford Hwy", "Fatal ICE Shootings of Renee Nicole Good & Alex Pretti (Jan 2026)", "ytsearch6:Renee Good Alex Pretti ICE shooting protest Minneapolis Atlanta 2026"),
    ("CHICAGO_WADEA_NEX_TREE_OF_LIFE", "Identity & Anti-Hate Killings Across Faith, Nationality & Gender", "Killings of Wadea Al-Fayoume (2023), Nex Benedict (2024), & Tree of Life Victims (2018)", "ytsearch6:Wadea Al-Fayoume vigil march OR Nex Benedict vigil protest OR Tree of Life vigil march"),
    ("CHARLIE_KIRK_VIGILS_2025_2026", "Ideological Vigil & Counter-Protest Collision Zones", "Assassination of Charlie Kirk Vigils & Counter-Protests (Sept 2025 - Sept 2026)", "ytsearch6:Charlie Kirk vigil memorial protest counter protest 2025 2026"),
    ("CHANNEL5_CALLAGHAN_BENCHMARK", "Long-Take Street-Embedded Gonzo Cinema Benchmark", "Andrew Callaghan (Channel 5 / All Gas No Brakes) Ground-Level Protest Corpus", "ytsearch8:Channel 5 Andrew Callaghan All Gas No Brakes Minneapolis protest LA ICE Kirkiversary"),
]


def run_query(item):
    tag, corridor, trigger, q = item
    p = subprocess.run(
        ["yt-dlp", "--flat-playlist", "--dump-json", "--no-warnings", q],
        capture_output=True, text=True
    )
    videos = []
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        vid = d.get("id")
        if not vid:
            continue
        videos.append({
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": d.get("title"),
            "channel": d.get("uploader") or d.get("channel"),
            "duration_sec": d.get("duration"),
            "duration_string": d.get("duration_string"),
            "view_count": d.get("view_count"),
            "thumbnail_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        })
    return tag, {
        "cluster_id": tag,
        "corridor": corridor,
        "trigger_event": trigger,
        "query": q,
        "videos": videos,
    }


def main():
    results = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(run_query, it) for it in QUERIES]
        for f in as_completed(futs):
            tag, payload = f.result()
            results[tag] = payload

    ordered = [results[it[0]] for it in QUERIES if it[0] in results]
    out_path = Path("/Users/gaia/what held up/corpus/comparative_protests_index.json")
    out_path.write_text(json.dumps({
        "project": "What Held Up — Comparative Multi-Protest & Shared-Corridor Corpus",
        "design_principle": "Hold civic spatial geometry constant (e.g. Brooklyn Bridge Promenade, Foley Square, Georgia State Capitol / Liberty Plaza) or compare killing-triggered street movements across communities so differences in physical sign substrates, bilingual/vernacular speech, and algorithmic/broadcast erasure (the Farocki Seam) become longitudinally measurable.",
        "total_clusters": len(ordered),
        "total_verified_candidate_videos": sum(len(c["videos"]) for c in ordered),
        "clusters": ordered,
    }, ensure_ascii=False, indent=2))

    for c in ordered:
        print(f"=== {c['cluster_id']} ({len(c['videos'])} videos) — {c['corridor']} ===")
        for v in c["videos"]:
            vc = f"{v['view_count']:,}" if isinstance(v["view_count"], int) else str(v["view_count"])
            ds = str(v["duration_string"] or "")
            ch = str(v["channel"] or "")[:24]
            tt = str(v["title"] or "")[:72]
            print(f"  {v['video_id']} | {ds:>7s} | {vc:>11s} views | {ch:24s} | {tt}")


if __name__ == "__main__":
    main()
