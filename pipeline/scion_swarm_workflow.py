"""
SCION — WHAT HELD UP: Multi-Agent Bilingual Paleography & Blind Independent Critique Workflow
Executed via `run_workflow` after GPU optical salvage completes.
"""
import json
from pathlib import Path

ROOT = Path("/Users/gaia/what held up")
RAW_GRAPH_PATH = ROOT / "archive" / "raw_salvage_graph.json"
OUT_VERIFIED_PATH = ROOT / "archive" / "scion_verified_counter_archive.json"

raw = json.loads(RAW_GRAPH_PATH.read_text())
cards = raw["cards"]
log(f"Loaded {len(cards)} salvaged candidate SignCards from raw_salvage_graph.json")

# Select cards to read: all thumbnail cards, all cross-camera cluster members,
# and representative + distinct tracklet cards across all 5 cameras.
# Batch into groups of 8 cards per parallel Bilingual Paleography Agent.
BATCH_SIZE = 12
batches = [cards[i:i + BATCH_SIZE] for i in range(0, len(cards), BATCH_SIZE)]
log(f"Dispatching {len(batches)} parallel Bilingual Semiotic & Substrate Paleography agents...")

PALEO_SCHEMA = {
    "type": "object",
    "properties": {
        "readings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "card_id": {"type": "string"},
                    "artifact_kind": {
                        "type": "string",
                        "enum": [
                            "protest_placard",
                            "memorial_portrait_poster",
                            "march_banner",
                            "calligraphy_placard",
                            "flag_only",
                            "news_chyron_overlay",
                            "street_infrastructure_sign",
                            "false_positive"
                        ]
                    },
                    "is_valid_rally_sign": {"type": "boolean"},
                    "verbatim_text": {"type": "string"},
                    "english_translation": {"type": "string"},
                    "language_mode": {
                        "type": "string",
                        "enum": ["en", "zh", "bilingual", "nonverbal_iconic"]
                    },
                    "peircean_symbol": {"type": "string"},
                    "peircean_icon": {"type": "string"},
                    "substrate_material": {
                        "type": "string",
                        "enum": [
                            "corrugated_cardboard",
                            "produce_shipping_box",
                            "hand_torn_cardboard",
                            "foamcore_posterboard",
                            "red_or_white_calligraphy_paper",
                            "cloth_or_vinyl_banner",
                            "preprinted_coalition_stock",
                            "printed_photo_sheet",
                            "digital_chyron_or_non_sign"
                        ]
                    },
                    "is_handmade": {"type": "boolean"},
                    "barthes_register": {
                        "type": "string",
                        "enum": ["punctum_handmade_grief", "studium_organized_slogan", "shock_totem", "non_sign"]
                    },
                    "live_bystander_face_leak": {"type": "boolean"}
                },
                "required": [
                    "card_id", "artifact_kind", "is_valid_rally_sign",
                    "verbatim_text", "english_translation", "language_mode",
                    "peircean_symbol", "peircean_icon", "substrate_material",
                    "is_handmade", "barthes_register", "live_bystander_face_leak"
                ]
            }
        }
    },
    "required": ["readings"]
}

phase("Phase 1: Parallel Bilingual Semiotic & Substrate Paleography")

def make_paleo_prompt(batch_idx, batch_cards):
    lines = [
        f"Bilingual Semiotic & Substrate Paleography Agent (Batch {batch_idx + 1}/{len(batches)})",
        "You are reading optical-salvage SignCard WebP images extracted from the December 5, 2026 Brooklyn Bridge march for slain Brooklyn Cantonese chef Jie Cai 'Jacky' Liang (梁杰财 / 梁杰才).",
        "Use `read_file` to inspect EVERY WebP image listed below (do NOT run shell commands; simply read the images directly with read_file).",
        "",
        "CRITICAL FOREGROUND RULES:",
        "1. Distinguish genuine physical protest signs/placards/banners/memorial posters held in the rally (`is_valid_rally_sign: true`) from TV broadcast lower-third digital chyrons (`news_chyron_overlay`), NYC traffic/bridge plaques (`street_infrastructure_sign`), pure flags with zero placard/text (`flag_only`), or blurry non-sign crops (`false_positive`) -> all of those must set `is_valid_rally_sign: false`.",
        "2. Transcribe `verbatim_text` EXACTLY as written in English and/or Chinese characters (e.g. 梁杰财, Justice for Jacky, etc.). Preserve line breaks with ` / `. Do NOT invent occluded words; mark illegible parts `[?]`.",
        "3. `live_bystander_face_leak`: Set `true` ONLY if an identifiable LIVE 3D marcher/bystander's face leaked into the cropped card. A 2D printed portrait photo of Jacky Liang or a public victim printed ON the poster itself is intentional iconic speech (`memorial_portrait_poster`), NOT a bystander leak (`live_bystander_face_leak: false`).",
        "4. Classify physical `substrate_material`, `is_handmade`, Peircean `peircean_symbol` (claim) and `peircean_icon` (visual motif), and `barthes_register`.",
        "",
        "CARDS TO INSPECT WITH `read_file`:"
    ]
    for c in batch_cards:
        abs_p = str(ROOT / c["card_path"])
        t_lbl = "THUMBNAIL" if c["is_thumbnail"] else f"t={c['peak_sec']}s"
        src_desc = f"{c['video_id']} ({t_lbl})"
        lines.append(f"- card_id=`{c['card_id']}` | source={src_desc} | path=`{abs_p}`")
    lines.append("\nInspect every image with `read_file` and return your structured JSON via `finish`.")
    return "\n".join(lines)

batch_results = await parallel(
    list(enumerate(batches)),
    lambda item: agent(
        make_paleo_prompt(item[0], item[1]),
        schema=PALEO_SCHEMA,
        role=f"Paleography Batch {item[0] + 1}/{len(batches)}",
        model="flash",
    )
)

readings_by_id = {}
for br in batch_results:
    for r in br["readings"]:
        readings_by_id[r["card_id"]] = r

log(f"Completed paleography across {len(readings_by_id)} cards. Valid rally signs: "
    f"{sum(1 for r in readings_by_id.values() if r.get('is_valid_rally_sign'))}")

# Merge readings into cards
for c in cards:
    r = readings_by_id.get(c["card_id"], {})
    c["paleography"] = r

# Prepare candidate cross-camera pairs (both SIFT physical_edges and high-CLIP/text cross-camera pairs)
valid_cards = [c for c in cards if c.get("paleography", {}).get("is_valid_rally_sign")]
valid_ids = {c["card_id"] for c in valid_cards}
card_lookup = {c["card_id"]: c for c in cards}

candidate_cross_pairs = []
seen_pairs = set()

# 1) All cross-camera physical RANSAC edges between valid rally signs
for e in raw.get("physical_edges", []):
    a, b = e["card_a"], e["card_b"]
    if a in valid_ids and b in valid_ids and (e["cross_camera"] or e["is_thumb_a"] != e["is_thumb_b"]):
        key = tuple(sorted([a, b]))
        if key not in seen_pairs:
            seen_pairs.add(key)
            candidate_cross_pairs.append({
                "pair_id": f"PAIR_{len(candidate_cross_pairs)+1:03d}",
                "card_a": a,
                "card_b": b,
                "source_type": "SIFT_RANSAC_PROPOSAL",
                "ransac_inliers": e["ransac_inliers"],
                "clip_cosine": e["clip_cosine"],
            })

# 2) Top cross-camera template edges + high text-overlap pairs across distinct videos
for e in sorted(raw.get("template_edges", []), key=lambda x: -x["clip_cosine"]):
    a, b = e["card_a"], e["card_b"]
    if a in valid_ids and b in valid_ids and (e["cross_camera"] or card_lookup[a]["is_thumbnail"] != card_lookup[b]["is_thumbnail"]):
        key = tuple(sorted([a, b]))
        if key not in seen_pairs and len(candidate_cross_pairs) < 28:
            seen_pairs.add(key)
            candidate_cross_pairs.append({
                "pair_id": f"PAIR_{len(candidate_cross_pairs)+1:03d}",
                "card_a": a,
                "card_b": b,
                "source_type": "CLIP_SEMANTIC_PROPOSAL",
                "ransac_inliers": e["ransac_inliers"],
                "clip_cosine": e["clip_cosine"],
            })

# 3) Exact normalized text match across different cameras not caught by visual threshold
import re
def norm_txt(s):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())

for i in range(len(valid_cards)):
    for j in range(i + 1, len(valid_cards)):
        ca, cb = valid_cards[i], valid_cards[j]
        if ca["video_id"] == cb["video_id"] and ca["is_thumbnail"] == cb["is_thumbnail"]:
            continue
        ta = norm_txt(ca["paleography"].get("verbatim_text", ""))
        tb = norm_txt(cb["paleography"].get("verbatim_text", ""))
        if len(ta) >= 5 and len(tb) >= 5 and (ta == tb or (len(ta) >= 8 and ta in tb) or (len(tb) >= 8 and tb in ta)):
            key = tuple(sorted([ca["card_id"], cb["card_id"]]))
            if key not in seen_pairs and len(candidate_cross_pairs) < 36:
                seen_pairs.add(key)
                candidate_cross_pairs.append({
                    "pair_id": f"PAIR_{len(candidate_cross_pairs)+1:03d}",
                    "card_a": ca["card_id"],
                    "card_b": cb["card_id"],
                    "source_type": "TEXT_CROSS_CAMERA_PROPOSAL",
                    "ransac_inliers": 0,
                    "clip_cosine": 0.0,
                })

log(f"Prepared {len(candidate_cross_pairs)} cross-camera / street-to-thumbnail candidate pairs for Blind Forensic Critique")

phase("Phase 2: Independent Blind Critique (Civil-Contract, Forensic Triangulation, & Farocki Seam)")

# Critic 1: Civil-Contract Privacy & Bilingual Fidelity Critic
flagged_privacy_cards = [
    c for c in valid_cards
    if c["paleography"].get("live_bystander_face_leak")
    or c.get("printed_portrait_flag")
    or c.get("residual_face_detections_on_card", 0) > 0
]
bilingual_sample = [c for c in valid_cards if c["paleography"].get("language_mode") in ("zh", "bilingual")][:14]
audit_sample_map = {c["card_id"]: c for c in (flagged_privacy_cards + bilingual_sample + valid_cards[:10])}
audit_sample = list(audit_sample_map.values())[:24]

CRITIC_PRIVACY_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["BAR_MET", "BAR_FAILED"]},
        "quarantine_card_ids": {"type": "array", "items": {"type": "string"}},
        "needs_remask_card_ids": {"type": "array", "items": {"type": "string"}},
        "transcription_fixes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "card_id": {"type": "string"},
                    "corrected_verbatim_text": {"type": "string"},
                    "corrected_english_translation": {"type": "string"},
                    "reason": {"type": "string"}
                },
                "required": ["card_id", "corrected_verbatim_text", "corrected_english_translation", "reason"]
            }
        },
        "primary_gap": {"type": "string"},
        "evidence_summary": {"type": "string"}
    },
    "required": ["verdict", "quarantine_card_ids", "needs_remask_card_ids", "transcription_fixes", "primary_gap", "evidence_summary"]
}

privacy_prompt_lines = [
    "INDEPENDENT CRITIC 1 — CIVIL-CONTRACT PRIVACY & BILINGUAL PALEOGRAPHY CRITIC",
    "You are an independent fresh-context critic enforcing Section 5, 6, and 11 of SCION.md (Ariella Azoulay's Civil Contract of Photography + Verbatim Bilingual Fidelity).",
    "Inspect each candidate SignCard WebP below using `read_file`.",
    "1. Any card exposing an identifiable LIVE 3D marcher/bystander face (NOT a printed 2D portrait photo of Jacky Liang printed on a memorial poster) MUST be placed in `needs_remask_card_ids` (if partial edge overlap) or `quarantine_card_ids` (if predominantly a person/crowd or non-sign).",
    "2. Audit the proposed verbatim Chinese/English text against the actual pixels in the WebP. Record any misread Chinese characters or normalized phrases in `transcription_fixes`.",
    "3. Set `verdict` to `BAR_FAILED` if ANY live bystander face leaked or major OCR error exists so automated repair executes before publication.",
    "",
    "CANDIDATE SIGNCARDS TO AUDIT:"
]
for c in audit_sample:
    p = c["paleography"]
    privacy_prompt_lines.append(
        f"- `{c['card_id']}` | path=`{ROOT / c['card_path']}` | proposed_text={json.dumps(p.get('verbatim_text',''), ensure_ascii=False)} "
        f"| translation={json.dumps(p.get('english_translation',''), ensure_ascii=False)} | flag_leak={p.get('live_bystander_face_leak')}"
    )

# Critic 2: Forensic Geometric & Cross-Camera Re-ID Critic
CRITIC_FORENSIC_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["BAR_MET", "BAR_FAILED"]},
        "verified_pairs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "pair_id": {"type": "string"},
                    "card_a": {"type": "string"},
                    "card_b": {"type": "string"},
                    "classification": {
                        "type": "string",
                        "enum": [
                            "CONFIRMED_PHYSICAL_INSTANCE",
                            "CONFIRMED_PRINTED_TEMPLATE",
                            "REJECTED_FALSE_MATCH"
                        ]
                    },
                    "forensic_evidence": {"type": "string"}
                },
                "required": ["pair_id", "card_a", "card_b", "classification", "forensic_evidence"]
            }
        },
        "primary_gap": {"type": "string"}
    },
    "required": ["verdict", "verified_pairs", "primary_gap"]
}

forensic_prompt_lines = [
    "INDEPENDENT CRITIC 2 — FORENSIC CROSS-CAMERA TRIANGULATION CRITIC",
    "You are an independent forensic critic enforcing Section 7 & 11 of SCION.md.",
    "Use `read_file` to visually inspect BOTH `card_a` and `card_b` for every proposed cross-camera / street-to-thumbnail pair below.",
    "Classify each pair strictly into one of three verdicts:",
    "- `CONFIRMED_PHYSICAL_INSTANCE`: Exact same physical object captured across two cameras or street-to-thumbnail—proven by identical handwritten marker stroke kerning, unique cardboard tear/crease geometry, unique hand-lettered spacing, or identical physical banner held at the same position.",
    "- `CONFIRMED_PRINTED_TEMPLATE`: Two printed copies (or uncertain whether same copy vs second copy) of an identical mass-printed organizer placard or graphic template sharing layout/slogan.",
    "- `REJECTED_FALSE_MATCH`: Different signs or unrelated objects.",
    "",
    "PAIRS TO INSPECT WITH `read_file`:"
]
for pr in candidate_cross_pairs[:20]:
    ca, cb = card_lookup[pr["card_a"]], card_lookup[pr["card_b"]]
    ta_lbl = "THUMB" if ca["is_thumbnail"] else f"t={ca['peak_sec']}s"
    tb_lbl = "THUMB" if cb["is_thumbnail"] else f"t={cb['peak_sec']}s"
    txt_a = json.dumps(ca["paleography"].get("verbatim_text", ""), ensure_ascii=False)
    txt_b = json.dumps(cb["paleography"].get("verbatim_text", ""), ensure_ascii=False)
    forensic_prompt_lines.append(
        f"- `{pr['pair_id']}` ({pr['source_type']}, RANSAC={pr['ransac_inliers']}, CLIP={pr['clip_cosine']}):\n"
        f"    A: `{ca['card_id']}` [{ca['video_id']} {ta_lbl}] path=`{ROOT / ca['card_path']}` text={txt_a}\n"
        f"    B: `{cb['card_id']}` [{cb['video_id']} {tb_lbl}] path=`{ROOT / cb['card_path']}` text={txt_b}"
    )

# Run both Independent Critics in parallel!
privacy_verdict, forensic_verdict = await parallel(
    [
        ("Civil-Contract & Bilingual Critic", "\n".join(privacy_prompt_lines), CRITIC_PRIVACY_SCHEMA),
        ("Forensic Cross-Camera Critic", "\n".join(forensic_prompt_lines), CRITIC_FORENSIC_SCHEMA),
    ],
    lambda item: agent(item[1], schema=item[2], role=item[0], model="inherit")
)

log(f"Critic 1 (Privacy/Bilingual) verdict: {privacy_verdict['verdict']} | quarantines={len(privacy_verdict['quarantine_card_ids'])} | fixes={len(privacy_verdict['transcription_fixes'])}")
log(f"Critic 2 (Forensic Triangulation) verdict: {forensic_verdict['verdict']} | pairs audited={len(forensic_verdict['verified_pairs'])}")

out_payload = {
    "raw_summary": {
        "total_candidate_cards": len(cards),
        "valid_rally_signs_initial": len(valid_cards),
    },
    "cards": cards,
    "candidate_cross_pairs": candidate_cross_pairs,
    "critic_privacy_bilingual": privacy_verdict,
    "critic_forensic_triangulation": forensic_verdict,
}
OUT_VERIFIED_PATH.write_text(json.dumps(out_payload, ensure_ascii=False, indent=2))
print(f"Saved verified SCION swarm output to {OUT_VERIFIED_PATH}")
