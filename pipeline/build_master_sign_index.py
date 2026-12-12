#!/usr/bin/env python3
"""
SCION Master Sign Index Compiler (All 6 Protest Corridors)
==========================================================
Reproducibly ingests all 6 canonical SCION v2 datasets from disk, enforces 100%
corpus conservation (458 surviving verified signs + 448 explicit Tombstone Lacunae
== 906 total canonical slots), verifies every surviving SignCard, rubbing, and
locator WebP exists on disk (0 broken links), and emits:

  1. MASTER_SIGN_INDEX_ALL_RUNS.md
  2. corpus/master_sign_index_all_runs.csv
  3. corpus/master_sign_index_all_runs.json

Usage:
  python3 pipeline/build_master_sign_index.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path("/Users/gaia/what held up").resolve()

TOMBSTONE_CLASSES = [
    "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN",
    "PURE_FLAG_WITHOUT_TEXT",
    "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
]

TOMBSTONE_SHORT = {
    "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE": "Biometric Quarantine",
    "BROADCAST_CHYRON_FRAMING_OVERLAY": "Broadcast Chyron",
    "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN": "Civic Infrastructure",
    "PURE_FLAG_WITHOUT_TEXT": "Pure Flag (No Text)",
    "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE": "Occluded / Blur",
}

CSV_COLUMNS = [
    "global_idx",
    "run_id",
    "event_date",
    "corridor",
    "record_id",
    "status",
    "tombstone_class",
    "feed_id",
    "timestamp_sec",
    "s_route_0_1",
    "transcription",
    "script",
    "substrate",
    "is_handmade",
    "ghost_erased_in_feed",
    "cie_l_star",
    "zone_0_10",
    "hexagram_bits",
    "sift_pair_id",
    "card_rel_path",
    "rubbing_rel_path",
    "locator_rel_path",
]

# Chronological ordering of all 6 canonical protest experiments
RUN_SPECS = [
    {
        "order": 1,
        "run_id": "2020_01_brooklyn_bridge_antihate",
        "json_rel": "runs/2023_brooklyn_bridge_antihate/scion_v2.json",
        "base_dir": "runs/2023_brooklyn_bridge_antihate",
        "event_date": "2020-01-05",
        "date_display": "Jan 5, 2020",
        "title": 'Brooklyn Bridge "No Hate, No Fear" Anti-Hate & Jewish Solidarity March',
        "corridor": "Foley Square → Brooklyn Bridge → Cadman Plaza",
        "anchor_video_id": "Pzu6E1ju4FE",
        "scion_suite_rel": "runs/2023_brooklyn_bridge_antihate/scions/index.html",
        "essay_cut_rel": "runs/2023_brooklyn_bridge_antihate/essay_cut.mp4",
        "run_index_rel": "runs/2023_brooklyn_bridge_antihate/SIGN_INDEX.md",
        "expected_surviving": 44,
        "expected_tombstones": 80,
    },
    {
        "order": 2,
        "run_id": "2020_06_brooklyn_bridge_floyd",
        "json_rel": "runs/2020_06_brooklyn_bridge_floyd/scion_v2.json",
        "base_dir": "runs/2020_06_brooklyn_bridge_floyd",
        "event_date": "2020-06-01..2020-06-21",
        "date_display": "June 2020",
        "title": "June 2020 George Floyd Brooklyn Bridge Crossings",
        "corridor": "Cadman Plaza → Brooklyn Bridge → City Hall / Foley Square",
        "anchor_video_id": "8y9osVz-_QI",
        "scion_suite_rel": "runs/2020_06_brooklyn_bridge_floyd/scions/index.html",
        "essay_cut_rel": "runs/2020_06_brooklyn_bridge_floyd/essay_cut_floyd_2020.mp4",
        "run_index_rel": "runs/2020_06_brooklyn_bridge_floyd/SIGN_INDEX_2020_06_FLOYD.md",
        "expected_surviving": 56,
        "expected_tombstones": 118,
    },
    {
        "order": 3,
        "run_id": "2021_0404_brooklyn_bridge",
        "json_rel": "runs/2021_0404_brooklyn_bridge/scion_v2.json",
        "base_dir": "runs/2021_0404_brooklyn_bridge",
        "event_date": "2021-04-04",
        "date_display": "Apr 4, 2021",
        "title": "April 4, 2021 Reverse Brooklyn Bridge #StopAsianHate March",
        "corridor": "Foley Square → Brooklyn Bridge → Cadman Plaza (Reverse)",
        "anchor_video_id": "Jlr18H-ktR8",
        "scion_suite_rel": "runs/2021_0404_brooklyn_bridge/scions/index.html",
        "essay_cut_rel": "runs/2021_0404_brooklyn_bridge/essay_cut_2021.mp4",
        "run_index_rel": "runs/2021_0404_brooklyn_bridge/SIGN_INDEX_2021_0404.md",
        "expected_surviving": 101,
        "expected_tombstones": 45,
    },
    {
        "order": 4,
        "run_id": "2023_brooklyn_bridge_gaza",
        "json_rel": "runs/2023_brooklyn_bridge_gaza/scion_v2.json",
        "base_dir": "runs/2023_brooklyn_bridge_gaza",
        "event_date": "2023-10-28..2023-12",
        "date_display": "Oct–Dec 2023",
        "title": "Oct–Dec 2023 Brooklyn Bridge Gaza Ceasefire March",
        "corridor": "Barclays / Brooklyn → Brooklyn Bridge → Foley Square",
        "anchor_video_id": "qC8WDjOnIfo",
        "scion_suite_rel": "runs/2023_brooklyn_bridge_gaza/scions/index.html",
        "essay_cut_rel": "runs/2023_brooklyn_bridge_gaza/essay_cut.mp4",
        "run_index_rel": "runs/2023_brooklyn_bridge_gaza/SIGN_INDEX.md",
        "expected_surviving": 31,
        "expected_tombstones": 89,
    },
    {
        "order": 5,
        "run_id": "2026_01_foley_square_ice",
        "json_rel": "runs/2026_01_foley_square_ice/scion_v2.json",
        "base_dir": "runs/2026_01_foley_square_ice",
        "event_date": "2026-01-08..2026-01-30",
        "date_display": "Jan 2026",
        "title": "Jan 2026 Foley Square Anti-ICE Rallies (Renee Nicole Good & Alex Pretti)",
        "corridor": "Foley Square / Federal Plaza → Lower Manhattan",
        "anchor_video_id": "LHc-RmcH8DQ",
        "scion_suite_rel": "runs/2026_01_foley_square_ice/scions/index.html",
        "essay_cut_rel": "runs/2026_01_foley_square_ice/essay_cut_ice_2026.mp4",
        "run_index_rel": "runs/2026_01_foley_square_ice/SIGN_INDEX_2026_01_ICE.md",
        "expected_surviving": 126,
        "expected_tombstones": 42,
    },
    {
        "order": 6,
        "run_id": "2026_12_mountains_and_sea",
        "json_rel": "mountains_and_sea_build/data/scion_mountains_sea_v2.json",
        "base_dir": "mountains_and_sea_build",
        "event_date": "2026-12-05",
        "date_display": "Dec 5, 2026",
        "title": "Dec 5, 2026 Brooklyn Bridge March for Jacky Liang (梁杰财) [Chapter 01]",
        "corridor": "Cadman Plaza → Brooklyn Bridge → City Hall Park",
        "anchor_video_id": "6a6u6p6IvEo",
        "scion_suite_rel": "mountains_and_sea_build/index.html",
        "essay_cut_rel": "archive/cuts/what_held_up_essay_film.mp4",
        "run_index_rel": "SIGN_INDEX_6a6u6p6IvEo.md",
        "expected_surviving": 100,
        "expected_tombstones": 74,
    },
]


def file_uri(rel_path: str) -> str:
    abs_path = ROOT / rel_path
    return "file://" + quote(str(abs_path), safe="/:")


def resolve_asset_rel(base_dir: str, raw_path: str | None) -> str:
    if not raw_path:
        return ""
    p1 = ROOT / raw_path
    if p1.exists():
        return raw_path
    p2 = ROOT / base_dir / raw_path
    if p2.exists():
        return f"{base_dir}/{raw_path}"
    raise FileNotFoundError(
        f"Missing required asset on disk: raw={raw_path!r}, tried {p1} and {p2}"
    )


def clean_md(text: str | None) -> str:
    if not text:
        return ""
    s = str(text).replace("\r\n", " / ").replace("\n", " / ").replace("\r", " / ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("|", "\\|")
    return s


def clean_plain(text: str | None) -> str:
    if not text:
        return ""
    s = str(text).replace("\r\n", " / ").replace("\n", " / ").replace("\r", " / ")
    return re.sub(r"\s+", " ", s).strip()


def fmt_timestamp(sec: float | int | None, is_thumb: bool) -> str:
    if is_thumb:
        return "thumb"
    if sec is None:
        return "00:00"
    total = int(round(float(sec)))
    mins, secs = divmod(max(total, 0), 60)
    return f"{mins:02d}:{secs:02d}"


def build() -> dict[str, Any]:
    all_records: list[dict[str, Any]] = []
    surviving_by_run: dict[str, list[dict[str, Any]]] = {}
    tombstones_by_run: dict[str, list[dict[str, Any]]] = {}
    pairs_by_run: dict[str, list[dict[str, Any]]] = {}
    run_summaries: list[dict[str, Any]] = []

    global_idx = 0
    global_surv_idx = 0

    substrate_counts: Counter[str] = Counter()
    language_counts: Counter[str] = Counter()
    citation_counts: Counter[tuple[int | str, str, str]] = Counter()
    citation_runs: defaultdict[tuple[int | str, str, str], set[str]] = defaultdict(set)
    tombstone_totals: Counter[str] = Counter()

    all_pairs_flat: list[dict[str, Any]] = []

    for spec in RUN_SPECS:
        run_id = spec["run_id"]
        json_path = ROOT / spec["json_rel"]
        assert json_path.exists(), f"Missing canonical JSON: {json_path}"
        data = json.loads(json_path.read_text(encoding="utf-8"))

        surv_list = data["surviving_signs"]
        cm_list = data.get("conservation_matrix") or data.get("conservation_matrix_174")
        assert cm_list is not None, f"Missing conservation_matrix in {spec['json_rel']}"

        pairs = data.get("mnemosyne_homography_pairs", [])
        pairs_by_run[run_id] = pairs

        # Map card_id -> list of pair_ids
        card_to_pairs: defaultdict[str, list[str]] = defaultdict(list)
        for pr in pairs:
            pid = pr.get("pair_id", "")
            ca = pr.get("card_a", "")
            cb = pr.get("card_b", "")
            if ca:
                card_to_pairs[ca].append(pid)
            if cb:
                card_to_pairs[cb].append(pid)

        # Index surviving signs by card_id for O(1) join with conservation_matrix
        surv_by_id = {s["card_id"]: s for s in surv_list}
        assert len(surv_by_id) == len(surv_list), f"Duplicate card_id in {run_id}"

        # Assert per-run conservation against expected counts
        surv_count = len(surv_list)
        tomb_rows = [
            r for r in cm_list
            if r.get("status") not in ("SURVIVING", "SURVIVING_VERIFIED_SIGN")
        ]
        tomb_count = len(tomb_rows)
        assert surv_count == spec["expected_surviving"], (
            f"{run_id}: expected {spec['expected_surviving']} surviving, got {surv_count}"
        )
        assert tomb_count == spec["expected_tombstones"], (
            f"{run_id}: expected {spec['expected_tombstones']} tombstones, got {tomb_count}"
        )
        assert surv_count + tomb_count == len(cm_list), (
            f"{run_id}: conservation mismatch {surv_count}+{tomb_count} != {len(cm_list)}"
        )

        # Sort conservation_matrix by slot_index to preserve canonical slot order
        cm_sorted = sorted(cm_list, key=lambda r: (r.get("slot_index", 0), r.get("card_id", "")))

        run_surv_records: list[dict[str, Any]] = []
        run_tomb_records: list[dict[str, Any]] = []
        run_tomb_classes: Counter[str] = Counter()

        for slot in cm_sorted:
            global_idx += 1
            cid = slot["card_id"]
            is_surviving = slot.get("status") in ("SURVIVING", "SURVIVING_VERIFIED_SIGN")

            if is_surviving:
                assert cid in surv_by_id, f"{run_id}: surviving slot {cid} missing from surviving_signs"
                s = surv_by_id[cid]
                global_surv_idx += 1

                card_rel = resolve_asset_rel(spec["base_dir"], s.get("card_path"))
                rubbing_rel = resolve_asset_rel(spec["base_dir"], s.get("rubbing_path"))
                locator_rel = resolve_asset_rel(spec["base_dir"], s.get("locator_path"))

                # Strict assertion: every surviving sign must have real WebP card, rubbing, locator
                assert card_rel and (ROOT / card_rel).is_file(), f"Broken card: {run_id}/{cid}"
                assert rubbing_rel and (ROOT / rubbing_rel).is_file(), f"Broken rubbing: {run_id}/{cid}"
                assert locator_rel and (ROOT / locator_rel).is_file(), f"Broken locator: {run_id}/{cid}"

                pal = s.get("paleography") or {}
                sens = s.get("sensitometry") or {}
                hx = s.get("luopan_hexagram") or {}
                sp = s.get("spatial_manifold") or {}

                verbatim = clean_plain(pal.get("verbatim_text"))
                en_trans = clean_plain(pal.get("english_translation"))
                lang = str(pal.get("language_mode") or "en").strip()
                substrate = str(pal.get("substrate_material") or "unknown").strip()
                is_handmade = bool(pal.get("is_handmade", False))
                is_ghost = bool(s.get("is_ghost_sign", False))
                survived_bcast = bool(s.get("survived_to_broadcast_or_thumbnail", not is_ghost))
                is_thumb = bool(s.get("is_thumbnail", False))
                peak_sec = round(float(s.get("peak_sec", 0.0) or 0.0), 2)
                s_route = sp.get("s_route_0_1")
                s_route_val = round(float(s_route), 4) if s_route is not None else ""
                l_star = sens.get("l_star_median")
                l_star_val = round(float(l_star), 2) if l_star is not None else ""
                zone = sens.get("zone_0_10")
                zone_val = int(zone) if zone is not None else ""
                hex_bits = str(hx.get("binary_str") or "")
                hex_idx = hx.get("hex_index_0_63")
                pair_ids = ";".join(card_to_pairs.get(cid, []))

                substrate_counts[substrate] += 1
                language_counts[lang] += 1
                for cit in s.get("historical_citations") or []:
                    if isinstance(cit, dict):
                        ckey = (
                            cit.get("target_year", ""),
                            str(cit.get("target_entity", "")).strip(),
                            str(cit.get("type", "")).strip(),
                        )
                    else:
                        ckey = ("", str(cit).strip(), "citation")
                    citation_counts[ckey] += 1
                    citation_runs[ckey].add(run_id)

                rec = {
                    "global_idx": global_idx,
                    "surviving_idx": global_surv_idx,
                    "run_id": run_id,
                    "event_date": spec["event_date"],
                    "corridor": spec["corridor"],
                    "record_id": cid,
                    "slot_index": slot.get("slot_index"),
                    "status": "SURVIVING_VERIFIED_SIGN",
                    "tombstone_class": "",
                    "feed_id": str(s.get("video_id") or ""),
                    "source_channel": str(s.get("source_channel") or ""),
                    "is_thumbnail": is_thumb,
                    "timestamp_sec": peak_sec,
                    "s_route_0_1": s_route_val,
                    "transcription": verbatim,
                    "english_translation": en_trans,
                    "script": lang,
                    "substrate": substrate,
                    "is_handmade": is_handmade,
                    "ghost_erased_in_feed": is_ghost,
                    "survived_to_broadcast_or_thumbnail": survived_bcast,
                    "cie_l_star": l_star_val,
                    "zone_0_10": zone_val,
                    "hexagram_bits": hex_bits,
                    "hexagram_index": hex_idx,
                    "sift_pair_id": pair_ids,
                    "card_rel_path": card_rel,
                    "rubbing_rel_path": rubbing_rel,
                    "locator_rel_path": locator_rel,
                }
                run_surv_records.append(rec)
                all_records.append(rec)
            else:
                tclass = str(slot.get("tombstone_class") or "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE")
                assert tclass in TOMBSTONE_CLASSES, f"Unknown tombstone_class {tclass} in {run_id}/{cid}"
                run_tomb_classes[tclass] += 1
                tombstone_totals[tclass] += 1

                is_thumb = bool(slot.get("is_thumbnail", False))
                peak_sec = round(float(slot.get("peak_sec", 0.0) or 0.0), 2)
                verbatim = clean_plain(slot.get("verbatim_text") or f"[TOMBSTONE // {tclass}]")

                rec = {
                    "global_idx": global_idx,
                    "surviving_idx": None,
                    "run_id": run_id,
                    "event_date": spec["event_date"],
                    "corridor": spec["corridor"],
                    "record_id": cid,
                    "slot_index": slot.get("slot_index"),
                    "status": "TOMBSTONE_LACUNA",
                    "tombstone_class": tclass,
                    "feed_id": str(slot.get("video_id") or ""),
                    "source_channel": "",
                    "is_thumbnail": is_thumb,
                    "timestamp_sec": peak_sec,
                    "s_route_0_1": "",
                    "transcription": verbatim,
                    "english_translation": "",
                    "script": "",
                    "substrate": "",
                    "is_handmade": "",
                    "ghost_erased_in_feed": bool(slot.get("ghost_erased_in_feed", True)),
                    "cie_l_star": "",
                    "zone_0_10": "",
                    "hexagram_bits": "",
                    "hexagram_index": None,
                    "sift_pair_id": "",
                    "card_rel_path": "",
                    "rubbing_rel_path": "",
                    "locator_rel_path": "",
                }
                run_tomb_records.append(rec)
                all_records.append(rec)

        assert len(run_surv_records) == surv_count
        assert len(run_tomb_records) == tomb_count

        # Build flat SIFT pairs with resolved card paths
        surv_rec_by_id = {r["record_id"]: r for r in run_surv_records}
        for pr in pairs:
            ca = pr.get("card_a", "")
            cb = pr.get("card_b", "")
            all_pairs_flat.append({
                "run_id": run_id,
                "date_display": spec["date_display"],
                "pair_id": pr.get("pair_id", ""),
                "card_a": ca,
                "card_a_rel": surv_rec_by_id[ca]["card_rel_path"] if ca in surv_rec_by_id else "",
                "card_b": cb,
                "card_b_rel": surv_rec_by_id[cb]["card_rel_path"] if cb in surv_rec_by_id else "",
                "classification": pr.get("classification", ""),
                "subimage_inliers": pr.get("subimage_inliers", 0),
                "forensic_evidence": clean_plain(pr.get("forensic_evidence", "")),
            })

        # Compute per-run summary metrics
        ghost_count = sum(1 for r in run_surv_records if r["ghost_erased_in_feed"])
        bcast_count = surv_count - ghost_count
        anchor_id = spec["anchor_video_id"]
        anchor_non_thumb = [
            r for r in run_surv_records
            if r["feed_id"] == anchor_id and not r["is_thumbnail"]
        ]
        anchor_ghosts = sum(1 for r in anchor_non_thumb if r["ghost_erased_in_feed"])
        anchor_ghost_pct = round(100.0 * anchor_ghosts / len(anchor_non_thumb), 1) if anchor_non_thumb else 0.0
        overall_ghost_pct = round(100.0 * ghost_count / surv_count, 1)

        handmade_count = sum(1 for r in run_surv_records if r["is_handmade"])
        handmade_pct = round(100.0 * handmade_count / surv_count, 1)

        non_en_count = sum(
            1 for r in run_surv_records
            if r["script"] not in ("en", "none", "")
        )
        non_en_pct = round(100.0 * non_en_count / surv_count, 1)

        run_summaries.append({
            **spec,
            "surviving_count": surv_count,
            "tombstone_count": tomb_count,
            "total_slots": surv_count + tomb_count,
            "tombstone_breakdown": {tc: run_tomb_classes[tc] for tc in TOMBSTONE_CLASSES},
            "ghost_count": ghost_count,
            "broadcast_count": bcast_count,
            "overall_ghost_pct": overall_ghost_pct,
            "anchor_non_thumb_count": len(anchor_non_thumb),
            "anchor_ghost_count": anchor_ghosts,
            "anchor_ghost_pct": anchor_ghost_pct,
            "sift_pair_count": len(pairs),
            "handmade_count": handmade_count,
            "handmade_pct": handmade_pct,
            "non_en_count": non_en_count,
            "non_en_pct": non_en_pct,
        })

        surviving_by_run[run_id] = run_surv_records
        tombstones_by_run[run_id] = run_tomb_records

    # Global conservation assertions
    total_surv = sum(len(v) for v in surviving_by_run.values())
    total_tomb = sum(len(v) for v in tombstones_by_run.values())
    total_slots = len(all_records)
    total_pairs = len(all_pairs_flat)

    assert total_surv == 458, f"Expected 458 surviving signs, got {total_surv}"
    assert total_tomb == 448, f"Expected 448 tombstones, got {total_tomb}"
    assert total_slots == 906, f"Expected 906 total slots, got {total_slots}"
    assert total_surv + total_tomb == total_slots
    assert total_pairs == 50, f"Expected 50 SIFT pairs, got {total_pairs}"

    # Write CSV (all 906 canonical records)
    csv_path = ROOT / "corpus/master_sign_index_all_runs.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for rec in all_records:
            row = {col: rec.get(col, "") for col in CSV_COLUMNS}
            writer.writerow(row)

    # Global summary stats
    total_ghosts = sum(r["ghost_count"] for r in run_summaries)
    total_handmade = sum(r["handmade_count"] for r in run_summaries)
    total_non_en = sum(r["non_en_count"] for r in run_summaries)

    cross_run_summary = {
        "experiments_count": len(run_summaries),
        "surviving_verified_signs": total_surv,
        "tombstone_lacunae_total": total_tomb,
        "canonical_slots_total": total_slots,
        "conservation_identity_holds": (total_surv + total_tomb == total_slots),
        "verified_cross_camera_pairs": total_pairs,
        "overall_ghost_signs": total_ghosts,
        "overall_ghost_pct": round(100.0 * total_ghosts / total_surv, 1),
        "overall_handmade_signs": total_handmade,
        "overall_handmade_pct": round(100.0 * total_handmade / total_surv, 1),
        "overall_non_english_or_bilingual_signs": total_non_en,
        "overall_non_english_or_bilingual_pct": round(100.0 * total_non_en / total_surv, 1),
        "tombstone_breakdown_total": {tc: tombstone_totals[tc] for tc in TOMBSTONE_CLASSES},
        "substrate_breakdown": dict(substrate_counts.most_common()),
        "language_breakdown": dict(language_counts.most_common()),
        "top_historical_citations": [
            {
                "year": k[0],
                "entity": k[1],
                "citation_type": k[2],
                "count": cnt,
                "runs": sorted(citation_runs[k]),
            }
            for k, cnt in citation_counts.most_common()
        ],
    }

    # Write JSON mirror
    json_out_path = ROOT / "corpus/master_sign_index_all_runs.json"
    json_payload = {
        "schema_version": "SCION-MASTER-INDEX-2.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cross_run_summary": cross_run_summary,
        "runs": run_summaries,
        "cross_camera_pairs": all_pairs_flat,
        "records": [
            {col: rec.get(col, "") for col in CSV_COLUMNS}
            for rec in all_records
        ],
    }
    json_out_path.write_text(
        json.dumps(json_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Build MASTER_SIGN_INDEX_ALL_RUNS.md
    md_lines: list[str] = []
    md_lines.append("# MASTER SIGN INDEX — ALL 6 PROTEST CORRIDORS (UNABRIDGED)")
    md_lines.append("")
    md_lines.append(
        "> **100% Conservation Verified:** **`458` Surviving Verified Signs + `448` Explicit Tombstone Lacunae = `906` Total Canonical Slots** across all `6` longitudinal NYC protest experiments (`50` verified cross-camera SIFT/homography pairs, `0` broken WebP links, `0` omitted rows)."
    )
    md_lines.append("")
    md_lines.append(
        f"- **Machine-Readable Ledgers:** [master_sign_index_all_runs.csv]({file_uri('corpus/master_sign_index_all_runs.csv')}) (`906` rows) · [master_sign_index_all_runs.json]({file_uri('corpus/master_sign_index_all_runs.json')}) (`906` records + stats)"
    )
    md_lines.append(
        f"- **Reproducible Compiler:** [build_master_sign_index.py]({file_uri('pipeline/build_master_sign_index.py')})"
    )
    md_lines.append(
        f"- **Companion Surfaces:** [Interactive 6-Corridor SCION Observatory]({file_uri('scion_observatory/index.html')}) · [6-Corridor Pipeline Stress-Test Report]({file_uri('PIPELINE_STRESS_TEST_REPORT.md')}) · [Project README]({file_uri('README.md')})"
    )
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # Section 1: Executive Summary Table
    md_lines.append("## 1. Executive Summary Across All 6 Experiments")
    md_lines.append("")
    md_lines.append(
        "| # | Date | Experiment & Corridor | Surviving | Biometric | Chyron | Civic | Flag | Occluded | Tombstones | Total Slots | Ghost Erasure (Overall / Anchor) | SIFT Pairs | Handmade % | Bilingual / Non-EN % | SCION Suite & Essay Cut |"
    )
    md_lines.append(
        "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |"
    )
    for r in run_summaries:
        tb = r["tombstone_breakdown"]
        suite_link = f"[SCION Suite]({file_uri(r['scion_suite_rel'])})"
        cut_link = f"[Essay Cut]({file_uri(r['essay_cut_rel'])})"
        md_lines.append(
            f"| {r['order']} | {r['date_display']} | **{r['title']}**<br/>_{r['corridor']}_ "
            f"| **{r['surviving_count']}** "
            f"| {tb['CIVIL_CONTRACT_BIOMETRIC_QUARANTINE']} "
            f"| {tb['BROADCAST_CHYRON_FRAMING_OVERLAY']} "
            f"| {tb['CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN']} "
            f"| {tb['PURE_FLAG_WITHOUT_TEXT']} "
            f"| {tb['OCCLUDED_OR_MOTION_BLUR_TOMBSTONE']} "
            f"| **{r['tombstone_count']}** "
            f"| **{r['total_slots']}** "
            f"| {r['overall_ghost_pct']}% ({r['ghost_count']}/{r['surviving_count']}) / {r['anchor_ghost_pct']}% ({r['anchor_ghost_count']}/{r['anchor_non_thumb_count']}) "
            f"| {r['sift_pair_count']} "
            f"| {r['handmade_pct']}% ({r['handmade_count']}) "
            f"| {r['non_en_pct']}% ({r['non_en_count']}) "
            f"| {suite_link} · {cut_link} |"
        )
    md_lines.append(
        f"| **Σ** | **2020–2026** | **ALL 6 CORRIDORS COMBINED** "
        f"| **{total_surv}** "
        f"| **{tombstone_totals['CIVIL_CONTRACT_BIOMETRIC_QUARANTINE']}** "
        f"| **{tombstone_totals['BROADCAST_CHYRON_FRAMING_OVERLAY']}** "
        f"| **{tombstone_totals['CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN']}** "
        f"| **{tombstone_totals['PURE_FLAG_WITHOUT_TEXT']}** "
        f"| **{tombstone_totals['OCCLUDED_OR_MOTION_BLUR_TOMBSTONE']}** "
        f"| **{total_tomb}** "
        f"| **{total_slots}** "
        f"| **{cross_run_summary['overall_ghost_pct']}% ({total_ghosts}/{total_surv})** "
        f"| **{total_pairs}** "
        f"| **{cross_run_summary['overall_handmade_pct']}% ({total_handmade})** "
        f"| **{cross_run_summary['overall_non_english_or_bilingual_pct']}% ({total_non_en})** "
        f"| [Observatory]({file_uri('scion_observatory/index.html')}) |"
    )
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # Section 2: Cross-Corridor Substrate & Language Breakdown
    md_lines.append("## 2. Cross-Corridor Substrate & Language Breakdown")
    md_lines.append("")
    md_lines.append("### 2.1 Material Substrates (`458` Surviving Verified Signs)")
    md_lines.append("")
    md_lines.append("| Substrate Material | Count | Share of Corpus |")
    md_lines.append("| :--- | :---: | :---: |")
    for sub, cnt in substrate_counts.most_common():
        pct = round(100.0 * cnt / total_surv, 1)
        md_lines.append(f"| `{sub}` | {cnt} | {pct}% |")
    md_lines.append("")

    md_lines.append("### 2.2 Script & Language Modes (`458` Surviving Verified Signs)")
    md_lines.append("")
    md_lines.append("| Language / Script Mode | Count | Share of Corpus |")
    md_lines.append("| :--- | :---: | :---: |")
    for lang, cnt in language_counts.most_common():
        pct = round(100.0 * cnt / total_surv, 1)
        md_lines.append(f"| `{lang}` | {cnt} | {pct}% |")
    md_lines.append("")

    md_lines.append("### 2.3 Recurring Historical Citations Across Corridors")
    md_lines.append("")
    md_lines.append("| Target Year | Cited Historical Figure / Event / Statute | Citation Type | Mentions | Corridors |")
    md_lines.append("| :---: | :--- | :--- | :---: | :--- |")
    for item in cross_run_summary["top_historical_citations"]:
        runs_str = ", ".join(f"`{rn}`" for rn in item["runs"])
        md_lines.append(
            f"| {item['year']} | {clean_md(item['entity'])} | `{item['citation_type']}` | {item['count']} | {runs_str} |"
        )
    md_lines.append("")

    md_lines.append(f"### 2.4 All `{total_pairs}` Verified Cross-Camera SIFT / Homography Pairs")
    md_lines.append("")
    md_lines.append("| # | Run | Pair ID | Card A | Card B | Classification | Inliers | Forensic Evidence |")
    md_lines.append("| :---: | :--- | :--- | :---: | :---: | :--- | :---: | :--- |")
    for idx_p, pr in enumerate(all_pairs_flat, start=1):
        ca_link = f"[{pr['card_a']}]({file_uri(pr['card_a_rel'])})" if pr["card_a_rel"] else pr["card_a"]
        cb_link = f"[{pr['card_b']}]({file_uri(pr['card_b_rel'])})" if pr["card_b_rel"] else pr["card_b"]
        md_lines.append(
            f"| {idx_p} | {pr['date_display']} | `{pr['pair_id']}` | {ca_link} | {cb_link} | `{pr['classification']}` | {pr['subimage_inliers']} | {clean_md(pr['forensic_evidence'])} |"
        )
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # Section 3: ALL 458 SURVIVING VERIFIED SIGNS LISTED IN FULL
    md_lines.append("## 3. Unabridged Master Ledger — All `458` Surviving Verified Signs")
    md_lines.append("")
    md_lines.append(
        "Organized chronologically across all `6` protest experiments. Every surviving sign is listed verbatim with clickable `SignCard` WebP links, feed/timestamp provenance, substrate, script, Farocki broadcast/ghost status, CIE `L*` Zone, 6-bit Luopan Hexagram, and cross-camera SIFT pair IDs."
    )
    md_lines.append("")

    for r in run_summaries:
        run_id = r["run_id"]
        recs = surviving_by_run[run_id]
        md_lines.append(
            f"### 3.{r['order']} {r['date_display']} — {r['title']} (`{len(recs)}` Surviving Signs)"
        )
        md_lines.append("")
        md_lines.append(
            f"- **Corridor:** {r['corridor']} · **Canonical Slots:** `{r['surviving_count']}` surviving + `{r['tombstone_count']}` tombstones = `{r['total_slots']}` · "
            f"[Run SCION Suite]({file_uri(r['scion_suite_rel'])}) · [Essay Cut]({file_uri(r['essay_cut_rel'])}) · [Per-Run Index]({file_uri(r['run_index_rel'])})"
        )
        md_lines.append("")
        md_lines.append(
            "| # | Sign ID | Card | Feed & Timestamp | Verbatim Transcription (EN / ZH / Original) | Substrate & Mode | Script | Broadcast vs. Ghost | Zone L* | Hexagram | SIFT Pair |"
        )
        md_lines.append(
            "| :---: | :--- | :---: | :--- | :--- | :--- | :---: | :--- | :---: | :---: | :--- |"
        )
        for rec in recs:
            card_link = f"[webp]({file_uri(rec['card_rel_path'])})"
            ts_str = fmt_timestamp(rec["timestamp_sec"], rec["is_thumbnail"])
            feed_ts = f"`{rec['feed_id']}` ({ts_str})" if rec["is_thumbnail"] else f"`{rec['feed_id']}` @ `{ts_str}`"

            txt_md = clean_md(rec["transcription"])
            en_md = clean_md(rec["english_translation"])
            if en_md and en_md.lower() != txt_md.lower() and rec["script"] not in ("en", "none", ""):
                full_txt = f"{txt_md} — *EN:* {en_md}"
            else:
                full_txt = txt_md or "*(non-verbal / symbolic placard)*"

            mode_label = "Handmade" if rec["is_handmade"] else "Printed"
            sub_mode = f"`{rec['substrate']}` ({mode_label})"
            bcast_label = "Ghost (Erased)" if rec["ghost_erased_in_feed"] else "Broadcast / Thumb"
            zone_str = f"Z{rec['zone_0_10']} ({rec['cie_l_star']})" if rec["zone_0_10"] != "" else "—"
            hex_str = f"`{rec['hexagram_bits']}` (#{rec['hexagram_index']})" if rec["hexagram_bits"] else "—"
            pair_str = f"`{rec['sift_pair_id']}`" if rec["sift_pair_id"] else "—"

            md_lines.append(
                f"| {rec['surviving_idx']} | `{rec['record_id']}` | {card_link} | {feed_ts} | {full_txt} | {sub_mode} | `{rec['script']}` | {bcast_label} | {zone_str} | {hex_str} | {pair_str} |"
            )
        md_lines.append("")

    md_lines.append("---")
    md_lines.append("")

    # Section 4: Complete Tombstone Lacuna Ledger Summary
    md_lines.append("## 4. Complete Tombstone Lacuna Ledger Summary (`448` Explicit Tombstones)")
    md_lines.append("")
    md_lines.append(
        f"Every non-surviving canonical detection slot is explicitly preserved as a typed **Tombstone Lacuna** so that `458 + 448 == 906` holds without silent omission. All `448` individual tombstone records (with `record_id`, `tombstone_class`, `feed_id`, `timestamp_sec`, and reason) are included row-for-row in [master_sign_index_all_runs.csv]({file_uri('corpus/master_sign_index_all_runs.csv')}) and [master_sign_index_all_runs.json]({file_uri('corpus/master_sign_index_all_runs.json')})."
    )
    md_lines.append("")
    md_lines.append("### 4.1 Tombstone Lacunae by Run & Epigraphic Class")
    md_lines.append("")
    md_lines.append(
        "| # | Experiment | Biometric Quarantine | Broadcast Chyron | Civic Infrastructure | Pure Flag (No Text) | Occluded / Blur | Run Tombstones | Surviving | Conserved Total |"
    )
    md_lines.append(
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    )
    for r in run_summaries:
        tb = r["tombstone_breakdown"]
        md_lines.append(
            f"| {r['order']} | **{r['date_display']}** — {r['run_id']} "
            f"| {tb['CIVIL_CONTRACT_BIOMETRIC_QUARANTINE']} "
            f"| {tb['BROADCAST_CHYRON_FRAMING_OVERLAY']} "
            f"| {tb['CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN']} "
            f"| {tb['PURE_FLAG_WITHOUT_TEXT']} "
            f"| {tb['OCCLUDED_OR_MOTION_BLUR_TOMBSTONE']} "
            f"| **{r['tombstone_count']}** "
            f"| {r['surviving_count']} "
            f"| **{r['total_slots']}** |"
        )
    md_lines.append(
        f"| **Σ** | **TOTAL (6 Corridors)** "
        f"| **{tombstone_totals['CIVIL_CONTRACT_BIOMETRIC_QUARANTINE']}** "
        f"| **{tombstone_totals['BROADCAST_CHYRON_FRAMING_OVERLAY']}** "
        f"| **{tombstone_totals['CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN']}** "
        f"| **{tombstone_totals['PURE_FLAG_WITHOUT_TEXT']}** "
        f"| **{tombstone_totals['OCCLUDED_OR_MOTION_BLUR_TOMBSTONE']}** "
        f"| **{total_tomb}** "
        f"| **{total_surv}** "
        f"| **{total_slots}** |"
    )
    md_lines.append("")

    md_lines.append("### 4.2 Tombstone Class Share Across All `448` Lacunae")
    md_lines.append("")
    md_lines.append("| Tombstone Class | Label | Count | Share of `448` Tombstones | Share of `906` Total Slots |")
    md_lines.append("| :--- | :--- | :---: | :---: | :---: |")
    for tc in TOMBSTONE_CLASSES:
        cnt = tombstone_totals[tc]
        md_lines.append(
            f"| `{tc}` | {TOMBSTONE_SHORT[tc]} | {cnt} | {round(100.0 * cnt / total_tomb, 1)}% | {round(100.0 * cnt / total_slots, 1)}% |"
        )
    md_lines.append("")

    md_out_path = ROOT / "MASTER_SIGN_INDEX_ALL_RUNS.md"
    md_text = "\n".join(md_lines) + "\n"
    md_out_path.write_text(md_text, encoding="utf-8")

    # Self-verify generated outputs
    verify_outputs(md_out_path, csv_path, json_out_path)
    return cross_run_summary


def verify_outputs(md_path: Path, csv_path: Path, json_path: Path) -> None:
    md_text = md_path.read_text(encoding="utf-8")

    # 1. Verify exactly 458 surviving sign rows in Section 3 tables
    sign_row_re = re.compile(r"^\| (\d+) \| `([^`]+)` \| \[webp\]\((file://[^)]+)\) \|", re.MULTILINE)
    matches = sign_row_re.findall(md_text)
    assert len(matches) == 458, f"Expected 458 surviving sign rows in MD, found {len(matches)}"
    indices = [int(m[0]) for m in matches]
    assert indices == list(range(1, 459)), "Surviving sign indices in MD are not strictly 1..458"

    # 2. Verify zero broken WebP file:// links in MD
    from urllib.parse import unquote
    webp_links = re.findall(r"file://([^)\s]+\.webp)", md_text)
    assert len(webp_links) >= 458, f"Expected >= 458 WebP links in MD, got {len(webp_links)}"
    broken = [u for u in webp_links if not Path(unquote(u)).is_file()]
    assert not broken, f"Broken WebP links in MD: {broken[:5]}"

    # 3. Verify zero truncation placeholders
    trunc_patterns = [r"\.\.\.\s*and \d+ more", r"omitted for brevity", r"\[truncated\]", r"\bTODO\b"]
    for pat in trunc_patterns:
        assert not re.search(pat, md_text, re.IGNORECASE), f"Found forbidden placeholder matching {pat!r}"

    # 4. Verify CSV has 906 data rows (458 surviving + 448 tombstones)
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 906, f"Expected 906 CSV rows, got {len(rows)}"
    csv_surv = sum(1 for r in rows if r["status"] == "SURVIVING_VERIFIED_SIGN")
    csv_tomb = sum(1 for r in rows if r["status"] == "TOMBSTONE_LACUNA")
    assert csv_surv == 458 and csv_tomb == 448, f"CSV conservation mismatch: {csv_surv}+{csv_tomb}"
    for r in rows:
        if r["status"] == "SURVIVING_VERIFIED_SIGN":
            for col in ("card_rel_path", "rubbing_rel_path", "locator_rel_path"):
                assert r[col] and (ROOT / r[col]).is_file(), f"Broken CSV {col} for {r['record_id']}: {r[col]}"

    # 5. Verify JSON mirror has 906 records
    jdata = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(jdata["records"]) == 906, f"Expected 906 JSON records, got {len(jdata['records'])}"
    assert len(jdata["cross_camera_pairs"]) == 50, f"Expected 50 JSON pairs, got {len(jdata['cross_camera_pairs'])}"
    assert jdata["cross_run_summary"]["conservation_identity_holds"] is True

    print(
        f"[OK] Master Sign Index compiled & verified:\n"
        f"  - MD surviving sign rows : {len(matches)} (1..458)\n"
        f"  - MD WebP links checked  : {len(webp_links)} (0 broken)\n"
        f"  - CSV records            : {len(rows)} ({csv_surv} surviving + {csv_tomb} tombstones)\n"
        f"  - JSON records / pairs   : {len(jdata['records'])} / {len(jdata['cross_camera_pairs'])}\n"
        f"  - Truncation placeholders: 0"
    )


if __name__ == "__main__":
    build()
