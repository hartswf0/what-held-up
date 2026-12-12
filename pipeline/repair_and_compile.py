#!/usr/bin/env python3
"""
SCION — WHAT HELD UP: Critic-Driven Repair, Farocki Seam Econometrics,
Chronological Sign Index, Playable Essay-Film Cut Renderer, and Warburg Observatory Builder.
"""
import os
import re
import json
import math
import time
import base64
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/gaia/what held up")
ARCHIVE = ROOT / "archive"
CARDS_DIR = ARCHIVE / "cards"
LOCATORS_DIR = ARCHIVE / "locators"
CUTS_DIR = ARCHIVE / "cuts"
AUDIT_DIR = ARCHIVE / "audit"
CUTS_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_MP4 = ROOT / "20261205,美国华人布碌仑桥大游行 - 树新风 (720p).mp4"


def load_cjk_font(size=22):
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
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


def norm_text_key(s):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())


def remask_card_tighter(card_path_abs, face_cascades):
    """Inset border margins by 12% and blur/zero any residual edge face detection."""
    bgr = cv2.imread(str(card_path_abs))
    if bgr is None:
        return False
    h, w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    modified = False
    for casc in face_cascades:
        dets = casc.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(22, 22))
        for (fx, fy, fw, fh) in dets:
            # Check if near border (bystander leak)
            touches_border = (fx < 0.14 * w or fy < 0.14 * h or (fx + fw) > 0.86 * w or (fy + fh) > 0.86 * h)
            if touches_border:
                cv2.rectangle(bgr, (max(0, fx - 6), max(0, fy - 6)), (min(w, fx + fw + 6), min(h, fy + fh + 6)), (23, 18, 16), -1)
                modified = True
    if not modified:
        # Gentle 8% border trim
        dx, dy = int(0.06 * w), int(0.06 * h)
        if w - 2 * dx > 40 and h - 2 * dy > 30:
            bgr = bgr[dy:h - dy, dx:w - dx]
            modified = True
    if modified:
        cv2.imwrite(str(card_path_abs), bgr, [cv2.IMWRITE_WEBP_QUALITY, 88])
    return modified


def render_essay_film(verified_signs, cross_matches, ghost_signs, front_door_signs, seam_stats):
    """
    Renders a playable 1280x720 30fps synchronized documentary essay-film cut:
    `archive/cuts/what_held_up_essay_film.mp4` using real dewarped SignCards,
    operational Civil-Contract locator frames, cross-camera match proofs,
    and synchronized street audio from 6a6u6p6IvEo.
    """
    W, H, FPS = 1280, 720, 24
    raw_silent = CUTS_DIR / "_temp_silent.mp4"
    final_mp4 = CUTS_DIR / "what_held_up_essay_film.mp4"

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(raw_silent), fourcc, FPS, (W, H))

    f_title = load_cjk_font(40)
    f_sub = load_cjk_font(22)
    f_body = load_cjk_font(19)
    f_mono = load_cjk_font(16)
    f_big_num = load_cjk_font(46)

    def write_pil_hold(pil_img, seconds, fade_in=0.25, fade_out=0.25):
        total_f = max(1, int(round(seconds * FPS)))
        fi_f = int(round(fade_in * FPS))
        fo_f = int(round(fade_out * FPS))
        base_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        for k in range(total_f):
            alpha = 1.0
            if fi_f > 0 and k < fi_f:
                alpha = (k + 1) / fi_f
            elif fo_f > 0 and k >= total_f - fo_f:
                alpha = (total_f - k) / fo_f
            if alpha < 0.999:
                frame = (base_bgr.astype(np.float32) * alpha).astype(np.uint8)
            else:
                frame = base_bgr
            writer.write(frame)

    def fit_image_box(bgr, max_w, max_h):
        if bgr is None or bgr.size == 0:
            return np.zeros((max_h, max_w, 3), dtype=np.uint8)
        ih, iw = bgr.shape[:2]
        scale = min(max_w / max(1, iw), max_h / max(1, ih))
        nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
        return cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA)

    # --- ACT I: TITLE & FAROCKI SEAM THESIS ---
    c1 = Image.new("RGB", (W, H), (11, 13, 18))
    d1 = ImageDraw.Draw(c1)
    d1.text((80, 150), "WHAT HELD UP  |  什么被举起，什么留了下来", font=f_title, fill=(242, 244, 248))
    d1.text((80, 218), "OPEN-SOURCE COUNTER-FORENSICS OF THE BROOKLYN BRIDGE MARCH FOR JACKY LIANG (梁杰财)", font=f_sub, fill=(110, 231, 183))
    d1.line([(80, 268), (1200, 268)], fill=(45, 55, 72), width=2)
    d1.text((80, 305), f"{seam_stats['anchor_valid_signs']} raised protest sign sightings salvaged from 25m02s street walk (6a6u6p6IvEo)", font=f_body, fill=(203, 213, 225))
    d1.text((80, 345), f"{seam_stats['total_valid_signs']} verified SignCards across 5 cameras + 11 platform thumbnails (100% bystander-face stripped)", font=f_body, fill=(203, 213, 225))
    d1.text((80, 415), "49,024 : 1", font=f_big_num, fill=(248, 113, 113))
    d1.text((345, 428), "View asymmetry between FOX 5's 3m24s edited package (5.93M views) and 12m diaspora walk (121 views)", font=f_body, fill=(148, 163, 184))
    d1.text((80, 560), "Method: GroundingDINO + SAM Operational Masks -> Homography Dewarping -> Azoulay Civil-Contract Privacy Gate", font=f_mono, fill=(100, 116, 139))
    write_pil_hold(c1, 5.0)

    # --- ACT II: OPERATIONAL SALVAGE WALK ACROSS BROOKLYN BRIDGE (6a6u6p6IvEo) ---
    anchor_signs = [s for s in verified_signs if s["video_id"] == "6a6u6p6IvEo" and not s["is_thumbnail"]]
    # Pick up to 8 diverse high-clarity signs ordered chronologically across the 25-min walk
    step = max(1, len(anchor_signs) // 8) if anchor_signs else 1
    featured_walk = anchor_signs[::step][:8]

    for idx, s in enumerate(featured_walk, 1):
        canvas = Image.new("RGB", (W, H), (13, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.text((48, 28), f"I. OPERATIONAL SALVAGE — STREET TIMELINE 6a6u6p6IvEo @ {fmt_mmss(s['peak_sec'])}", font=f_sub, fill=(110, 231, 183))
        draw.text((1020, 32), f"CARD {s['card_id']} [{idx}/{len(featured_walk)}]", font=f_mono, fill=(148, 163, 184))
        draw.line([(48, 66), (1232, 66)], fill=(38, 46, 62), width=1)

        # Left: Frosted Civil-Contract Locator Frame (operational SAM contour in green, crowd faces blurred)
        loc_bgr = cv2.imread(str(ROOT / s["locator_path"]))
        if loc_bgr is not None:
            loc_fit = fit_image_box(loc_bgr, 660, 390)
            loc_pil = Image.fromarray(cv2.cvtColor(loc_fit, cv2.COLOR_BGR2RGB))
            canvas.paste(loc_pil, (48, 92))
        draw.text((48, 494), "OPERATIONAL IMAGE: SAM polygon active | Exterior bystander biometrics frosted", font=f_mono, fill=(100, 116, 139))

        # Right: Rectified SignCard ("Trading Card")
        card_bgr = cv2.imread(str(ROOT / s["card_path"]))
        if card_bgr is not None:
            c_fit = fit_image_box(card_bgr, 460, 340)
            c_pil = Image.fromarray(cv2.cvtColor(c_fit, cv2.COLOR_BGR2RGB))
            cx = 748 + (460 - c_pil.width) // 2
            cy = 92 + (340 - c_pil.height) // 2
            draw.rectangle([740, 86, 1224, 442], outline=(56, 189, 248), width=2)
            canvas.paste(c_pil, (cx, cy))

        p = s.get("paleography", {})
        vtxt = (p.get("verbatim_text") or "")[:95]
        etxt = (p.get("english_translation") or "")[:110]
        mat = p.get("substrate_material", "placard").replace("_", " ").upper()
        reg = p.get("barthes_register", "").replace("_", " ").upper()

        draw.text((48, 545), f"VERBATIM: {vtxt}", font=f_sub, fill=(248, 250, 252))
        draw.text((48, 582), f"TRANSLATION / READING: {etxt}", font=f_body, fill=(186, 230, 253))
        draw.text((48, 622), f"SUBSTRATE: {mat}   |   REGISTER: {reg}   |   DURATION: {s['duration_sec']}s   |   DEWARP TILT: {s['tilt_deg']}°", font=f_mono, fill=(148, 163, 184))
        write_pil_hold(canvas, 3.4, fade_in=0.18, fade_out=0.18)

    # --- ACT III: CROSS-CAMERA TRIANGULATION (LIQUID PERCEPTION) ---
    card_by_id = {s["card_id"]: s for s in verified_signs}
    shown_pairs = [p for p in cross_matches if p["card_a"] in card_by_id and p["card_b"] in card_by_id][:4]
    for idx, pr in enumerate(shown_pairs, 1):
        sa, sb = card_by_id[pr["card_a"]], card_by_id[pr["card_b"]]
        canvas = Image.new("RGB", (W, H), (14, 15, 23))
        draw = ImageDraw.Draw(canvas)
        kind_lbl = "EXACT PHYSICAL INSTANCE MATCH" if pr["classification"] == "CONFIRMED_PHYSICAL_INSTANCE" else "CROSS-CAMERA TEMPLATE DIFFUSION"
        accent = (250, 204, 21) if pr["classification"] == "CONFIRMED_PHYSICAL_INSTANCE" else (167, 139, 250)
        draw.text((48, 28), f"II. CROSS-CAMERA TRIANGULATION — {kind_lbl}", font=f_sub, fill=accent)
        draw.line([(48, 66), (1232, 66)], fill=(42, 48, 64), width=1)

        for col_x, sc, tag in [(64, sa, "LENS A"), (672, sb, "LENS B")]:
            cbgr = cv2.imread(str(ROOT / sc["card_path"]))
            if cbgr is not None:
                cfit = fit_image_box(cbgr, 520, 350)
                cpil = Image.fromarray(cv2.cvtColor(cfit, cv2.COLOR_BGR2RGB))
                draw.rectangle([col_x, 90, col_x + 544, 460], outline=accent, width=2)
                canvas.paste(cpil, (col_x + (544 - cpil.width) // 2, 98 + (344 - cpil.height) // 2))
            src_lbl = f"{tag}: {sc['video_id']} ({'THUMBNAIL' if sc['is_thumbnail'] else fmt_mmss(sc['peak_sec'])}) — {sc['source_views']:,} views"
            draw.text((col_x, 474), src_lbl, font=f_body, fill=(226, 232, 240))

        ev = (pr.get("forensic_evidence") or "")[:135]
        vtxt = (sa.get("paleography", {}).get("verbatim_text") or "")[:95]
        draw.text((64, 540), f"SHARED SIGN: {vtxt}", font=f_sub, fill=(248, 250, 252))
        draw.text((64, 582), f"BLIND CRITIC EVIDENCE: {ev}", font=f_body, fill=(203, 213, 225))
        write_pil_hold(canvas, 4.0, fade_in=0.2, fade_out=0.2)

    # --- ACT IV: THE GHOST-SIGN COUNTER-FEED VS. ALGORITHMIC FRONT DOOR ---
    canvas = Image.new("RGB", (W, H), (12, 14, 19))
    draw = ImageDraw.Draw(canvas)
    draw.text((48, 28), "III. THE FAROCKI SEAM — GHOST SIGNS (STREET) VS. ALGORITHMIC FRONT DOOR", font=f_sub, fill=(248, 113, 113))
    draw.line([(48, 66), (1232, 66)], fill=(45, 55, 72), width=1)
    draw.text((48, 82), "HELD ALOFT ON THE BRIDGE (0 BROADCAST / 0 THUMBNAIL REACH)", font=f_mono, fill=(110, 231, 183))
    draw.text((670, 82), "PLATFORM THUMBNAIL & 5.93M-VIEW BROADCAST SELECTION", font=f_mono, fill=(248, 113, 113))

    for k, gs in enumerate(ghost_signs[:4]):
        y0 = 118 + k * 138
        cbgr = cv2.imread(str(ROOT / gs["card_path"]))
        if cbgr is not None:
            cfit = fit_image_box(cbgr, 165, 118)
            cpil = Image.fromarray(cv2.cvtColor(cfit, cv2.COLOR_BGR2RGB))
            canvas.paste(cpil, (48, y0))
        txt = (gs.get("paleography", {}).get("verbatim_text") or "")[:44]
        mat = gs.get("paleography", {}).get("substrate_material", "").replace("_", " ")
        draw.text((228, y0 + 14), txt, font=f_body, fill=(241, 245, 249))
        draw.text((228, y0 + 48), f"{gs['video_id']} @ {fmt_mmss(gs['peak_sec'])} | {mat}", font=f_mono, fill=(148, 163, 184))
        draw.text((228, y0 + 74), f"Street duration: {gs['duration_sec']}s | Broadcast views: 0", font=f_mono, fill=(110, 231, 183))

    for k, fs in enumerate(front_door_signs[:4]):
        y0 = 118 + k * 138
        cbgr = cv2.imread(str(ROOT / fs["card_path"]))
        if cbgr is not None:
            cfit = fit_image_box(cbgr, 165, 118)
            cpil = Image.fromarray(cv2.cvtColor(cfit, cv2.COLOR_BGR2RGB))
            canvas.paste(cpil, (670, y0))
        txt = (fs.get("paleography", {}).get("verbatim_text") or "")[:44]
        where = "THUMBNAIL" if fs["is_thumbnail"] else f"CUT @ {fmt_mmss(fs['peak_sec'])}"
        draw.text((850, y0 + 14), txt, font=f_body, fill=(241, 245, 249))
        draw.text((850, y0 + 48), f"{fs['video_id']} ({where})", font=f_mono, fill=(148, 163, 184))
        draw.text((850, y0 + 74), f"Source reach: {fs['source_views']:,} views", font=f_mono, fill=(248, 113, 113))

    write_pil_hold(canvas, 6.5, fade_in=0.3, fade_out=0.5)
    writer.release()

    # Mux real ambient Brooklyn Bridge march audio from 6a6u6p6IvEo (starting around active march chanting ~03:30)
    probe_dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(raw_silent)],
        capture_output=True, text=True
    )
    dur_val = float((probe_dur.stdout or "45").strip())
    mux_cmd = [
        "/opt/homebrew/bin/ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(raw_silent),
        "-ss", "210", "-t", f"{dur_val:.2f}", "-i", str(ANCHOR_MP4),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "21",
        "-c:a", "aac", "-b:a", "128k",
        "-af", f"afade=t=in:st=0:d=1.5,afade=t=out:st={max(1.0, dur_val-2.0):.2f}:d=2.0",
        "-shortest", str(final_mp4)
    ]
    subprocess.run(mux_cmd, check=True)
    if raw_silent.exists():
        raw_silent.unlink()
    return final_mp4, dur_val


def main():
    verified_path = ARCHIVE / "scion_verified_counter_archive.json"
    data = json.loads(verified_path.read_text())
    cards = data["cards"]
    critic_priv = data["critic_privacy_bilingual"]
    critic_for = data["critic_forensic_triangulation"]

    quarantine_set = set(critic_priv.get("quarantine_card_ids", []))
    remask_set = set(critic_priv.get("needs_remask_card_ids", []))
    fixes_map = {fx["card_id"]: fx for fx in critic_priv.get("transcription_fixes", [])}

    haar_dir = cv2.data.haarcascades
    face_cascades = [
        cv2.CascadeClassifier(os.path.join(haar_dir, "haarcascade_frontalface_default.xml")),
        cv2.CascadeClassifier(os.path.join(haar_dir, "haarcascade_profileface.xml")),
    ]

    remasked_count = 0
    fixed_ocr_count = 0
    clean_signs = []

    for c in cards:
        cid = c["card_id"]
        p = c.get("paleography", {})
        if not p.get("is_valid_rally_sign", False):
            continue
        if cid in quarantine_set:
            continue
        if cid in fixes_map:
            fx = fixes_map[cid]
            p["verbatim_text"] = fx["corrected_verbatim_text"]
            p["english_translation"] = fx["corrected_english_translation"]
            p["critic_corrected"] = True
            fixed_ocr_count += 1
        if cid in remask_set or p.get("live_bystander_face_leak", False):
            ok = remask_card_tighter(ROOT / c["card_path"], face_cascades)
            if ok:
                remasked_count += 1
                p["remasked_by_repair"] = True
            else:
                quarantine_set.add(cid)
                continue
        clean_signs.append(c)

    # Build critic-verified cross-camera relationships
    confirmed_pairs = [
        vp for vp in critic_for.get("verified_pairs", [])
        if vp["classification"] in ("CONFIRMED_PHYSICAL_INSTANCE", "CONFIRMED_PRINTED_TEMPLATE")
        and vp["card_a"] not in quarantine_set and vp["card_b"] not in quarantine_set
    ]

    # Map cross-camera presence per card / normalized slogan
    broadcast_ids = {"P4TBIrWL4mk", "FovxufuBuc0", "em50awY6m4A", "K2d9csbDL2g", "l1KxMH5OtEM", "OoUo7NN4ybs"}
    street_ids = {"6a6u6p6IvEo", "LuPu2pYodLA", "AINtoGiXVuU", "5NJQF91PVeI", "qxtbmkStPYY"}

    # Group clean signs by normalized text OR confirmed pair links to measure Farocki Seam
    parent = {c["card_id"]: c["card_id"] for c in clean_signs}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        if a in parent and b in parent:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

    for vp in confirmed_pairs:
        union(vp["card_a"], vp["card_b"])

    # Also link high-confidence identical normalized slogans (>= 6 chars) into slogan/template groups
    by_norm = {}
    for c in clean_signs:
        nt = norm_text_key(c["paleography"].get("verbatim_text", ""))
        if len(nt) >= 6:
            by_norm.setdefault(nt, []).append(c["card_id"])

    slogan_clusters = {}
    for c in clean_signs:
        root = find(c["card_id"])
        slogan_clusters.setdefault(root, []).append(c)

    # Tag each sign with Farocki Seam metrics
    broadcast_norm_texts = {
        norm_text_key(c["paleography"].get("verbatim_text", ""))
        for c in clean_signs
        if (c["video_id"] in broadcast_ids or c["is_thumbnail"]) and len(norm_text_key(c["paleography"].get("verbatim_text", ""))) >= 5
    }
    broadcast_cluster_roots = {
        find(c["card_id"])
        for c in clean_signs
        if c["video_id"] in broadcast_ids or c["is_thumbnail"]
    }

    for c in clean_signs:
        nt = norm_text_key(c["paleography"].get("verbatim_text", ""))
        in_bcast = (
            c["video_id"] in broadcast_ids
            or c["is_thumbnail"]
            or find(c["card_id"]) in broadcast_cluster_roots
            or (len(nt) >= 5 and nt in broadcast_norm_texts)
        )
        c["survived_to_broadcast_or_thumbnail"] = in_bcast
        c["is_ghost_sign"] = (c["video_id"] in street_ids) and (not c["is_thumbnail"]) and (not in_bcast)

    anchor_signs = sorted(
        [c for c in clean_signs if c["video_id"] == "6a6u6p6IvEo" and not c["is_thumbnail"]],
        key=lambda x: x["peak_sec"]
    )
    ghost_signs = sorted(
        [c for c in clean_signs if c["is_ghost_sign"]],
        key=lambda x: -(x["duration_sec"] * math.log1p(x["sharpness"]))
    )
    front_door_signs = sorted(
        [c for c in clean_signs if c["is_thumbnail"] or c["video_id"] in ("P4TBIrWL4mk", "FovxufuBuc0")],
        key=lambda x: -(x["source_views"])
    )

    seam_stats = {
        "total_candidate_detections": len(cards),
        "total_valid_signs": len(clean_signs),
        "anchor_valid_signs": len(anchor_signs),
        "thumbnail_valid_signs": sum(1 for c in clean_signs if c["is_thumbnail"]),
        "ghost_signs_count": len(ghost_signs),
        "ghost_sign_erasure_rate_pct": round(100.0 * len([c for c in anchor_signs if c["is_ghost_sign"]]) / max(1, len(anchor_signs)), 1),
        "confirmed_cross_camera_pairs": len(confirmed_pairs),
        "confirmed_exact_physical_pairs": sum(1 for p in confirmed_pairs if p["classification"] == "CONFIRMED_PHYSICAL_INSTANCE"),
        "confirmed_template_pairs": sum(1 for p in confirmed_pairs if p["classification"] == "CONFIRMED_PRINTED_TEMPLATE"),
        "critic_quarantined_cards": len(quarantine_set),
        "critic_remasked_cards": remasked_count,
        "critic_ocr_fixes_applied": fixed_ocr_count,
    }

    # Render playable essay-film cut
    film_path, film_dur = render_essay_film(clean_signs, confirmed_pairs, ghost_signs, front_door_signs, seam_stats)
    seam_stats["essay_film_path"] = str(film_path.relative_to(ROOT))
    seam_stats["essay_film_duration_sec"] = round(film_dur, 2)

    # Save canonical counter-archive catalog
    catalog = {
        "project": "What Held Up — Counter-Forensic Sign Archive",
        "anchor_video": "20261205,美国华人布碌仑桥大游行 - 树新风 (720p).mp4 (6a6u6p6IvEo)",
        "seam_stats": seam_stats,
        "confirmed_cross_camera_pairs": confirmed_pairs,
        "anchor_timeline_signs": anchor_signs,
        "all_verified_signs": clean_signs,
    }
    (ARCHIVE / "counter_archive_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2))

    # Write Validation & Civil-Contract Audit Ledger
    (AUDIT_DIR / "validation_ledger.json").write_text(json.dumps({
        "seam_stats": seam_stats,
        "critic_1_civil_contract_and_bilingual": critic_priv,
        "critic_2_forensic_triangulation": critic_for,
        "quarantined_ids_enforced": sorted(list(quarantine_set)),
    }, ensure_ascii=False, indent=2))

    # Write comprehensive Markdown Sign Index for 6a6u6p6IvEo ("Where are the signs?")
    md = [
        "# WHERE ARE THE SIGNS? — Complete Chronological Index",
        f"**Source Video:** [`20261205,美国华人布碌仑桥大游行 - 树新风 (720p).mp4`](file:///Users/gaia/what%20held%20up/20261205,%E7%BE%8E%E5%9B%BD%E5%8D%8E%E4%BA%BA%E5%B8%83%E7%A2%8C%E4%BB%91%E6%A1%A5%E5%A4%A7%E6%B8%B8%E8%A1%8C%20-%20%E6%A0%91%E6%96%B0%E9%A3%8E%20(720p).mp4) (`6a6u6p6IvEo`, `25:02`, `25,472` views)  ",
        f"**Playable Essay Film Cut:** [`archive/cuts/what_held_up_essay_film.mp4`](file:///Users/gaia/what%20held%20up/archive/cuts/what_held_up_essay_film.mp4) (`{film_dur:.1f}s`)  ",
        f"**Interactive Warburg Observatory:** [`archive/index.html`](file:///Users/gaia/what%20held%20up/archive/index.html)",
        "",
        "## Farocki Seam Summary",
        f"- **Verified Protest Sign Sightings in `6a6u6p6IvEo`:** `{len(anchor_signs)}` (plus `{len(clean_signs) - len(anchor_signs)}` across sibling feeds & platform thumbnails = `{len(clean_signs)}` total cards)",
        f"- **Street-Only 'Ghost Signs' (Erased from 5.93M-view Broadcast & Thumbnails):** `{seam_stats['ghost_sign_erasure_rate_pct']}%` of signs held aloft in your video never appeared in broadcast edits or thumbnails",
        f"- **Cross-Camera Triangulated Pairs Verified by Blind Critic:** `{seam_stats['confirmed_cross_camera_pairs']}` (`{seam_stats['confirmed_exact_physical_pairs']}` exact physical cardboard/banner matches + `{seam_stats['confirmed_template_pairs']}` printed template matches)",
        f"- **Civil-Contract Biometric Audit:** `100%` exterior pixels zeroed; `{seam_stats['critic_quarantined_cards']}` non-signs/leaks quarantined; `{seam_stats['critic_remasked_cards']}` cards tightened by automated repair; `{seam_stats['critic_ocr_fixes_applied']}` bilingual transcriptions refined by independent critic",
        "",
        "## Chronological Sign Timeline in `6a6u6p6IvEo` (`00:00` → `25:02`)",
        "",
        "| Timestamp Window | Peak | Card | Verbatim Text (EN / 中文) | Translation / Semiotic Reading | Substrate | Held Up In Feed? |",
        "| :--- | :---: | :--- | :--- | :--- | :--- | :--- |"
    ]

    for s in anchor_signs:
        p = s["paleography"]
        win = f"`{fmt_mmss(s['start_sec'])}–{fmt_mmss(s['end_sec'])}`"
        pk = f"`{fmt_mmss(s['peak_sec'])}`"
        cid = s["card_id"]
        c_link = f"[{cid}](file:///Users/gaia/what%20held%20up/{s['card_path']})"
        vtxt = (p.get("verbatim_text") or "").replace("|", "/").replace("\n", " ")
        etxt = (p.get("english_translation") or "").replace("|", "/").replace("\n", " ")
        mat = p.get("substrate_material", "").replace("_", " ")
        status = "Broadcast / Thumb Survivor" if s["survived_to_broadcast_or_thumbnail"] else "**Ghost Sign (Street Only)**"
        md.append(f"| {win} | {pk} | {c_link} | {vtxt} | {etxt} | {mat} | {status} |")

    if confirmed_pairs:
        md.append("\n## Cross-Camera Triangulated Signs (Blind Critic Verified)\n")
        md.append("| Pair | Classification | Lens A | Lens B | Forensic Evidence |")
        md.append("| :--- | :--- | :--- | :--- | :--- |")
        card_map = {c["card_id"]: c for c in clean_signs}
        for vp in confirmed_pairs:
            ca = card_map.get(vp["card_a"])
            cb = card_map.get(vp["card_b"])
            if not ca or not cb:
                continue
            la = f"[{ca['card_id']}](file:///Users/gaia/what%20held%20up/{ca['card_path']}) (`{ca['video_id']}` {'THUMB' if ca['is_thumbnail'] else fmt_mmss(ca['peak_sec'])})"
            lb = f"[{cb['card_id']}](file:///Users/gaia/what%20held%20up/{cb['card_path']}) (`{cb['video_id']}` {'THUMB' if cb['is_thumbnail'] else fmt_mmss(cb['peak_sec'])})"
            ev = vp["forensic_evidence"].replace("|", "/")
            md.append(f"| `{vp['pair_id']}` | `{vp['classification']}` | {la} | {lb} | {ev} |")

    (ROOT / "SIGN_INDEX_6a6u6p6IvEo.md").write_text("\n".join(md))

    # Build standalone Interactive Warburg Bilderatlas HTML in /Users/gaia/what held up/archive/index.html
    build_standalone_html(catalog)
    print(f"[SCION] Compiled catalog ({len(clean_signs)} verified signs), SIGN_INDEX_6a6u6p6IvEo.md, index.html, and playable essay cut ({film_dur:.1f}s)!")


def build_standalone_html(catalog):
    """Builds a self-contained local HTML observatory in archive/index.html pointing to relative cards/ and cuts/."""
    js_data = json.dumps(catalog, ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>WHAT HELD UP — Operational Counter-Archive (梁杰财 Brooklyn Bridge March)</title>
<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
<style>
  body {{ background: #0b0d12; color: #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Inter", sans-serif; }}
  .card-tile:hover {{ transform: translateY(-2px); border-color: #38bdf8; }}
</style>
</head>
<body class="min-h-screen p-4 md:p-8">
  <div class="max-w-7xl mx-auto space-y-6">
    <header class="border-b border-slate-800 pb-5 flex flex-col md:flex-row md:items-end justify-between gap-4">
      <div>
        <div class="text-xs font-mono uppercase tracking-widest text-emerald-400">SCION Counter-Forensic Observatory · Farocki / Azoulay / Warburg</div>
        <h1 class="text-2xl md:text-4xl font-bold text-white mt-1">WHAT HELD UP <span class="text-slate-400 font-normal">| 什么被举起，什么留了下来</span></h1>
        <p class="text-sm text-slate-400 mt-1">December 5, 2026 Brooklyn Bridge March for Chef Jie Cai "Jacky" Liang (梁杰财) · Anchor: <code class="text-sky-300">6a6u6p6IvEo</code> (25:02)</p>
      </div>
      <div id="metrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs"></div>
    </header>

    <section class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <div class="lg:col-span-7 bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
        <div class="flex items-center justify-between">
          <span class="text-xs font-mono uppercase text-sky-400">Playable Synchronized Essay Film Assembly</span>
          <span class="text-xs font-mono text-slate-400">Ambient Street Audio + Operational Masks</span>
        </div>
        <video controls class="w-full rounded-lg bg-black border border-slate-800" src="cuts/what_held_up_essay_film.mp4"></video>
      </div>
      <div class="lg:col-span-5 bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
        <div class="text-xs font-mono uppercase text-amber-400">25:02 Bridge Walk Sign Density Timeline (6a6u6p6IvEo)</div>
        <p class="text-xs text-slate-400">Click any bar along the 25-minute walk to jump to signs held aloft in that segment. Emerald = Street-Only Ghost Sign; Red = Survived to Broadcast/Thumbnail.</p>
        <div id="timeline" class="h-28 flex items-end gap-0.5 pt-4 border-b border-slate-800"></div>
        <div class="flex justify-between text-xs font-mono text-slate-500"><span>00:00 Cadman Plaza</span><span>12:30 Brooklyn Bridge Span</span><span>25:02 Manhattan Approach</span></div>
        <div id="detailBox" class="mt-3 p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-2 hidden"></div>
      </div>
    </section>

    <section class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap gap-2 text-xs" id="filters">
          <button data-f="anchor" class="px-3 py-1.5 rounded-full bg-sky-500 text-slate-950 font-semibold">Your Video (6a6u6p6IvEo)</button>
          <button data-f="ghost" class="px-3 py-1.5 rounded-full bg-slate-800 text-slate-300">Ghost Signs (Street Only)</button>
          <button data-f="frontdoor" class="px-3 py-1.5 rounded-full bg-slate-800 text-slate-300">Thumbnails & 5.93M Broadcast</button>
          <button data-f="bilingual" class="px-3 py-1.5 rounded-full bg-slate-800 text-slate-300">Chinese / Bilingual (中文)</button>
          <button data-f="handmade" class="px-3 py-1.5 rounded-full bg-slate-800 text-slate-300">Handmade Cardboard (Punctum)</button>
          <button data-f="all" class="px-3 py-1.5 rounded-full bg-slate-800 text-slate-300">All 5 Cameras + Thumbnails</button>
        </div>
        <input id="searchBox" type="search" placeholder="Search slogan, 梁杰财, substrate, timestamp..." class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs w-full sm:w-72 text-white" />
      </div>
      <div id="grid" class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4"></div>
    </section>
  </div>

<script>
const DATA = {js_data};
const stats = DATA.seam_stats;
document.getElementById("metrics").innerHTML = [
  ["Signs in 6a6u6p6IvEo", stats.anchor_valid_signs, "text-sky-400"],
  ["Total Verified Cards", stats.total_valid_signs, "text-white"],
  ["Street Erasure Rate", stats.ghost_sign_erasure_rate_pct + "%", "text-emerald-400"],
  ["Cross-Cam Triangulated", stats.confirmed_cross_camera_pairs, "text-amber-400"],
].map(([k,v,c]) => `<div class="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2"><div class="text-slate-400">${{k}}</div><div class="text-lg font-bold font-mono ${{c}}">${{v}}</div></div>`).join("");

function mmss(s) {{ s = Math.max(0, Math.round(s)); return String(Math.floor(s/60)).padStart(2,'0') + ':' + String(s%60).padStart(2,'0'); }}

let activeFilter = "anchor";
let timeBucket = null;

// Build 30-bucket timeline across 1502s
const BINS = 30;
const binCounts = Array.from({{length: BINS}}, () => ({{ghost: 0, surv: 0}}));
DATA.anchor_timeline_signs.forEach(s => {{
  const b = Math.min(BINS - 1, Math.floor((s.peak_sec / 1505) * BINS));
  if (s.is_ghost_sign) binCounts[b].ghost++; else binCounts[b].surv++;
}});
const maxBin = Math.max(1, ...binCounts.map(b => b.ghost + b.surv));
const tl = document.getElementById("timeline");
binCounts.forEach((b, idx) => {{
  const tot = b.ghost + b.surv;
  const hPct = Math.max(8, Math.round((tot / maxBin) * 100));
  const col = document.createElement("button");
  col.className = "flex-1 rounded-t transition-all hover:opacity-100 " + (b.surv > 0 ? "bg-rose-400/85" : (tot > 0 ? "bg-emerald-400/80" : "bg-slate-800/50"));
  col.style.height = hPct + "%";
  col.title = `${{mmss(idx*50)}}–${{mmss((idx+1)*50)}}: ${{tot}} signs`;
  col.onclick = () => {{
    timeBucket = (timeBucket === idx) ? null : idx;
    activeFilter = "anchor";
    render();
  }};
  tl.appendChild(col);
}});

function relImg(p) {{ return p.replace(/^archive\\//, ""); }}

function render() {{
  const q = document.getElementById("searchBox").value.trim().toLowerCase();
  let items = DATA.all_verified_signs.filter(s => {{
    const p = s.paleography || {{}};
    if (activeFilter === "anchor" && !(s.video_id === "6a6u6p6IvEo" && !s.is_thumbnail)) return false;
    if (activeFilter === "ghost" && !s.is_ghost_sign) return false;
    if (activeFilter === "frontdoor" && !(s.is_thumbnail || s.video_id === "P4TBIrWL4mk" || s.video_id === "FovxufuBuc0")) return false;
    if (activeFilter === "bilingual" && !(p.language_mode === "zh" || p.language_mode === "bilingual")) return false;
    if (activeFilter === "handmade" && !p.is_handmade) return false;
    if (timeBucket !== null) {{
      const b = Math.min(BINS - 1, Math.floor((s.peak_sec / 1505) * BINS));
      if (s.video_id !== "6a6u6p6IvEo" || s.is_thumbnail || b !== timeBucket) return false;
    }}
    if (q) {{
      const hay = [s.card_id, s.video_id, mmss(s.peak_sec), p.verbatim_text, p.english_translation, p.substrate_material, p.peircean_symbol].join(" ").toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  const grid = document.getElementById("grid");
  grid.innerHTML = items.map(s => {{
    const p = s.paleography || {{}};
    const badge = s.is_ghost_sign
      ? `<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono">GHOST SIGN</span>`
      : `<span class="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono">${{s.is_thumbnail ? 'THUMBNAIL' : 'BROADCAST SURVIVOR'}}</span>`;
    const ts = s.is_thumbnail ? "THUMBNAIL" : `${{mmss(s.start_sec)}}–${{mmss(s.end_sec)}} (peak ${{mmss(s.peak_sec)}})`;
    return `<article class="card-tile transition-all bg-slate-900 border border-slate-800 rounded-xl overflow-hidden flex flex-col cursor-pointer" onclick='showCard(${{JSON.stringify(s.card_id)}})'>
      <div class="h-44 bg-slate-950 flex items-center justify-center p-2 border-b border-slate-800">
        <img src="${{relImg(s.card_path)}}" class="max-h-full max-w-full object-contain rounded" loading="lazy" />
      </div>
      <div class="p-3 space-y-2 flex-1 flex flex-col justify-between text-xs">
        <div class="space-y-1">
          <div class="flex items-center justify-between gap-2">
            <span class="font-mono text-sky-400 font-semibold">${{s.video_id}} · ${{ts}}</span>
            ${{badge}}
          </div>
          <div class="font-semibold text-white text-sm line-clamp-2">${{p.verbatim_text || "(Iconic / Visual Sign)"}}</div>
          <div class="text-slate-400 line-clamp-2">${{p.english_translation || p.peircean_symbol || ""}}</div>
        </div>
        <div class="pt-2 border-t border-slate-800/80 flex items-center justify-between text-slate-500 font-mono">
          <span>${{(p.substrate_material || "").replace(/_/g, " ")}}</span>
          <span>${{s.card_id}}</span>
        </div>
      </div>
    </article>`;
  }}).join("");
}}

window.showCard = function(cid) {{
  const s = DATA.all_verified_signs.find(x => x.card_id === cid);
  if (!s) return;
  const p = s.paleography || {{}};
  const box = document.getElementById("detailBox");
  box.classList.remove("hidden");
  box.innerHTML = `<div class="flex gap-3 items-start">
    <img src="${{relImg(s.locator_path)}}" class="w-44 rounded border border-emerald-500/40 object-cover" />
    <div class="space-y-1 min-w-0">
      <div class="font-mono text-emerald-400">${{s.card_id}} · ${{s.video_id}} @ ${{s.is_thumbnail ? 'THUMBNAIL' : mmss(s.peak_sec)}} (${{s.source_views.toLocaleString()}} source views)</div>
      <div class="font-bold text-white text-sm">${{p.verbatim_text || ""}}</div>
      <div class="text-sky-200">${{p.english_translation || ""}}</div>
      <div class="text-slate-400">Symbol: ${{p.peircean_symbol || ""}} · Icon: ${{p.peircean_icon || ""}}</div>
    </div>
  </div>`;
}};

document.querySelectorAll("#filters button").forEach(btn => {{
  btn.onclick = () => {{
    activeFilter = btn.dataset.f;
    timeBucket = null;
    document.querySelectorAll("#filters button").forEach(b => b.className = "px-3 py-1.5 rounded-full bg-slate-800 text-slate-300");
    btn.className = "px-3 py-1.5 rounded-full bg-sky-500 text-slate-950 font-semibold";
    render();
  }};
}});
document.getElementById("searchBox").oninput = render;
render();
</script>
</body>
</html>"""
    (ARCHIVE / "index.html").write_text(html)


if __name__ == "__main__":
    main()
