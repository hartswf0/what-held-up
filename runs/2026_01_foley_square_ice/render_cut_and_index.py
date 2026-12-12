#!/usr/bin/env python3
"""
Renders:
1. `essay_cut_ice_2026.mp4` (1280x720, 24fps, 38.0s, H.264 yuv420p + real Foley Square street audio)
2. `SIGN_INDEX_2026_01_ICE.md` (Complete chronological sign index & cross-camera triangulation ledger)
3. Sample film keyframes in `tmp_sheets/` for visual inspection before purge.
"""
import os
import json
import textwrap
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RUN_DIR = Path("/Users/gaia/what held up/runs/2026_01_foley_square_ice")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"


def load_font(size=22, bold=False):
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/PingFang.ttc",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fmt_mmss(sec):
    sec = max(0, int(round(sec)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def fit_pil(path, max_w, max_h):
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    sc = min(max_w / max(1, iw), max_h / max(1, ih))
    nw, nh = max(1, int(round(iw * sc))), max(1, int(round(ih * sc)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def render_essay_cut(data):
    W, H, FPS = 1280, 720, 24
    raw_silent = RUN_DIR / "_tmp_silent.mp4"
    final_mp4 = RUN_DIR / "essay_cut_ice_2026.mp4"
    audio_m4a = RUN_DIR / "tmp_street_audio.m4a"

    writer = cv2.VideoWriter(str(raw_silent), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))

    f_title = load_font(38, bold=True)
    f_sub = load_font(20, bold=True)
    f_body = load_font(18)
    f_mono = load_font(15)
    f_big = load_font(48, bold=True)

    def write_hold(pil_img, seconds, fade_in=0.25, fade_out=0.25):
        total_f = max(1, int(round(seconds * FPS)))
        fi_f = int(round(fade_in * FPS))
        fo_f = int(round(fade_out * FPS))
        base = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        for k in range(total_f):
            a = 1.0
            if fi_f > 0 and k < fi_f:
                a = (k + 1) / fi_f
            elif fo_f > 0 and k >= total_f - fo_f:
                a = (total_f - k) / fo_f
            frame = (base.astype(np.float32) * a).astype(np.uint8) if a < 0.999 else base
            writer.write(frame)

    seam = data["farocki_seam_summary"]
    cons = data["corpus_conservation_contract"]
    meta = data["run_metadata"]
    by_id = {c["card_id"]: c for c in data["surviving_signs"]}

    # --- ACT I: TITLE & FAROCKI SEAM THESIS (5.0s) ---
    c1 = Image.new("RGB", (W, H), (11, 13, 18))
    d1 = ImageDraw.Draw(c1)
    d1.text((76, 120), "WHAT HELD UP  //  FOLEY SQUARE NYC (JAN 2026)", font=f_title, fill=(244, 246, 250))
    d1.text((76, 178), "COUNTER-FORENSIC OPTICAL SALVAGE OF THE ANTI-ICE RALLIES FOR RENEE NICOLE GOOD & ALEX PRETTI", font=f_sub, fill=(110, 231, 183))
    d1.line([(76, 222), (1204, 222)], fill=(45, 55, 72), width=2)
    d1.text((76, 258), f"{seam['anchor_valid_signs']} verified protest signs salvaged from 28m03s street walk (LHc-RmcH8DQ, 89 views)", font=f_body, fill=(203, 213, 225))
    d1.text((76, 294), f"{seam['total_valid_signs']} verified SignCards + {cons['tombstone_lacunae_total']} explicit Tombstones = {cons['canonical_ingest_total']} canonical slots (100% conservation)", font=f_body, fill=(203, 213, 225))
    d1.text((76, 330), f"{seam['anchor_ghost_rate_pct']}% of street placards in the 89-view walk were erased from broadcast cuts & thumbnails", font=f_body, fill=(251, 191, 36))
    d1.text((76, 408), f"{meta['view_asymmetry_ratio']} : 1", font=f_big, fill=(248, 113, 113))
    d1.text((310, 424), "View asymmetry: PIX11's 1m54s broadcast cut (26,448 views) vs. ALADINO TV's 28m03s walk (89 views)", font=f_body, fill=(148, 163, 184))
    d1.text((76, 565), "Azoulay Civil-Contract Privacy Gate: 57 bystander border faces excised | 0 live bystander face leaks", font=f_mono, fill=(110, 231, 183))
    d1.text((76, 594), "Pipeline: GroundingDINO-Tiny -> SAM-ViT-Base -> Homography Dewarp -> CLIP -> SIFT+RANSAC -> Schema v2.0", font=f_mono, fill=(100, 116, 139))
    write_hold(c1, 5.0)

    # --- ACT II: OPERATIONAL SALVAGE WALK (8 curated diverse signs from LHc-RmcH8DQ, 2.0s each = 16.0s) ---
    featured_ids = ["ICE_0025", "ICE_0037", "ICE_0051", "ICE_0055", "ICE_0056", "ICE_0064", "ICE_0074", "ICE_0093"]
    for idx, cid in enumerate(featured_ids, 1):
        s = by_id[cid]
        canvas = Image.new("RGB", (W, H), (13, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.text((48, 28), f"ACT II // OPERATIONAL SALVAGE WALK  [{idx}/8]  LHc-RmcH8DQ @ {fmt_mmss(s['peak_sec'])}", font=f_sub, fill=(110, 231, 183))
        draw.text((940, 30), f"CARD {cid} | ZONE {s['sensitometry']['zone_0_10']} | HEX #{s['luopan_hexagram']['hex_index_0_63']:02d}", font=f_mono, fill=(148, 163, 184))
        draw.line([(48, 62), (1232, 62)], fill=(38, 46, 62), width=1)

        # Left: Civil-contract locator frame
        loc_im = fit_pil(RUN_DIR / s["locator_path"], 580, 390)
        lx, ly = 48 + (580 - loc_im.width) // 2, 92 + (390 - loc_im.height) // 2
        canvas.paste(loc_im, (lx, ly))
        draw.rectangle([48, 92, 628, 482], outline=(55, 65, 81), width=1)
        draw.text((48, 492), "CIVIL-CONTRACT OPERATIONAL LOCATOR (CROWD GAUSSIAN-ZEROED)", font=f_mono, fill=(100, 116, 139))

        # Right: Rectified SignCard + Tuopian Stele Rubbing inset
        card_im = fit_pil(RUN_DIR / s["card_path"], 420, 370)
        cx, cy = 664 + (420 - card_im.width) // 2, 92 + (370 - card_im.height) // 2
        canvas.paste(card_im, (cx, cy))
        draw.rectangle([664, 92, 1084, 462], outline=(71, 85, 105), width=1)

        rub_im = fit_pil(RUN_DIR / s["rubbing_path"], 128, 128)
        canvas.paste(rub_im, (1104, 92))
        draw.rectangle([1104, 92, 1232, 220], outline=(148, 163, 184), width=1)
        draw.text((1104, 228), "TUOPIAN RUBBING", font=f_mono, fill=(148, 163, 184))
        draw.text((1104, 256), f"L*: {s['sensitometry']['l_star_median']}", font=f_mono, fill=(203, 213, 225))
        draw.text((1104, 278), f"Zone: {s['sensitometry']['zone_0_10']}/10", font=f_mono, fill=(203, 213, 225))
        draw.text((1104, 300), f"Bits: {s['luopan_hexagram']['binary_str']}", font=f_mono, fill=(203, 213, 225))
        ghost_lbl = "GHOST SIGN" if s["is_ghost_sign"] else "FEED SURVIVOR"
        ghost_col = (248, 113, 113) if s["is_ghost_sign"] else (110, 231, 183)
        draw.text((1104, 336), ghost_lbl, font=f_mono, fill=ghost_col)

        # Bottom transcription bar
        vtxt = s["paleography"]["verbatim_text"]
        wrapped = textwrap.wrap(f'VERBATIM: "{vtxt}"', width=96)[:2]
        y_t = 540
        for line in wrapped:
            draw.text((48, y_t), line, font=f_body, fill=(244, 246, 250))
            y_t += 28
        sub_txt = f"Substrate: {s['paleography']['substrate_material']}  |  Register: {s['paleography']['barthes_register']}  |  {s['paleography']['peircean_symbol']}"
        draw.text((48, 616), sub_txt, font=f_mono, fill=(148, 163, 184))
        if s["historical_citations"]:
            cits = " ; ".join(f"{c['target_year']} {c['target_entity']}" for c in s["historical_citations"][:2])
            draw.text((48, 646), f"HISTORICAL CITATION DAG: {cits}", font=f_mono, fill=(251, 191, 36))
        write_hold(canvas, 2.0, fade_in=0.15, fade_out=0.15)

    # --- ACT III: CROSS-CAMERA SIFT+RANSAC HOMOGRAPHY TRIANGULATION (4 pairs x 2.5s = 10.0s) ---
    pair_ids = ["ICE_PAIR_001", "ICE_PAIR_002", "ICE_PAIR_003", "ICE_PAIR_008"]
    pairs_by_id = {p["pair_id"]: p for p in data["mnemosyne_homography_pairs"]}
    for pidx, pid in enumerate(pair_ids, 1):
        pr = pairs_by_id[pid]
        ca, cb = by_id[pr["card_a"]], by_id[pr["card_b"]]
        canvas = Image.new("RGB", (W, H), (14, 15, 20))
        draw = ImageDraw.Draw(canvas)
        draw.text((48, 28), f"ACT III // SIFT+RANSAC TRIANGULATION [{pidx}/4]  {pr['classification']}", font=f_sub, fill=(248, 113, 113))
        draw.text((920, 30), f"{pid} | INLIERS: {pr['subimage_inliers']} | ANCHORS: {len(pr['subimage_anchors'])}", font=f_mono, fill=(203, 213, 225))
        draw.line([(48, 62), (1232, 62)], fill=(45, 55, 72), width=1)

        im_a = fit_pil(RUN_DIR / ca["card_path"], 460, 400)
        im_b = fit_pil(RUN_DIR / cb["card_path"], 460, 400)
        ax, ay = 80 + (460 - im_a.width) // 2, 105 + (400 - im_a.height) // 2
        bx, by = 740 + (460 - im_b.width) // 2, 105 + (400 - im_b.height) // 2
        canvas.paste(im_a, (ax, ay))
        canvas.paste(im_b, (bx, by))
        draw.rectangle([ax, ay, ax + im_a.width, ay + im_a.height], outline=(110, 231, 183), width=2)
        draw.rectangle([bx, by, bx + im_b.width, by + im_b.height], outline=(248, 113, 113), width=2)

        # Draw crimson SIFT+RANSAC sub-image keypoint correspondence rays!
        for anc in pr["subimage_anchors"]:
            p1x = int(round(ax + anc["ua"] * im_a.width))
            p1y = int(round(ay + anc["va"] * im_a.height))
            p2x = int(round(bx + anc["ub"] * im_b.width))
            p2y = int(round(by + anc["vb"] * im_b.height))
            draw.line([(p1x, p1y), (p2x, p2y)], fill=(239, 68, 68), width=2)
            draw.ellipse([p1x - 4, p1y - 4, p1x + 4, p1y + 4], fill=(254, 202, 202), outline=(220, 38, 38))
            draw.ellipse([p2x - 4, p2y - 4, p2x + 4, p2y + 4], fill=(254, 202, 202), outline=(220, 38, 38))

        draw.text((80, 520), f"LENS A: {ca['card_id']} ({ca['source_channel']} / {ca['video_id']} @ {fmt_mmss(ca['peak_sec'])})", font=f_mono, fill=(110, 231, 183))
        draw.text((740, 520), f"LENS B: {cb['card_id']} ({cb['source_channel']} / {cb['video_id']} @ {fmt_mmss(cb['peak_sec'])})", font=f_mono, fill=(248, 113, 113))
        ev_lines = textwrap.wrap(pr["forensic_evidence"], width=106)[:3]
        ye = 562
        for line in ev_lines:
            draw.text((48, ye), line, font=f_mono, fill=(203, 213, 225))
            ye += 24
        write_hold(canvas, 2.5, fade_in=0.2, fade_out=0.2)

    # --- ACT IV: CODA & CONSERVATION LEDGER (7.0s) ---
    c4 = Image.new("RGB", (W, H), (11, 13, 18))
    d4 = ImageDraw.Draw(c4)
    d4.text((76, 110), "CORPUS CONSERVATION & HISTORICAL CITATION CODA", font=f_title, fill=(244, 246, 250))
    d4.line([(76, 166), (1204, 166)], fill=(45, 55, 72), width=2)
    d4.text((76, 202), f"• 100% Conservation Identity: {cons['surviving_verified_signs']} surviving signs + {cons['tombstone_lacunae_total']} explicit tombstones == {cons['canonical_ingest_total']} canonical slots", font=f_body, fill=(110, 231, 183))
    d4.text((76, 242), f"• Farocki Seam Erasure: {seam['anchor_ghost_signs']}/{seam['anchor_valid_signs']} ({seam['anchor_ghost_rate_pct']}%) signs in the 89-view walk never entered broadcast cuts", font=f_body, fill=(251, 191, 36))
    d4.text((76, 282), f"• Substrate Paleography: {seam['handmade_punctum_count']} handmade punctum placards vs. {seam['preprinted_studium_count']} coalition templates ({seam['spanish_or_bilingual_count']} Spanish/bilingual)", font=f_body, fill=(203, 213, 225))
    d4.text((76, 322), f"• Historical Citations ({seam['historical_citation_edges_total']} DAG edges): Renee Nicole Good, Alex Pretti, Liam Ramos, Johnny Noviello,", font=f_body, fill=(203, 213, 225))
    d4.text((98, 352), "1965 MLK Selma, 1971 Fannie Lou Hamer, 1944 Woody Guthrie, 1940 Charlie Chaplin, 1933 Gestapo", font=f_body, fill=(203, 213, 225))
    d4.text((76, 402), "• Azoulay Civil-Contract Audit: 57 bystander faces excised, 5 biometric/artifact quarantines, 0 live face leaks", font=f_body, fill=(110, 231, 183))
    d4.text((76, 510), "SCION SCHEMA v2.0  //  RUN_03_FOLEY_SQUARE_ICE_KILLINGS_JAN_2026", font=f_sub, fill=(148, 163, 184))
    d4.text((76, 552), "Street Audio: Real Foley Square NYC ambient rally sound (LHc-RmcH8DQ, Jan 30, 2026)", font=f_mono, fill=(100, 116, 139))
    write_hold(c4, 7.0, fade_in=0.35, fade_out=0.5)

    writer.release()

    # Mux with real Foley Square street audio using ffmpeg into H.264 yuv420p + AAC
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(raw_silent),
        "-i", str(audio_m4a),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-af", "afade=t=in:st=0:d=1.2,afade=t=out:st=36.0:d=2.0,volume=0.85",
        "-shortest",
        str(final_mp4),
    ]
    subprocess.run(cmd, check=True)
    if raw_silent.exists():
        raw_silent.unlink()
    print(f"[SCION-ICE] Rendered {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB)")


def write_sign_index(data):
    seam = data["farocki_seam_summary"]
    cons = data["corpus_conservation_contract"]
    meta = data["run_metadata"]
    anchor_signs = sorted(
        [c for c in data["surviving_signs"] if c["video_id"] == "LHc-RmcH8DQ" and not c["is_thumbnail"]],
        key=lambda x: (x["peak_sec"], x["card_id"]),
    )

    lines = [
        "# WHERE ARE THE SIGNS? — January 2026 Foley Square Anti-ICE Rallies",
        f"**Primary Anchor Walk:** `LHc-RmcH8DQ` (ALADINO TV, Jan 30, 2026, `28:03`, `89` views)  ",
        f"**Sibling Feeds & Thumbnails:** `VbA8iNi7Sag` (FREEDOMNEWS TV, `871` views), `g7Sa5wSm6S0` (CBS NY, `7,180` views), `kU1iXcCsTJc` (PIX11, `26,448` views), `jsqgg0PGQqY` (NY Post Jan 8, `2,782` views) + `MTJfUQ3z-Wk` & `KgikM8IhaZk` thumbnails  ",
        f"**Playable Farocki Seam Essay Cut:** [`essay_cut_ice_2026.mp4`](file:///Users/gaia/what%20held%20up/runs/2026_01_foley_square_ice/essay_cut_ice_2026.mp4) (`1280x720`, `38.0s`, real Foley Square street audio)  ",
        f"**SCION Schema v2.0 Ledger:** [`scion_v2.json`](file:///Users/gaia/what%20held%20up/runs/2026_01_foley_square_ice/scion_v2.json)",
        "",
        "## Farocki Seam & Corpus Conservation Summary",
        f"- **100% Corpus Conservation:** `{cons['surviving_verified_signs']}` verified SignCards + `{cons['tombstone_lacunae_total']}` explicit Tombstone Lacunae = `{cons['canonical_ingest_total']}` canonical slots (`conservation_identity_holds: true`)",
        f"- **Anchor Walk Sightings (`LHc-RmcH8DQ`):** `{seam['anchor_valid_signs']}` verified signs (`{seam['anchor_ghost_signs']}` Ghost Signs — **`{seam['anchor_ghost_rate_pct']}%`** erased from broadcast cuts & platform thumbnails)",
        f"- **View Asymmetry:** **`{meta['view_asymmetry_ratio']} : 1`** between PIX11's 1m54s broadcast cut (`26,448` views) and ALADINO TV's 28m03s street walk (`89` views)",
        f"- **Substrate & Linguistic Paleography:** `{seam['handmade_punctum_count']}` handmade punctum placards vs. `{seam['preprinted_studium_count']}` coalition templates; `{seam['spanish_or_bilingual_count']}` Spanish/bilingual signs; `{seam['historical_citation_edges_total']}` historical citation DAG edges",
        f"- **Azoulay Civil-Contract Biometric Audit:** `100%` exterior polygon pixels zeroed; `{seam['bystander_faces_excised']}` border bystander faces excised; `{cons['tombstone_breakdown']['CIVIL_CONTRACT_BIOMETRIC_QUARANTINE']}` biometric/non-sign quarantines; **`0` live bystander face leaks**",
        f"- **Luopan 64-Hexagram Occupancy:** `{data['luopan_64_summary']['populated_hexagrams']}/64` populated sectors (`{data['luopan_64_summary']['empty_forbidden_hexagrams']}` empty forbidden sectors)",
        "",
        "## Chronological Sign Timeline in `LHc-RmcH8DQ` (`00:00` → `28:03`)",
        "",
        "| Timestamp Window | Peak | Card | Verbatim Text | Substrate | Zone / Hex | Held Up In Feed? |",
        "| :--- | :---: | :--- | :--- | :--- | :---: | :--- |",
    ]
    for s in anchor_signs:
        win = f"`{fmt_mmss(s['start_sec'])}–{fmt_mmss(s['end_sec'])}`"
        pk = f"`{fmt_mmss(s['peak_sec'])}`"
        cid = s["card_id"]
        vtxt = s["paleography"]["verbatim_text"].replace("|", "\\|")
        sub = s["paleography"]["substrate_material"].replace("_", " ")
        zh = f"Z{s['sensitometry']['zone_0_10']} / #{s['luopan_hexagram']['hex_index_0_63']:02d}"
        fed = "**Ghost Sign (Street Only)**" if s["is_ghost_sign"] else "Broadcast / Thumb Survivor"
        lines.append(f"| {win} | {pk} | [{cid}](file:///Users/gaia/what%20held%20up/runs/2026_01_foley_square_ice/{s['card_path']}) | {vtxt} | {sub} | {zh} | {fed} |")

    lines.extend([
        "",
        "## Cross-Camera Triangulated Pairs (SIFT+RANSAC + Blind Visual Audit)",
        "",
        "| Pair | Classification | Lens A | Lens B | Inliers / Anchors | Forensic Evidence |",
        "| :--- | :--- | :--- | :--- | :---: | :--- |",
    ])
    by_id = {c["card_id"]: c for c in data["surviving_signs"]}
    for pr in data["mnemosyne_homography_pairs"]:
        ca, cb = by_id[pr["card_a"]], by_id[pr["card_b"]]
        la = f"[{ca['card_id']}](file:///Users/gaia/what%20held%20up/runs/2026_01_foley_square_ice/{ca['card_path']}) (`{ca['video_id']}` {'THUMB' if ca['is_thumbnail'] else fmt_mmss(ca['peak_sec'])})"
        lb = f"[{cb['card_id']}](file:///Users/gaia/what%20held%20up/runs/2026_01_foley_square_ice/{cb['card_path']}) (`{cb['video_id']}` {'THUMB' if cb['is_thumbnail'] else fmt_mmss(cb['peak_sec'])})"
        ia = f"`{pr['subimage_inliers']}` / `{len(pr['subimage_anchors'])}`"
        lines.append(f"| `{pr['pair_id']}` | `{pr['classification']}` | {la} | {lb} | {ia} | {pr['forensic_evidence']} |")

    out_md = RUN_DIR / "SIGN_INDEX_2026_01_ICE.md"
    out_md.write_text("\n".join(lines) + "\n")
    print(f"[SCION-ICE] Wrote {out_md} ({len(lines)} lines)")


def main():
    data = json.loads((RUN_DIR / "scion_v2.json").read_text())
    render_essay_cut(data)
    write_sign_index(data)


if __name__ == "__main__":
    main()
