#!/usr/bin/env python3
"""
SCION Observatory Data Bundler (v1.0 — per UI_ARCHITECTURE.md Section 4)
Auto-discovers all SCION v2 protest corridor datasets and rendered SCION films,
enforces hard conservation invariants (surviving + tombstones == total_slots)
and zero PII/face-leak guards, verifies 0 broken asset links on disk, and writes:
  - scion_observatory/data/observatory_bundle.js  (window.OBSERVATORY_DATA = ...)
  - scion_observatory/data/observatory_manifest.json
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

OBSERVATORY_DIR = Path(__file__).resolve().parent
REPO_ROOT = OBSERVATORY_DIR.parent
DATA_OUT_DIR = OBSERVATORY_DIR / "data"

ROUTE_LANDMARKS = [
    {"s": 0.0, "label": "Cadman Plaza (Brooklyn)"},
    {"s": 0.25, "label": "Brooklyn Tower"},
    {"s": 0.50, "label": "Brooklyn Bridge Mid-Span"},
    {"s": 0.75, "label": "Manhattan Tower"},
    {"s": 1.0, "label": "Foley Square / City Hall"},
]

TOMBSTONE_LEGEND = [
    {"id": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE", "short": "Biometric Quarantine", "glyph": "solid_crosshair"},
    {"id": "BROADCAST_CHYRON_FRAMING_OVERLAY", "short": "Broadcast Chyron", "glyph": "hollow_chyron"},
    {"id": "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN", "short": "Civic Infrastructure", "glyph": "diamond_outline"},
    {"id": "PURE_FLAG_WITHOUT_TEXT", "short": "Pure Flag (No Text)", "glyph": "split_pennant"},
    {"id": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE", "short": "Occluded / Blur", "glyph": "dashed_slash"},
]

CANONICAL_RUN_SPECS = [
    {
        "run_id": "jun_2020_floyd_bb",
        "rel_json": "runs/2020_06_brooklyn_bridge_floyd/scion_v2.json",
        "short_label": "2020 Floyd",
        "default_title": "June 2020 Brooklyn Bridge George Floyd March",
        "default_date": "2020-06",
        "default_year": 2020,
        "default_route": "Cadman Plaza (s=0.0) -> Brooklyn Bridge -> Foley Sq (s=1.0)",
        "is_bridge_corridor": True,
    },
    {
        "run_id": "apr_2021_stop_asian_hate",
        "rel_json": "runs/2021_0404_brooklyn_bridge/scion_v2.json",
        "short_label": "2021 #StopAsianHate",
        "default_title": "Apr 4, 2021 Brooklyn Bridge #StopAsianHate March",
        "default_date": "2021-04-04",
        "default_year": 2021,
        "default_route": "Foley Sq (s=1.0) -> Brooklyn Bridge -> Cadman Plaza (s=0.0)",
        "is_bridge_corridor": True,
    },
    {
        "run_id": "oct_2023_gaza_bb",
        "rel_json": "runs/2023_brooklyn_bridge_gaza/scion_v2.json",
        "short_label": "2023 Gaza",
        "default_title": "Oct 2023 Brooklyn Bridge Gaza Solidarity March",
        "default_date": "2023-10-28",
        "default_year": 2023,
        "default_route": "Cadman Plaza (s=0.0) -> Brooklyn Bridge -> Foley Sq (s=1.0)",
        "is_bridge_corridor": True,
    },
    {
        "run_id": "oct_2023_antihate_bb",
        "rel_json": "runs/2023_brooklyn_bridge_antihate/scion_v2.json",
        "short_label": "2020 Jan Anti-Hate",
        "default_title": "Jan 5, 2020 Brooklyn Bridge 'No Hate, No Fear' Anti-Hate & Jewish Solidarity March",
        "default_date": "2020-01-05",
        "default_year": 2020,
        "default_route": "Foley Sq -> Brooklyn Bridge -> Cadman Plaza",
        "is_bridge_corridor": True,
    },
    {
        "run_id": "jan_2026_foley_ice",
        "rel_json": "runs/2026_01_foley_square_ice/scion_v2.json",
        "short_label": "Jan 2026 ICE",
        "default_title": "Jan 2026 Foley Square Anti-ICE Protests",
        "default_date": "2026-01",
        "default_year": 2026,
        "default_route": "Foley Square / Federal Plaza Civic Corridor",
        "is_bridge_corridor": False,
    },
    {
        "run_id": "dec_2026_jacky_cai",
        "rel_json": "mountains_and_sea_build/data/scion_mountains_sea_v2.json",
        "short_label": "Dec 2026 Jacky",
        "default_title": "Dec 5, 2026 Brooklyn Bridge March for Jacky Liang",
        "default_date": "2026-12-05",
        "default_year": 2026,
        "default_route": "Cadman Plaza (s=0.0) -> Brooklyn Bridge -> Foley Sq (s=1.0)",
        "is_bridge_corridor": True,
        "default_anchor_video_id": "6a6u6p6IvEo",
        "default_anchor_duration_sec": 1502,
    },
]

ASIAN_HATE_RUN_IDS = {"apr_2021_stop_asian_hate", "dec_2026_jacky_cai"}

CANONICAL_FILMS = [
    {
        "id": "asian_hate_twin",
        "title": "Asian Hate Bridge Twin · 2021 #StopAsianHate ↔ 2026 Jacky Liang",
        "category": "Asian Hate Twin Film",
        "run_id": "ASIAN_HATE",
        "scope": "asian_hate",
        "rel_path": "mountains_and_sea_build/films/op_series/asian_hate_2021_2026_twin_film.mp4",
        "description": "Same Brooklyn Bridge wooden promenade 5.7 years apart: reverse-direction comparative essay.",
    },
    {
        "id": "op01_manifold",
        "title": "SCION OP-01 · Ten-Thousand-Li Manifold",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op01_ten_thousand_li_manifold.mp4",
        "description": "Continuous orthographic relief where protest sign density carves Northern Song mountain ridges.",
    },
    {
        "id": "op02_longmai",
        "title": "SCION OP-02 · Longmai Cleavage Strata",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op02_longmai_cleavage_strata.mp4",
        "description": "Geological dragon-vein strata cleavage across 6 NYC protest corridors.",
    },
    {
        "id": "op03_watershed",
        "title": "SCION OP-03 · Causal Watershed Flux",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op03_causal_watershed_flux.mp4",
        "description": "Monotonic slogan watershed rivers separating broadcast survivors from ghost signs.",
    },
    {
        "id": "op04_helical",
        "title": "SCION OP-04 · Helical Scroll Torsion",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op04_helical_scroll_torsion.mp4",
        "description": "Helical handscroll torsion unrolling the Brooklyn Bridge spine from Cadman Plaza to Foley Square.",
    },
    {
        "id": "op05_liubai",
        "title": "SCION OP-05 · Liubai Lacuna Sanctuary",
        "category": "SCION Operator Film",
        "run_id": "dec_2026_jacky_cai",
        "scope": "asian_hate",
        "rel_path": "mountains_and_sea_build/films/tier1/op05_liubai_lacuna_sanctuary.mp4",
        "description": "Counter-archival tombstone geometry and negative-space dramaturgy.",
    },
    {
        "id": "op06_sanyuan",
        "title": "SCION OP-06 · San Yuan Epoch Cadence",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/tier1/op06_san_yuan_epoch_cadence.mp4",
        "description": "Continuous oblique handscroll cadence across Three Distances.",
    },
    {
        "id": "op07_gaoyuan",
        "title": "SCION OP-07 · Gaoyuan Escarpment Mass",
        "category": "SCION Operator Film",
        "run_id": "dec_2026_jacky_cai",
        "scope": "asian_hate",
        "rel_path": "mountains_and_sea_build/films/tier1/op07_gaoyuan_escarpment_mass.mp4",
        "description": "Northern Song vertical monolith escarpment and human-scale traversal.",
    },
    {
        "id": "op08_pingyuan",
        "title": "SCION OP-08 · Pingyuan Estuary Dispersal",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op08_pingyuan_estuary_dispersal.mp4",
        "description": "Receding planar marshes and cross-corridor slogan echoes along the East River.",
    },
    {
        "id": "op09_morton",
        "title": "SCION OP-09 · Morton Octree Excavation",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/films/op_series/op09_morton_octree_excavation.mp4",
        "description": "Space-filling Morton octree excavation of epigraphic tombstones and Farocki broadcast erasures.",
    },
    {
        "id": "shenyuan_film",
        "title": "SCION OP-10 · Mountains & Sea Shenyuan Film",
        "category": "SCION Operator Film",
        "run_id": "dec_2026_jacky_cai",
        "scope": "asian_hate",
        "rel_path": "archive/cuts/mountains_and_sea_shenyuan_film.mp4",
        "description": "Deep-distance counter-forensic montage.",
    },
    {
        "id": "tier2_showcase",
        "title": "SCION Tier-2 Showcase (5 Vector Engines)",
        "category": "SCION Operator Film",
        "run_id": "ALL",
        "scope": "all",
        "rel_path": "mountains_and_sea_build/tier2_suite/tier2_scion_showcase_film.mp4",
        "description": "Multiplane, Zone, Hilbert, Strata, and Alluvial vector reel.",
    },
    {
        "id": "essay_dec_2026",
        "title": "What Held Up · Dec 2026 Jacky Liang Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "dec_2026_jacky_cai",
        "scope": "asian_hate",
        "rel_path": "archive/cuts/what_held_up_essay_film.mp4",
        "description": "Synchronized street-walk audio + operational SignCard masks.",
    },
    {
        "id": "essay_apr_2021",
        "title": "Apr 4, 2021 #StopAsianHate Reverse Bridge Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "apr_2021_stop_asian_hate",
        "scope": "asian_hate",
        "rel_path": "runs/2021_0404_brooklyn_bridge/essay_cut_2021.mp4",
        "description": "Reverse-direction Brooklyn Bridge corridor essay assembly.",
    },
    {
        "id": "essay_jan_2026_ice",
        "title": "Jan 2026 Foley Square Anti-ICE Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "jan_2026_foley_ice",
        "scope": "all",
        "rel_path": "runs/2026_01_foley_square_ice/essay_cut_ice_2026.mp4",
        "description": "Foley Square anti-ICE demonstration counter-archive cut.",
    },
    {
        "id": "essay_jun_2020_floyd",
        "title": "Jun 2020 Brooklyn Bridge George Floyd Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "jun_2020_floyd_bb",
        "scope": "all",
        "rel_path": "runs/2020_06_brooklyn_bridge_floyd/essay_cut_floyd_2020.mp4",
        "description": "June 2020 Brooklyn Bridge George Floyd counter-archive essay cut.",
    },
    {
        "id": "essay_oct_2023_gaza",
        "title": "Oct 2023 Brooklyn Bridge Gaza Ceasefire Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "oct_2023_gaza_bb",
        "scope": "all",
        "rel_path": "runs/2023_brooklyn_bridge_gaza/essay_cut.mp4",
        "description": "Nocturnal kinetic stringer & broadcast Gaza Ceasefire march essay cut.",
    },
    {
        "id": "essay_jan_2020_antihate",
        "title": "Jan 5, 2020 'No Hate, No Fear' Solidarity Essay Cut",
        "category": "Protest Essay Film",
        "run_id": "oct_2023_antihate_bb",
        "scope": "all",
        "rel_path": "runs/2023_brooklyn_bridge_antihate/essay_cut.mp4",
        "description": "Broadcast-only & AP Wire Jewish solidarity march counter-archive cut.",
    },
]


def resolve_asset_path(raw_path: Optional[str], json_path: Path, required: bool = False) -> Optional[str]:
    """Resolve an asset path to a verified POSIX relative path from scion_observatory/."""
    if not raw_path:
        return None
    p = Path(raw_path)
    candidates: List[Path] = []
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.append(json_path.parent / p)
        candidates.append(json_path.parent.parent / p)
        candidates.append(REPO_ROOT / p)

    for cand in candidates:
        if cand.exists() and cand.is_file():
            rel = os.path.relpath(cand.resolve(), OBSERVATORY_DIR.resolve())
            return rel.replace(os.sep, "/")

    if required:
        raise FileNotFoundError(
            f"Broken required asset path '{raw_path}' in {json_path} "
            f"(checked: {[str(c) for c in candidates]})"
        )
    return None


def probe_video_duration(video_path: Path) -> Optional[float]:
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return round(float(res.stdout.strip()), 2)
    except Exception:
        pass
    return None


def classify_slogan_family(card: Dict[str, Any]) -> str:
    """Assign a normalized slogan_family for Alluvial Flux and Strata Fault cross-epoch links."""
    paleo = card.get("paleography") or {}
    cites = card.get("historical_citations") or []
    blob = " ".join(
        str(x or "")
        for x in [
            paleo.get("verbatim_text"),
            paleo.get("english_translation"),
            paleo.get("peircean_symbol"),
            " ".join(str(c.get("target_entity", "")) for c in cites if isinstance(c, dict)),
        ]
    ).lower()

    if any(k in blob for k in ["stop asian hate", "stopasianhate", "反仇恨", "反歧視", "反歧视", "不是病毒", "not a virus", "仇恨"]):
        return "stop_asian_hate"
    if any(k in blob for k in ["ice", "abolish", "deport", "immigrant", "migra", "renee", "good", "minneapolis", "sanctuary"]):
        return "abolish_ice_rights"
    if any(k in blob for k in ["gaza", "palestine", "ceasefire", "free palestine", "genocide", "rafah"]):
        return "ceasefire_solidarity"
    if any(k in blob for k in ["justice", "公道", "正義", "正义", "accountability", "floyd", "breonna", "jacky", "liang", "cai", "murder", "killed", "victim"]):
        return "justice_memorial"
    if any(k in blob for k in ["lives matter", "blm", "black lives", "solidarity", "unity", "together", "stand with", "團結", "团结", "愛", "love"]):
        return "solidarity_lives"
    if any(k in blob for k in ["safety", "safe", "protect", "police", "policy", "crime", "安全", "保護", "保护", "laws", "da "]):
        return "safety_policy"
    if cites:
        return "historical_citation"
    return "civic_dissent"


def discover_run_specs() -> List[Tuple[Dict[str, Any], Path]]:
    discovered: List[Tuple[Dict[str, Any], Path]] = []
    seen_paths: set[Path] = set()

    for spec in CANONICAL_RUN_SPECS:
        p = (REPO_ROOT / spec["rel_json"]).resolve()
        if p.exists() and p.is_file():
            discovered.append((spec, p))
            seen_paths.add(p)

    # Also auto-discover any extra runs/*/scion_v2.json not in CANONICAL_RUN_SPECS
    runs_dir = REPO_ROOT / "runs"
    if runs_dir.exists():
        for p in sorted(runs_dir.glob("*/scion_v2.json")):
            rp = p.resolve()
            if rp not in seen_paths:
                folder = p.parent.name
                m = re.match(r"(\d{4})", folder)
                yr = int(m.group(1)) if m else 2026
                spec = {
                    "run_id": folder,
                    "rel_json": str(rp.relative_to(REPO_ROOT)),
                    "short_label": folder.replace("_", " ").title()[:20],
                    "default_title": folder.replace("_", " ").title(),
                    "default_date": str(yr),
                    "default_year": yr,
                    "default_route": "NYC Civic Corridor",
                    "is_bridge_corridor": "brooklyn_bridge" in folder.lower(),
                }
                discovered.append((spec, rp))
                seen_paths.add(rp)

    return discovered


def build_bundle() -> Dict[str, Any]:
    run_specs = discover_run_specs()
    if not run_specs:
        raise RuntimeError("No SCION v2 JSON datasets found!")

    runs_out: List[Dict[str, Any]] = []
    cards_out: List[Dict[str, Any]] = []
    tombstones_out: List[Dict[str, Any]] = []
    pairs_out: List[Dict[str, Any]] = []

    for spec, json_path in run_specs:
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        run_id = spec["run_id"]
        rm = raw.get("run_metadata") or {}
        contract = raw.get("corpus_conservation_contract") or {}
        farocki = raw.get("farocki_seam_summary") or {}

        exact_date = rm.get("exact_date") or rm.get("exact_dates") or spec["default_date"]
        if isinstance(exact_date, list):
            exact_date = " / ".join(str(x) for x in exact_date)
        epoch_year = int(rm.get("epoch_year") or spec["default_year"])
        title = rm.get("title") or spec["default_title"]
        route = rm.get("route") or spec["default_route"]
        anchor_vid = rm.get("anchor_video_id") or spec.get("default_anchor_video_id") or ""
        anchor_dur = int(rm.get("anchor_duration_sec") or spec.get("default_anchor_duration_sec") or 0)

        surviving_raw = raw.get("surviving_signs") or []
        cm_raw = raw.get("conservation_matrix")
        if cm_raw is None:
            cm_raw = raw.get("conservation_matrix_174")
        if not isinstance(cm_raw, list):
            raise ValueError(f"Missing conservation_matrix in {json_path}")

        # Determine peak broadcast views in this run for Farocki asymmetry ratio
        peak_views = int(rm.get("top_broadcast_views") or 0)
        for s in surviving_raw:
            sv = int(s.get("source_views") or 0)
            if sv > peak_views:
                peak_views = sv
        if peak_views <= 0:
            peak_views = 1

        # Build pairs lookup
        paired_uids_map: Dict[str, List[str]] = {}
        run_pairs_raw = raw.get("mnemosyne_homography_pairs") or []
        for pair in run_pairs_raw:
            ca = pair.get("card_a")
            cb = pair.get("card_b")
            if not ca or not cb:
                continue
            uid_a = f"{run_id}::{ca}"
            uid_b = f"{run_id}::{cb}"
            paired_uids_map.setdefault(uid_a, [])
            if uid_b not in paired_uids_map[uid_a]:
                paired_uids_map[uid_a].append(uid_b)
            paired_uids_map.setdefault(uid_b, [])
            if uid_a not in paired_uids_map[uid_b]:
                paired_uids_map[uid_b].append(uid_a)

            pairs_out.append({
                "pair_uid": f"{run_id}::{pair.get('pair_id', f'{ca}_{cb}')}",
                "run_id": run_id,
                "pair_id": pair.get("pair_id") or f"{ca}_{cb}",
                "card_a_uid": uid_a,
                "card_b_uid": uid_b,
                "classification": pair.get("classification") or "CONFIRMED_PHYSICAL_INSTANCE",
                "subimage_inliers": int(pair.get("subimage_inliers") or 0),
                "forensic_evidence": pair.get("forensic_evidence") or "",
            })

        # Normalize surviving cards
        run_cards: List[Dict[str, Any]] = []
        for s in surviving_raw:
            cid = s["card_id"]
            uid = f"{run_id}::{cid}"
            paleo = s.get("paleography") or {}

            # Civil Contract / PII guard (Section 4.1 #5):
            # Never copy raw unfrosted frame_path; assert zero live bystander face leaks.
            residual_faces = int(s.get("residual_face_detections_on_card") or 0)
            assert paleo.get("live_bystander_face_leak") is not True, (
                f"Civil Contract violation: live_bystander_face_leak=True on {uid}"
            )

            card_rel = resolve_asset_path(s.get("card_path"), json_path, required=True)
            locator_rel = resolve_asset_path(s.get("locator_path"), json_path, required=False)
            rubbing_rel = resolve_asset_path(s.get("rubbing_path"), json_path, required=False)

            src_views = int(s.get("source_views") or 0)
            asym = round(peak_views / src_views, 2) if src_views > 0 else 1.0

            sens = s.get("sensitometry") or {}
            luo = s.get("luopan_hexagram") or {}
            bish = s.get("bisheng_slug") or {}
            spat = s.get("spatial_manifold") or {}

            card_obj = {
                "uid": uid,
                "run_id": run_id,
                "epoch_year": epoch_year,
                "card_id": cid,
                "slot_index": int(s.get("slot_index") if s.get("slot_index") is not None else 0),
                "video_id": s.get("video_id") or "",
                "is_thumbnail": bool(s.get("is_thumbnail", False)),
                "peak_sec": round(float(s.get("peak_sec") or 0.0), 2),
                "duration_sec": round(float(s.get("duration_sec") or 0.0), 2),
                "card_path": card_rel,
                "locator_path": locator_rel,
                "rubbing_path": rubbing_rel,
                "card_w": int(s.get("card_w") or 0),
                "card_h": int(s.get("card_h") or 0),
                "tilt_deg": round(float(s.get("tilt_deg") or 0.0), 2),
                "sam_iou": round(float(s.get("sam_iou") or 0.0), 3),
                "excised_bystander_faces": int(s.get("excised_bystander_faces") or 0),
                "residual_face_detections_on_card": residual_faces,
                "source_views": src_views,
                "source_modality": s.get("source_modality") or "unknown",
                "source_channel": s.get("source_channel") or "Unknown",
                "view_asymmetry_ratio": asym,
                "survived_to_broadcast_or_thumbnail": bool(s.get("survived_to_broadcast_or_thumbnail", False)),
                "is_ghost_sign": bool(s.get("is_ghost_sign", False)),
                "paired_card_uids": paired_uids_map.get(uid, []),
                "slogan_family": classify_slogan_family(s),
                "paleography": {
                    "verbatim_text": paleo.get("verbatim_text") or "",
                    "english_translation": paleo.get("english_translation") or "",
                    "is_handmade": bool(paleo.get("is_handmade", False)),
                    "language_mode": paleo.get("language_mode") or "en",
                    "barthes_register": paleo.get("barthes_register") or "studium_organized_slogan",
                    "artifact_kind": paleo.get("artifact_kind") or "protest_placard",
                    "substrate_material": paleo.get("substrate_material") or "posterboard",
                    "peircean_symbol": paleo.get("peircean_symbol") or "",
                },
                "sensitometry": {
                    "l_star_median": round(float(sens.get("l_star_median") or 50.0), 2),
                    "dynamic_range_l": round(float(sens.get("dynamic_range_l") or 20.0), 2),
                    "zone_0_10": int(sens.get("zone_0_10") if sens.get("zone_0_10") is not None else 5),
                    "five_ink_class": sens.get("five_ink_class") or "ZHONG (重墨 Heavy)",
                    "shadow_clip_ratio": round(float(sens.get("shadow_clip_ratio") or 0.0), 4),
                    "highlight_clip_ratio": round(float(sens.get("highlight_clip_ratio") or 0.0), 4),
                },
                "luopan_hexagram": {
                    "bits_b0_to_b5": luo.get("bits_b0_to_b5") or [0, 0, 0, 0, 0, 0],
                    "hex_index_0_63": int(luo.get("hex_index_0_63") or 0),
                    "binary_str": luo.get("binary_str") or "000000",
                    "trigram_pair": luo.get("trigram_pair") or "☷☷",
                },
                "bisheng_slug": {
                    "occluded_span_count": int(bish.get("occluded_span_count") or 0),
                    "estimated_redacted_chars": int(bish.get("estimated_redacted_chars") or 0),
                    "erased_from_feed_slug_void": bool(bish.get("erased_from_feed_slug_void", False)),
                },
                "spatial_manifold": {
                    "s_route_0_1": round(float(spat.get("s_route_0_1") if spat.get("s_route_0_1") is not None else 0.5), 4),
                    "multiplane_z_layer": int(spat.get("multiplane_z_layer") if spat.get("multiplane_z_layer") is not None else 3),
                    "parallax_velocity_coeff": round(float(spat.get("parallax_velocity_coeff") or 0.5), 4),
                },
                "historical_citations": s.get("historical_citations") or [],
            }
            run_cards.append(card_obj)

        # Normalize tombstones from conservation_matrix
        run_tombstones: List[Dict[str, Any]] = []
        tombstone_breakdown: Dict[str, int] = {t["id"]: 0 for t in TOMBSTONE_LEGEND}
        surviving_slots_in_matrix = 0

        for idx, slot in enumerate(cm_raw):
            status = slot.get("status") or "TOMBSTONE_LACUNA"
            if status in ("SURVIVING_VERIFIED_SIGN", "SURVIVING"):
                surviving_slots_in_matrix += 1
                continue
            cid = slot.get("card_id") or f"TOMB_{idx:04d}"
            tclass = slot.get("tombstone_class") or "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE"
            tombstone_breakdown[tclass] = tombstone_breakdown.get(tclass, 0) + 1
            run_tombstones.append({
                "uid": f"{run_id}::{cid}",
                "run_id": run_id,
                "card_id": cid,
                "slot_index": int(slot.get("slot_index") if slot.get("slot_index") is not None else idx),
                "tombstone_class": tclass,
                "video_id": slot.get("video_id") or "",
                "is_thumbnail": bool(slot.get("is_thumbnail", False)),
                "peak_sec": round(float(slot.get("peak_sec") or 0.0), 2),
                "verbatim_text": slot.get("verbatim_text") or f"[TOMBSTONE // {tclass}]",
            })

        # HARD CONSERVATION ASSERTIONS (Section 4.1 #4)
        total_slots = len(cm_raw)
        expected_total = int(contract.get("canonical_ingest_total", total_slots))
        expected_surv = int(contract.get("surviving_verified_signs", len(run_cards)))
        expected_tomb = int(contract.get("tombstone_lacunae_total", len(run_tombstones)))

        assert len(run_cards) + len(run_tombstones) == expected_total, (
            f"Conservation failed in {run_id}: {len(run_cards)} + {len(run_tombstones)} != {expected_total}"
        )
        assert len(run_cards) == expected_surv == surviving_slots_in_matrix, (
            f"Surviving count mismatch in {run_id}: cards={len(run_cards)}, contract={expected_surv}, matrix={surviving_slots_in_matrix}"
        )
        assert len(run_tombstones) == expected_tomb, (
            f"Tombstone count mismatch in {run_id}: tombs={len(run_tombstones)}, contract={expected_tomb}"
        )

        ghost_count = sum(1 for c in run_cards if c["is_ghost_sign"])
        surv_bcast_count = sum(1 for c in run_cards if c["survived_to_broadcast_or_thumbnail"])
        ghost_pct = round(100.0 * ghost_count / len(run_cards), 1) if run_cards else 0.0
        if farocki.get("anchor_ghost_ratio_pct") is not None:
            ghost_pct = round(float(farocki["anchor_ghost_ratio_pct"]), 1)
        elif farocki.get("anchor_ghost_rate_pct") is not None:
            ghost_pct = round(float(farocki["anchor_ghost_rate_pct"]), 1)

        runs_out.append({
            "run_id": run_id,
            "short_label": spec["short_label"],
            "title": title,
            "exact_date": str(exact_date),
            "epoch_year": epoch_year,
            "route": route,
            "is_bridge_corridor": bool(spec["is_bridge_corridor"]),
            "anchor_video_id": anchor_vid,
            "anchor_duration_sec": anchor_dur,
            "peak_broadcast_views": peak_views,
            "conservation": {
                "canonical_ingest_total": expected_total,
                "surviving_verified_signs": expected_surv,
                "tombstone_lacunae_total": expected_tomb,
                "conservation_identity_holds": True,
                "tombstone_breakdown": tombstone_breakdown,
            },
            "farocki_seam": {
                "ghost_signs": ghost_count,
                "broadcast_survivors": surv_bcast_count,
                "ghost_ratio_pct": ghost_pct,
                "confirmed_pairs": len(run_pairs_raw),
            },
        })

        cards_out.extend(run_cards)
        tombstones_out.extend(run_tombstones)

    # Sort runs chronologically
    runs_out.sort(key=lambda r: (r["epoch_year"], r["exact_date"], r["run_id"]))

    # Discover films (canonical + auto-discovered op_series & essay cuts)
    films_out: List[Dict[str, Any]] = []
    seen_films: set[Path] = set()

    for fspec in CANONICAL_FILMS:
        fp = (REPO_ROOT / fspec["rel_path"]).resolve()
        if fp.exists() and fp.is_file():
            seen_films.add(fp)
            rel_src = os.path.relpath(fp, OBSERVATORY_DIR.resolve()).replace(os.sep, "/")
            films_out.append({
                "id": fspec["id"],
                "title": fspec["title"],
                "category": fspec["category"],
                "run_id": fspec["run_id"],
                "scope": fspec.get("scope") or ("asian_hate" if fspec["run_id"] in ASIAN_HATE_RUN_IDS else "all"),
                "src": rel_src,
                "description": fspec["description"],
                "duration_sec": probe_video_duration(fp),
                "size_mb": round(fp.stat().st_size / (1024 * 1024), 2),
            })

    # Auto-discover any extra mountains_and_sea_build/films/op_series/*.mp4
    op_series_dir = REPO_ROOT / "mountains_and_sea_build" / "films" / "op_series"
    if op_series_dir.exists():
        for fp in sorted(op_series_dir.glob("*.mp4")):
            rfp = fp.resolve()
            if rfp not in seen_films and rfp.is_file():
                seen_films.add(rfp)
                rel_src = os.path.relpath(rfp, OBSERVATORY_DIR.resolve()).replace(os.sep, "/")
                stem = fp.stem
                is_ah = "asian_hate" in stem.lower() or "jacky" in stem.lower()
                m_op = re.match(r"op(\d+)", stem.lower())
                if is_ah:
                    title = "Asian Hate Bridge Twin · 2021 #StopAsianHate ↔ 2026 Jacky Liang"
                    cat = "Asian Hate Twin Film"
                    desc = "Same Brooklyn Bridge wooden promenade 5.7 years apart: reverse-direction comparative essay."
                elif m_op:
                    op_num = m_op.group(1)
                    pretty = stem[m_op.end():].replace("_", " ").strip().title()
                    title = f"SCION OP-{op_num} · {pretty}" if pretty else f"SCION OP-{op_num}"
                    cat = "SCION Operator Film"
                    desc = f"Animated SCION Operator Film ({stem})."
                else:
                    title = stem.replace("_", " ").title()
                    cat = "SCION Operator Film"
                    desc = f"SCION counter-archive film ({stem})."
                films_out.append({
                    "id": stem,
                    "title": title,
                    "category": cat,
                    "run_id": "ASIAN_HATE" if is_ah else "ALL",
                    "scope": "asian_hate" if is_ah else "all",
                    "src": rel_src,
                    "description": desc,
                    "duration_sec": probe_video_duration(rfp),
                    "size_mb": round(rfp.stat().st_size / (1024 * 1024), 2),
                })

    # Auto-discover additional runs/*/essay_cut*.mp4 or runs/*/*.mp4
    runs_dir = REPO_ROOT / "runs"
    if runs_dir.exists():
        for fp in sorted(runs_dir.glob("*/*.mp4")):
            rfp = fp.resolve()
            if rfp not in seen_films and rfp.is_file():
                seen_films.add(rfp)
                folder = fp.parent.name
                rel_src = os.path.relpath(rfp, OBSERVATORY_DIR.resolve()).replace(os.sep, "/")
                # Match run_id if canonical
                matched_run_id = folder
                for spec in CANONICAL_RUN_SPECS:
                    if folder in spec["rel_json"]:
                        matched_run_id = spec["run_id"]
                        break
                films_out.append({
                    "id": f"essay_{fp.stem}",
                    "title": f"{folder.replace('_', ' ').title()} · Essay Cut",
                    "category": "Protest Essay Film",
                    "run_id": matched_run_id,
                    "scope": "asian_hate" if matched_run_id in ASIAN_HATE_RUN_IDS else "all",
                    "src": rel_src,
                    "description": f"Counter-archive protest essay film for {folder}.",
                    "duration_sec": probe_video_duration(rfp),
                    "size_mb": round(rfp.stat().st_size / (1024 * 1024), 2),
                })

    # Global conservation assertion
    g_surv = sum(r["conservation"]["surviving_verified_signs"] for r in runs_out)
    g_tomb = sum(r["conservation"]["tombstone_lacunae_total"] for r in runs_out)
    g_total = sum(r["conservation"]["canonical_ingest_total"] for r in runs_out)
    assert g_surv + g_tomb == g_total, f"Global conservation failure: {g_surv} + {g_tomb} != {g_total}"
    assert g_surv == len(cards_out) and g_tomb == len(tombstones_out)

    g_ghosts = sum(1 for c in cards_out if c["is_ghost_sign"])
    g_bcast = sum(1 for c in cards_out if c["survived_to_broadcast_or_thumbnail"])
    g_ghost_pct = round(100.0 * g_ghosts / g_surv, 1) if g_surv else 0.0

    # Asian Hate Only (2021 + 2026 Bridge Twin) conservation
    ah_runs = [r for r in runs_out if r["run_id"] in ASIAN_HATE_RUN_IDS]
    ah_cards = [c for c in cards_out if c["run_id"] in ASIAN_HATE_RUN_IDS]
    ah_surv = sum(r["conservation"]["surviving_verified_signs"] for r in ah_runs)
    ah_tomb = sum(r["conservation"]["tombstone_lacunae_total"] for r in ah_runs)
    ah_total = sum(r["conservation"]["canonical_ingest_total"] for r in ah_runs)
    assert ah_surv + ah_tomb == ah_total, f"Asian Hate conservation failure: {ah_surv} + {ah_tomb} != {ah_total}"
    ah_ghosts = sum(1 for c in ah_cards if c["is_ghost_sign"])
    ah_bcast = sum(1 for c in ah_cards if c["survived_to_broadcast_or_thumbnail"])
    ah_ghost_pct = round(100.0 * ah_ghosts / ah_surv, 1) if ah_surv else 0.0

    bundle = {
        "schema_version": "SCION-OBSERVATORY-BUNDLE-2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "asian_hate_run_ids": sorted(ASIAN_HATE_RUN_IDS),
        "global_conservation": {
            "runs_loaded": len(runs_out),
            "canonical_ingest_total": g_total,
            "surviving_verified_signs": g_surv,
            "tombstone_lacunae_total": g_tomb,
            "conservation_identity_holds": True,
            "ghost_signs_total": g_ghosts,
            "broadcast_survivors_total": g_bcast,
            "overall_ghost_ratio_pct": g_ghost_pct,
        },
        "asian_hate_conservation": {
            "runs_loaded": len(ah_runs),
            "canonical_ingest_total": ah_total,
            "surviving_verified_signs": ah_surv,
            "tombstone_lacunae_total": ah_tomb,
            "conservation_identity_holds": True,
            "ghost_signs_total": ah_ghosts,
            "broadcast_survivors_total": ah_bcast,
            "overall_ghost_ratio_pct": ah_ghost_pct,
        },
        "route_landmarks": ROUTE_LANDMARKS,
        "tombstone_legend": TOMBSTONE_LEGEND,
        "runs": runs_out,
        "cards": cards_out,
        "tombstones": tombstones_out,
        "pairs": pairs_out,
        "films": films_out,
    }

    DATA_OUT_DIR.mkdir(parents=True, exist_ok=True)
    bundle_js = DATA_OUT_DIR / "observatory_bundle.js"
    with open(bundle_js, "w", encoding="utf-8") as f:
        f.write("// Auto-generated by build_observatory_bundle.py — DO NOT EDIT BY HAND\n")
        f.write("window.OBSERVATORY_DATA = ")
        json.dump(bundle, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    manifest_json = DATA_OUT_DIR / "observatory_manifest.json"
    with open(manifest_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "schema_version": bundle["schema_version"],
                "generated_at": bundle["generated_at"],
                "global_conservation": bundle["global_conservation"],
                "runs": runs_out,
                "pairs_count": len(pairs_out),
                "films": films_out,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"[SCION BUNDLER] Wrote {bundle_js} ({bundle_js.stat().st_size / 1024:.1f} KB)")
    print(
        f"[SCION BUNDLER] Runs: {len(runs_out)} | Conservation: "
        f"{g_surv} + {g_tomb} == {g_total} (100% HOLDS) | "
        f"Ghosts: {g_ghosts} ({g_ghost_pct}%) | Pairs: {len(pairs_out)} | Films: {len(films_out)}"
    )
    for r in runs_out:
        c = r["conservation"]
        print(
            f"  - {r['run_id']} ({r['short_label']}): "
            f"{c['surviving_verified_signs']} + {c['tombstone_lacunae_total']} == {c['canonical_ingest_total']} "
            f"| ghosts={r['farocki_seam']['ghost_signs']} | pairs={r['farocki_seam']['confirmed_pairs']}"
        )
    return bundle


if __name__ == "__main__":
    build_bundle()
