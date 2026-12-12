#!/usr/bin/env python3
"""
SCION — 2026_01_FOLEY_SQUARE_ICE: Staged MPS Optical Salvage, SAM Polygon Masking,
Homography Dewarping, Strict Azoulay Civil-Contract Biometric Excision,
Intra-Video Deduplication, CLIP Clustering & SIFT+RANSAC Physical Re-ID.
"""
import os
import gc
import glob
import json
import math
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import (
    GroundingDinoProcessor,
    GroundingDinoForObjectDetection,
    SamProcessor,
    SamModel,
    CLIPProcessor,
    CLIPModel,
)

RUN_DIR = Path("/Users/gaia/what held up/runs/2026_01_foley_square_ice")
THUMBS_DIR = RUN_DIR / "tmp_thumbs"
FRAMES_DIR = RUN_DIR / "tmp_frames"
CARDS_DIR = RUN_DIR / "cards"
LOCATORS_DIR = RUN_DIR / "locators"

for d in [CARDS_DIR, LOCATORS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

for old_f in glob.glob(str(CARDS_DIR / "*.webp")) + glob.glob(str(LOCATORS_DIR / "*.webp")):
    os.remove(old_f)

GD_TINY_PATH = "/Users/gaia/.cache/huggingface/hub/models--IDEA-Research--grounding-dino-tiny/snapshots/a2bb814dd30d776dcf7e30523b00659f4f141c71"
SAM_PATH = "/Users/gaia/.cache/huggingface/hub/models--facebook--sam-vit-base/snapshots/70c1a07f894ebb5b307fd9eaaee97b9dfc16068f"
CLIP_PATH = "/Users/gaia/.cache/huggingface/hub/models--openai--clip-vit-base-patch16/snapshots/57c216476eefef5ab752ec549e440a49ae4ae5f3"

PROMPT = "protest sign. placard. poster. banner. cardboard sign."

FEED_META = {
    "LHc-RmcH8DQ": {
        "role": "JAN30_CITIZEN_WALK_ANCHOR", "date": "2026-01-30",
        "duration_sec": 1682, "views": 89, "channel": "ALADINO TV",
        "modality": "citizen_long_tail_walk", "is_broadcast": False,
    },
    "VbA8iNi7Sag": {
        "role": "JAN30_RAW_STRINGER", "date": "2026-01-30",
        "duration_sec": 388, "views": 871, "channel": "FREEDOMNEWS TV",
        "modality": "independent_stringer_raw", "is_broadcast": False,
    },
    "g7Sa5wSm6S0": {
        "role": "JAN30_BROADCAST_CBS", "date": "2026-01-30",
        "duration_sec": 132, "views": 7180, "channel": "CBS New York",
        "modality": "local_broadcast_tv", "is_broadcast": True,
    },
    "kU1iXcCsTJc": {
        "role": "JAN30_BROADCAST_PIX11", "date": "2026-01-30",
        "duration_sec": 114, "views": 26448, "channel": "PIX11 News",
        "modality": "local_broadcast_tv", "is_broadcast": True,
    },
    "jsqgg0PGQqY": {
        "role": "JAN08_TABLOID_CUT", "date": "2026-01-08",
        "duration_sec": 149, "views": 2782, "channel": "New York Post",
        "modality": "tabloid_broadcast_cut", "is_broadcast": True,
    },
    "MTJfUQ3z-Wk": {
        "role": "JAN08_CBS_RAW_LIVESTREAM", "date": "2026-01-08",
        "duration_sec": 1622, "views": 3338, "channel": "CBS New York",
        "modality": "broadcast_raw_livestream", "is_broadcast": True,
    },
    "KgikM8IhaZk": {
        "role": "JAN08_RAW_STRINGER", "date": "2026-01-08",
        "duration_sec": 282, "views": 5941, "channel": "FREEDOMNEWS TV",
        "modality": "independent_stringer_raw", "is_broadcast": False,
    },
}


def free_mps():
    gc.collect()
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()


def box_iou(a, b):
    xA, yA = max(a[0], b[0]), max(a[1], b[1])
    xB, yB = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, xB - xA) * max(0.0, yB - yA)
    if inter <= 0:
        return 0.0
    areaA = max(1.0, (a[2] - a[0]) * (a[3] - a[1]))
    areaB = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (areaA + areaB - inter)


def box_contain_ratio(inner, outer):
    xA, yA = max(inner[0], outer[0]), max(inner[1], outer[1])
    xB, yB = min(inner[2], outer[2]), min(inner[3], outer[3])
    inter = max(0.0, xB - xA) * max(0.0, yB - yA)
    return inter / max(1.0, (inner[2] - inner[0]) * (inner[3] - inner[1]))


def nms_boxes(dets, iou_thresh=0.50):
    dets = sorted(dets, key=lambda d: d["score"], reverse=True)
    kept = []
    for d in dets:
        suppress = False
        for k in kept:
            if box_iou(d["box"], k["box"]) > iou_thresh:
                suppress = True
                break
            if box_contain_ratio(d["box"], k["box"]) > 0.86 and d["score"] < k["score"] * 0.94:
                suppress = True
                break
        if not suppress:
            kept.append(d)
    return kept


def compute_sharpness(bgr_crop):
    if bgr_crop.size == 0:
        return 0.0
    gray = cv2.cvtColor(bgr_crop, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def color_hist_vec(bgr_crop):
    if bgr_crop.size == 0:
        return np.zeros(48, dtype=np.float32)
    hsv = cv2.cvtColor(cv2.resize(bgr_crop, (64, 64)), cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0], None, [16], [0, 180]).flatten()
    s = cv2.calcHist([hsv], [1], None, [16], [0, 256]).flatten()
    v = cv2.calcHist([hsv], [2], None, [16], [0, 256]).flatten()
    vec = np.concatenate([h, s, v]).astype(np.float32)
    return vec / (np.linalg.norm(vec) + 1e-6)


def order_quad_points(pts):
    rect = np.zeros((4, 2), dtype=np.float32)
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def detect_faces_all(gray_img, face_cascades):
    """Run frontal + alt2 + profile (both left and flipped right) cascades."""
    h, w = gray_img.shape[:2]
    found = []
    for casc_name, casc in face_cascades:
        dets = casc.detectMultiScale(gray_img, scaleFactor=1.1, minNeighbors=5, minSize=(22, 22))
        for (fx, fy, fw, fh) in dets:
            found.append((int(fx), int(fy), int(fx + fw), int(fy + fh)))
        if "profile" in casc_name:
            flipped = cv2.flip(gray_img, 1)
            dets_f = casc.detectMultiScale(flipped, scaleFactor=1.1, minNeighbors=5, minSize=(22, 22))
            for (fx, fy, fw, fh) in dets_f:
                found.append((int(w - (fx + fw)), int(fy), int(w - fx), int(fy + fh)))
    return found


def dewarp_and_mask_sign(full_bgr, box, binary_mask, face_cascades):
    H, W = full_bgr.shape[:2]
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(W, x2), min(H, y2)

    box_mask = np.zeros((H, W), dtype=np.uint8)
    box_mask[y1:y2, x1:x2] = 255
    mask_u8 = ((binary_mask > 0) * 255).astype(np.uint8)
    pad_x = max(12, int(0.08 * (x2 - x1)))
    pad_y = max(12, int(0.08 * (y2 - y1)))
    exp_mask = np.zeros((H, W), dtype=np.uint8)
    exp_mask[max(0, y1 - pad_y):min(H, y2 + pad_y), max(0, x1 - pad_x):min(W, x2 + pad_x)] = 255
    mask_u8 = cv2.bitwise_and(mask_u8, exp_mask)

    mask_area = cv2.countNonZero(mask_u8)
    box_area = max(1, (x2 - x1) * (y2 - y1))
    used_fallback_box = False
    if mask_area < 0.28 * box_area:
        mask_u8 = box_mask.copy()
        used_fallback_box = True
    else:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, kernel)
        cnts, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        filled = np.zeros_like(mask_u8)
        for c in cnts:
            if cv2.contourArea(c) >= 0.08 * mask_area:
                cv2.drawContours(filled, [c], -1, 255, thickness=cv2.FILLED)
        if cv2.countNonZero(filled) >= 0.25 * box_area:
            mask_u8 = filled

    # Strict Azoulay Civil-Contract Biometric Gate
    nx1, ny1 = max(0, x1 - 60), max(0, y1 - 80)
    nx2, ny2 = min(W, x2 + 60), min(H, y2 + 80)
    roi_gray = cv2.cvtColor(full_bgr[ny1:ny2, nx1:nx2], cv2.COLOR_BGR2GRAY)
    local_faces = detect_faces_all(roi_gray, face_cascades)
    faces_found = [(nx1 + fx1, ny1 + fy1, nx1 + fx2, ny1 + fy2) for (fx1, fy1, fx2, fy2) in local_faces]

    excised_bystander_faces = 0
    printed_portrait_flag = False
    fallback_face_quarantine = False
    bw, bh = max(1, x2 - x1), max(1, y2 - y1)
    inset_box = (x1 + 0.12 * bw, y1 + 0.10 * bh, x2 - 0.12 * bw, y2 - 0.10 * bh)

    for (fx1, fy1, fx2, fy2) in faces_found:
        strictly_interior = (
            fx1 >= inset_box[0] and fy1 >= inset_box[1] and
            fx2 <= inset_box[2] and fy2 <= inset_box[3] and
            (fx2 - fx1) * (fy2 - fy1) < 0.50 * box_area
        )
        face_roi_mask = mask_u8[max(0, fy1):min(H, fy2), max(0, fx1):min(W, fx2)]
        if int(cv2.countNonZero(face_roi_mask)) > 0:
            if used_fallback_box:
                # NEVER commit unmasked fallback box with live face!
                fallback_face_quarantine = True
                ex, ey = int(0.25 * (fx2 - fx1)), int(0.28 * (fy2 - fy1))
                cv2.ellipse(
                    mask_u8,
                    ((fx1 + fx2) // 2, (fy1 + fy2) // 2),
                    ((fx2 - fx1) // 2 + ex, (fy2 - fy1) // 2 + ey),
                    0, 0, 360, 0, thickness=-1
                )
                excised_bystander_faces += 1
            elif strictly_interior:
                printed_portrait_flag = True
            else:
                ex, ey = int(0.22 * (fx2 - fx1)), int(0.26 * (fy2 - fy1))
                cv2.ellipse(
                    mask_u8,
                    ((fx1 + fx2) // 2, (fy1 + fy2) // 2),
                    ((fx2 - fx1) // 2 + ex, (fy2 - fy1) // 2 + ey),
                    0, 0, 360, 0, thickness=-1
                )
                excised_bystander_faces += 1

    bg_slate = np.full_like(full_bgr, (23, 18, 16), dtype=np.uint8)
    soft_alpha = cv2.GaussianBlur(mask_u8, (3, 3), 0).astype(np.float32) / 255.0
    masked_full = (full_bgr.astype(np.float32) * soft_alpha[..., None] +
                   bg_slate.astype(np.float32) * (1.0 - soft_alpha[..., None])).astype(np.uint8)

    heavy_blur = (cv2.GaussianBlur(full_bgr, (55, 55), 28).astype(np.float32) * 0.50).astype(np.uint8)
    locator_bgr = (full_bgr.astype(np.float32) * soft_alpha[..., None] +
                   heavy_blur.astype(np.float32) * (1.0 - soft_alpha[..., None])).astype(np.uint8)
    cnts_loc, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(locator_bgr, cnts_loc, -1, (110, 245, 160), 2, lineType=cv2.LINE_AA)

    cnts, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    homography_applied = False
    tilt_deg = 0.0
    if cnts:
        all_pts = np.vstack(cnts)
        hull = cv2.convexHull(all_pts)
        hull_area = max(1.0, cv2.contourArea(hull))
        peri = cv2.arcLength(hull, True)
        approx = None
        for eps_mul in [0.02, 0.035, 0.05, 0.07]:
            cand = cv2.approxPolyDP(hull, eps_mul * peri, True)
            if len(cand) == 4 and cv2.contourArea(cand) >= 0.76 * hull_area:
                approx = cand.reshape(4, 2).astype(np.float32)
                break
        if approx is None:
            rect = cv2.minAreaRect(hull)
            box_pts = cv2.boxPoints(rect).astype(np.float32)
            if hull_area / max(1.0, rect[1][0] * rect[1][1]) >= 0.68:
                approx = box_pts

        if approx is not None:
            quad = order_quad_points(approx)
            top_vec = quad[1] - quad[0]
            tilt_deg = float(math.degrees(math.atan2(top_vec[1], top_vec[0])))
            w_top, w_bot = np.linalg.norm(quad[1] - quad[0]), np.linalg.norm(quad[2] - quad[3])
            h_left, h_right = np.linalg.norm(quad[3] - quad[0]), np.linalg.norm(quad[2] - quad[1])
            dst_w, dst_h = int(round(max(w_top, w_bot))), int(round(max(h_left, h_right)))
            skew_ratio = min(w_top, w_bot) / max(1.0, max(w_top, w_bot))
            if dst_w >= 48 and dst_h >= 36 and abs(tilt_deg) <= 45.0 and skew_ratio >= 0.42:
                if abs(tilt_deg) >= 2.2 or skew_ratio <= 0.94:
                    dst_quad = np.array([[0, 0], [dst_w - 1, 0], [dst_w - 1, dst_h - 1], [0, dst_h - 1]], dtype=np.float32)
                    M = cv2.getPerspectiveTransform(quad, dst_quad)
                    card_bgr = cv2.warpPerspective(
                        masked_full, M, (dst_w, dst_h),
                        flags=cv2.INTER_CUBIC,
                        borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(23, 18, 16)
                    )
                    homography_applied = True

    if not homography_applied:
        ys, xs = np.where(mask_u8 > 0)
        if len(xs) > 10:
            cx1, cy1, cx2, cy2 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        else:
            cx1, cy1, cx2, cy2 = x1, y1, x2, y2
        card_bgr = masked_full[cy1:cy2, cx1:cx2].copy()

    ch, cw = card_bgr.shape[:2]
    max_dim = max(ch, cw)
    if max_dim > 640:
        sc = 640.0 / max_dim
        card_bgr = cv2.resize(card_bgr, (int(round(cw * sc)), int(round(ch * sc))), interpolation=cv2.INTER_AREA)
    elif 0 < max_dim < 180:
        sc = min(2.0, 220.0 / max_dim)
        card_bgr = cv2.resize(card_bgr, (int(round(cw * sc)), int(round(ch * sc))), interpolation=cv2.INTER_CUBIC)

    card_gray = cv2.cvtColor(card_bgr, cv2.COLOR_BGR2GRAY)
    residual_faces = len(detect_faces_all(card_gray, face_cascades))
    locator_small = cv2.resize(locator_bgr, (640, int(round(640 * H / W))), interpolation=cv2.INTER_AREA)

    return {
        "card_bgr": card_bgr,
        "locator_bgr": locator_small,
        "homography_applied": homography_applied,
        "tilt_deg": round(tilt_deg, 2),
        "used_fallback_box": used_fallback_box,
        "fallback_face_quarantine": fallback_face_quarantine,
        "excised_bystander_faces": excised_bystander_faces,
        "printed_portrait_flag": printed_portrait_flag,
        "residual_face_detections_on_card": int(residual_faces),
        "mask_pixel_area": int(cv2.countNonZero(mask_u8)),
    }


def build_tracklets(frame_detections, sample_dt):
    active, finished, next_tid = [], [], 1
    for f_info in frame_detections:
        t = f_info["timestamp_sec"]
        W, H = f_info["width"], f_info["height"]
        diag = math.hypot(W, H)
        still_active = []
        for tr in active:
            if t - tr["last_t"] > sample_dt * 3.1:
                finished.append(tr)
            else:
                still_active.append(tr)
        active = still_active

        used_tr = set()
        for d in f_info["detections"]:
            best_tr, best_sim = None, -1.0
            bx1, by1, bx2, by2 = d["box"]
            cx, cy = 0.5 * (bx1 + bx2), 0.5 * (by1 + by2)
            area = max(1.0, (bx2 - bx1) * (by2 - by1))

            for idx, tr in enumerate(active):
                if idx in used_tr:
                    continue
                lb = tr["last_box"]
                lcx, lcy = 0.5 * (lb[0] + lb[2]), 0.5 * (lb[1] + lb[3])
                larea = max(1.0, (lb[2] - lb[0]) * (lb[3] - lb[1]))
                iou = box_iou(d["box"], lb)
                dist_norm = math.hypot(cx - lcx, cy - lcy) / diag
                area_ratio = min(area, larea) / max(area, larea)
                hist_sim = float(np.dot(d["hist"], tr["last_hist"]))
                if (iou >= 0.14 or (dist_norm <= 0.26 and area_ratio >= 0.40)) and hist_sim >= 0.66:
                    sim = iou * 1.5 + hist_sim - dist_norm
                    if sim > best_sim:
                        best_sim, best_tr = sim, idx

            if best_tr is not None:
                tr = active[best_tr]
                used_tr.add(best_tr)
                tr["last_t"], tr["last_box"], tr["last_hist"] = t, d["box"], d["hist"]
                tr["observations"].append({**d, "timestamp_sec": t, "frame_path": f_info["frame_path"]})
            else:
                active.append({
                    "tracklet_id": next_tid,
                    "start_t": t,
                    "last_t": t,
                    "last_box": d["box"],
                    "last_hist": d["hist"],
                    "width": W,
                    "height": H,
                    "observations": [{**d, "timestamp_sec": t, "frame_path": f_info["frame_path"]}],
                })
                next_tid += 1
    finished.extend(active)
    return finished


def main():
    t_start = time.time()
    device = "mps" if torch.backends.mps.is_available() else "cpu"

    haar_dir = cv2.data.haarcascades
    face_cascades = [
        ("frontal", cv2.CascadeClassifier(os.path.join(haar_dir, "haarcascade_frontalface_default.xml"))),
        ("frontal_alt2", cv2.CascadeClassifier(os.path.join(haar_dir, "haarcascade_frontalface_alt2.xml"))),
        ("profile", cv2.CascadeClassifier(os.path.join(haar_dir, "haarcascade_profileface.xml"))),
    ]

    # --- STAGE 1: GROUNDING-DINO-TINY ONLY ON MPS ---
    print(f"[SCION-ICE Stage 1/4] Loading GroundingDINO-Tiny on {device}...")
    gd_proc = GroundingDinoProcessor.from_pretrained(
        GD_TINY_PATH, size={"shortest_edge": 544, "longest_edge": 960}
    )
    gd_model = GroundingDinoForObjectDetection.from_pretrained(GD_TINY_PATH).to(device).eval()

    all_candidates = []

    print("[SCION-ICE] Scanning 7 Rank-2 platform thumbnails...")
    for tf in sorted(glob.glob(str(THUMBS_DIR / "*.*"))):
        vid = Path(tf).stem
        pil_img = Image.open(tf).convert("RGB")
        bgr_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        H, W = bgr_img.shape[:2]
        inputs = gd_proc(images=pil_img, text=PROMPT, return_tensors="pt").to(device)
        with torch.no_grad():
            out = gd_model(**inputs)
        res = gd_proc.post_process_grounded_object_detection(
            out, inputs.input_ids, threshold=0.25, text_threshold=0.20, target_sizes=[(H, W)]
        )[0]
        raw_dets = []
        for box, score, label in zip(res["boxes"].cpu().tolist(), res["scores"].cpu().tolist(), res["text_labels"]):
            bw, bh = box[2] - box[0], box[3] - box[1]
            area = bw * bh
            if area < 1800 or area > 0.72 * W * H or bw / max(1.0, bh) > 7.0 or bw / max(1.0, bh) < 0.16:
                continue
            crop = bgr_img[max(0, int(box[1])):min(H, int(box[3])), max(0, int(box[0])):min(W, int(box[2]))]
            sharp = compute_sharpness(crop)
            raw_dets.append({
                "box": box, "score": float(score), "label": label,
                "sharpness": sharp, "area_frac": area / (W * H),
                "quality": float(score) * math.log1p(sharp),
            })
        kept = nms_boxes(raw_dets)
        print(f"  Thumbnail {vid}: {len(kept)} signs")
        for d in kept:
            all_candidates.append({
                "video_id": vid, "is_thumbnail": True, "frame_path": tf,
                "start_sec": 0.0, "end_sec": 0.0, "peak_sec": 0.0, "duration_sec": 0.0,
                "obs_count": 1, "box": d["box"], "det_score": round(d["score"], 4),
                "det_label": d["label"], "sharpness": round(d["sharpness"], 1),
                "area_frac": round(d["area_frac"], 5), "screen_area_integral": round(d["area_frac"], 5),
                "quality": round(d["quality"], 4), "width": W, "height": H,
            })

    video_sources = [
        ("LHc-RmcH8DQ", 6.0, 1, 75),  # Jan 30 89-view 28m citizen walk (1 frame / 6s)
        ("VbA8iNi7Sag", 5.0, 1, 30),  # Jan 30 FREEDOMNEWS raw stringer (1 frame / 5s)
        ("g7Sa5wSm6S0", 2.0, 1, 22),  # Jan 30 CBS NY broadcast cut (1 frame / 2s)
        ("kU1iXcCsTJc", 2.0, 1, 22),  # Jan 30 PIX11 framing package (1 frame / 2s)
        ("jsqgg0PGQqY", 2.0, 1, 22),  # Jan 8 NY Post tabloid cut (1 frame / 2s)
    ]

    for vid, base_dt, stride, cap in video_sources:
        fdir = FRAMES_DIR / vid
        all_fps = sorted(glob.glob(str(fdir / "f_*.jpg")))
        indexed_fps = [(idx, all_fps[idx]) for idx in range(0, len(all_fps), stride)]
        eff_dt = base_dt * stride
        if not indexed_fps:
            print(f"  WARNING: No frames found for {vid}")
            continue
        print(f"[SCION-ICE] Scanning {vid} ({len(indexed_fps)} frames, dt={eff_dt}s)...")
        t_v = time.time()
        frame_detections = []
        batch_size = 4

        for b_start in range(0, len(indexed_fps), batch_size):
            chunk = indexed_fps[b_start:b_start + batch_size]
            pil_batch = [Image.open(p).convert("RGB") for _, p in chunk]
            sizes = [(im.height, im.width) for im in pil_batch]
            inputs = gd_proc(images=pil_batch, text=[PROMPT] * len(pil_batch), return_tensors="pt").to(device)
            with torch.no_grad():
                out = gd_model(**inputs)
            results = gd_proc.post_process_grounded_object_detection(
                out, inputs.input_ids, threshold=0.29, text_threshold=0.22, target_sizes=sizes
            )
            del inputs, out

            for (orig_idx, fp), pil_im, res in zip(chunk, pil_batch, results):
                ts = round(orig_idx * base_dt, 2)
                W, H = pil_im.width, pil_im.height
                bgr_im = None
                raw_dets = []
                for box, score, label in zip(res["boxes"].cpu().tolist(), res["scores"].cpu().tolist(), res["text_labels"]):
                    bw, bh = box[2] - box[0], box[3] - box[1]
                    area = bw * bh
                    min_area = 3600 if vid in ("LHc-RmcH8DQ", "VbA8iNi7Sag") else 3000
                    if area < min_area or area > 0.62 * W * H:
                        continue
                    ar = bw / max(1.0, bh)
                    if ar > 6.5 or ar < 0.18:
                        continue
                    if bgr_im is None:
                        bgr_im = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
                    x1, y1, x2, y2 = max(0, int(box[0])), max(0, int(box[1])), min(W, int(box[2])), min(H, int(box[3]))
                    crop = bgr_im[y1:y2, x1:x2]
                    sharp = compute_sharpness(crop)
                    if sharp < 38.0:
                        continue
                    margin_ok = (x1 > 6 and y1 > 6 and x2 < W - 6 and y2 < H - 6)
                    quality = float(score) * ((area / (W * H)) ** 0.35) * math.log1p(sharp) * (1.30 if margin_ok else 0.85)
                    raw_dets.append({
                        "box": box, "score": float(score), "label": label,
                        "sharpness": sharp, "area_frac": area / (W * H),
                        "quality": quality, "hist": color_hist_vec(crop),
                    })
                frame_detections.append({
                    "frame_path": fp, "timestamp_sec": ts,
                    "width": W, "height": H, "detections": nms_boxes(raw_dets),
                })

            if (b_start // batch_size) % 8 == 0:
                free_mps()
            if (b_start // batch_size) % 25 == 0 and b_start > 0:
                print(f"    {vid}: {b_start}/{len(indexed_fps)} frames ({time.time()-t_v:.1f}s)")

        tracklets = build_tracklets(frame_detections, eff_dt)
        valid_tr = []
        for tr in tracklets:
            obs = tr["observations"]
            best_obs = max(obs, key=lambda o: o["quality"])
            if vid == "LHc-RmcH8DQ":
                if len(obs) >= 2 or (best_obs["score"] >= 0.38 and best_obs["area_frac"] >= 0.018 and best_obs["sharpness"] >= 85.0):
                    valid_tr.append((tr, best_obs))
            else:
                if best_obs["score"] >= 0.34 and best_obs["area_frac"] >= 0.014:
                    valid_tr.append((tr, best_obs))

        valid_tr = sorted(valid_tr, key=lambda item: -item[1]["quality"])
        valid_tr = sorted(valid_tr[:cap], key=lambda item: item[0]["start_t"])

        print(f"  {vid}: {len(tracklets)} raw tracklets -> {len(valid_tr)} collapsed peak tracklets ({time.time()-t_v:.1f}s)")
        for tr, best_obs in valid_tr:
            obs = tr["observations"]
            dur = round((tr["last_t"] - tr["start_t"]) + eff_dt, 2)
            area_int = round(sum(o["area_frac"] * eff_dt for o in obs), 5)
            all_candidates.append({
                "video_id": vid, "is_thumbnail": False, "frame_path": best_obs["frame_path"],
                "start_sec": tr["start_t"], "end_sec": round(tr["last_t"] + eff_dt, 2),
                "peak_sec": best_obs["timestamp_sec"], "duration_sec": dur, "obs_count": len(obs),
                "box": best_obs["box"], "det_score": round(best_obs["score"], 4),
                "det_label": best_obs["label"], "sharpness": round(best_obs["sharpness"], 1),
                "area_frac": round(best_obs["area_frac"], 5), "screen_area_integral": area_int,
                "quality": round(best_obs["quality"], 4), "width": tr["width"], "height": tr["height"],
            })

    del gd_model, gd_proc
    free_mps()
    print(f"[SCION-ICE Stage 2/4] GroundingDINO unloaded. Running SAM polygon masking + Homography on {len(all_candidates)} peak sightings...")

    sam_proc = SamProcessor.from_pretrained(SAM_PATH)
    sam_model = SamModel.from_pretrained(SAM_PATH).to(device).eval()

    by_frame = {}
    for idx, c in enumerate(all_candidates):
        by_frame.setdefault(c["frame_path"], []).append((idx, c))

    cards_meta = [None] * len(all_candidates)
    t_sam = time.time()
    for f_i, (fp, items) in enumerate(by_frame.items()):
        pil_im = Image.open(fp).convert("RGB")
        full_bgr = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
        boxes = [[it[1]["box"] for it in items]]
        sam_in = sam_proc(pil_im, input_boxes=boxes, return_tensors="pt")
        sam_in_dev = {
            k: (v.to(device, dtype=torch.float32) if torch.is_tensor(v) and v.is_floating_point()
                else (v.to(device) if torch.is_tensor(v) else v))
            for k, v in sam_in.items()
        }
        with torch.no_grad():
            sam_out = sam_model(**sam_in_dev)
        masks_list = sam_proc.image_processor.post_process_masks(
            sam_out.pred_masks.cpu(), sam_in["original_sizes"].cpu(), sam_in["reshaped_input_sizes"].cpu()
        )[0]
        ious = sam_out.iou_scores.cpu()[0]
        del sam_in_dev, sam_out

        for local_k, (global_idx, cand) in enumerate(items):
            best_m_idx = int(torch.argmax(ious[local_k]).item())
            bmask = masks_list[local_k, best_m_idx].numpy()
            sam_iou = float(ious[local_k, best_m_idx].item())

            res = dewarp_and_mask_sign(full_bgr, cand["box"], bmask, face_cascades)
            cid = f"ICE_{global_idx + 1:04d}"
            card_rel = f"cards/{cid}.webp"
            loc_rel = f"locators/{cid}_loc.webp"
            cv2.imwrite(str(RUN_DIR / card_rel), res["card_bgr"], [cv2.IMWRITE_WEBP_QUALITY, 88])
            cv2.imwrite(str(RUN_DIR / loc_rel), res["locator_bgr"], [cv2.IMWRITE_WEBP_QUALITY, 80])

            cards_meta[global_idx] = {
                "card_id": cid, **cand, "sam_iou": round(sam_iou, 4),
                "card_path": card_rel, "locator_path": loc_rel,
                "card_bytes": os.path.getsize(RUN_DIR / card_rel),
                "card_w": int(res["card_bgr"].shape[1]), "card_h": int(res["card_bgr"].shape[0]),
                "homography_applied": res["homography_applied"], "tilt_deg": res["tilt_deg"],
                "used_fallback_box": res["used_fallback_box"],
                "fallback_face_quarantine": res["fallback_face_quarantine"],
                "excised_bystander_faces": res["excised_bystander_faces"],
                "printed_portrait_flag": res["printed_portrait_flag"],
                "residual_face_detections_on_card": res["residual_face_detections_on_card"],
                "mask_pixel_area": res["mask_pixel_area"],
            }
        if (f_i + 1) % 16 == 0:
            free_mps()
        if (f_i + 1) % 40 == 0:
            print(f"    SAM + Homography: {f_i + 1}/{len(by_frame)} frames ({time.time()-t_sam:.1f}s)")

    del sam_model, sam_proc
    free_mps()
    print(f"[SCION-ICE Stage 3/4] SAM unloaded. Computing CLIP embeddings across {len(cards_meta)} SignCards...")

    clip_proc = CLIPProcessor.from_pretrained(CLIP_PATH)
    clip_model = CLIPModel.from_pretrained(CLIP_PATH).to(device).eval()

    embs = []
    for i in range(0, len(cards_meta), 24):
        batch_cards = [Image.open(RUN_DIR / m["card_path"]).convert("RGB") for m in cards_meta[i:i + 24]]
        c_in = clip_proc(images=batch_cards, return_tensors="pt").to(device)
        with torch.no_grad():
            feat = clip_model.get_image_features(**c_in)
            feat = feat / feat.norm(dim=-1, keepdim=True)
        embs.append(feat.cpu().numpy())
    del clip_model, clip_proc
    free_mps()
    emb_mat = np.vstack(embs) if embs else np.zeros((0, 512), dtype=np.float32)

    kept_indices = []
    sim_all = emb_mat @ emb_mat.T if len(cards_meta) > 0 else np.zeros((0, 0))
    merged_into = {}
    order_by_qual = sorted(
        range(len(cards_meta)),
        key=lambda k: -(cards_meta[k]["quality"] + (10.0 if cards_meta[k]["is_thumbnail"] else 0.0))
    )

    for idx in order_by_qual:
        if idx in merged_into:
            continue
        m = cards_meta[idx]
        m["all_sighting_windows"] = [[m["start_sec"], m["end_sec"]]]
        kept_indices.append(idx)
        if m["is_thumbnail"]:
            continue
        for other in order_by_qual:
            if other == idx or other in merged_into:
                continue
            mo = cards_meta[other]
            if mo["video_id"] == m["video_id"] and not mo["is_thumbnail"]:
                if float(sim_all[idx, other]) >= 0.925:
                    merged_into[other] = idx
                    m["all_sighting_windows"].append([mo["start_sec"], mo["end_sec"]])
                    m["duration_sec"] = round(m["duration_sec"] + mo["duration_sec"], 2)
                    m["obs_count"] += mo["obs_count"]

    # Remove unkept card files so cards/ only holds canonical slots
    kept_set = set(kept_indices)
    for idx, m in enumerate(cards_meta):
        if idx not in kept_set:
            for rel in (m["card_path"], m["locator_path"]):
                p = RUN_DIR / rel
                if p.exists():
                    p.unlink()

    kept_indices = sorted(kept_indices)
    cards_meta = [cards_meta[i] for i in kept_indices]
    emb_mat = emb_mat[kept_indices]
    for m in cards_meta:
        m["all_sighting_windows"] = sorted(m["all_sighting_windows"])

    print(f"[SCION-ICE Stage 4/4] Intra-video dedupe -> {len(cards_meta)} canonical SignCards. Running SIFT + RANSAC triangulation...")
    sift = cv2.SIFT_create(nfeatures=600)
    kps_descs = []
    for m in cards_meta:
        gray = cv2.cvtColor(cv2.imread(str(RUN_DIR / m["card_path"])), cv2.COLOR_BGR2GRAY)
        kps_descs.append(sift.detectAndCompute(gray, None))

    N = len(cards_meta)
    sim_mat = emb_mat @ emb_mat.T if N > 0 else np.zeros((0, 0))
    physical_edges, template_edges = [], []
    bf = cv2.BFMatcher(cv2.NORM_L2)

    for i in range(N):
        for j in range(i + 1, N):
            csim = float(sim_mat[i, j])
            if csim < 0.72:
                continue
            kp1, des1 = kps_descs[i]
            kp2, des2 = kps_descs[j]
            inliers, inlier_ratio = 0, 0.0
            if des1 is not None and des2 is not None and len(kp1) >= 10 and len(kp2) >= 10:
                matches = bf.knnMatch(des1, des2, k=2)
                good = [p[0] for p in matches if len(p) == 2 and p[0].distance < 0.74 * p[1].distance]
                if len(good) >= 10:
                    pts1 = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
                    pts2 = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
                    M_hom, mask_h = cv2.findHomography(pts1, pts2, cv2.RANSAC, 4.5)
                    if M_hom is not None and mask_h is not None:
                        det_val = abs(np.linalg.det(M_hom[:2, :2]))
                        if 0.12 <= det_val <= 8.5:
                            inliers = int(mask_h.ravel().sum())
                            inlier_ratio = inliers / max(1, len(good))

            cross_camera = cards_meta[i]["video_id"] != cards_meta[j]["video_id"]
            same_day = (
                FEED_META.get(cards_meta[i]["video_id"], {}).get("date")
                == FEED_META.get(cards_meta[j]["video_id"], {}).get("date")
            )
            if inliers >= 10 and inlier_ratio >= 0.30:
                physical_edges.append({
                    "card_a": cards_meta[i]["card_id"], "card_b": cards_meta[j]["card_id"],
                    "video_a": cards_meta[i]["video_id"], "video_b": cards_meta[j]["video_id"],
                    "is_thumb_a": cards_meta[i]["is_thumbnail"], "is_thumb_b": cards_meta[j]["is_thumbnail"],
                    "t_a": cards_meta[i]["peak_sec"], "t_b": cards_meta[j]["peak_sec"],
                    "cross_camera": cross_camera, "same_day": same_day,
                    "ransac_inliers": inliers, "inlier_ratio": round(inlier_ratio, 3),
                    "clip_cosine": round(csim, 4),
                })
            elif csim >= 0.84:
                template_edges.append({
                    "card_a": cards_meta[i]["card_id"], "card_b": cards_meta[j]["card_id"],
                    "video_a": cards_meta[i]["video_id"], "video_b": cards_meta[j]["video_id"],
                    "cross_camera": cross_camera, "same_day": same_day,
                    "clip_cosine": round(csim, 4), "ransac_inliers": inliers,
                })

    for m in cards_meta:
        fmeta = FEED_META.get(m["video_id"], {})
        views = fmeta.get("views") or 0
        vid_dur = max(1.0, float(fmeta.get("duration_sec") or 1.0))
        m["source_views"] = views
        m["source_modality"] = fmeta.get("modality", "unknown")
        m["source_channel"] = fmeta.get("channel", "")
        m["source_date"] = fmeta.get("date", "2026-01-30")
        m["is_broadcast_feed"] = bool(fmeta.get("is_broadcast", False))
        m["view_weighted_impressions"] = (
            float(views) if m["is_thumbnail"] else round(float(views) * (m["duration_sec"] / vid_dur), 2)
        )

    out_graph = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "runtime_sec": round(time.time() - t_start, 2),
        "total_cards": len(cards_meta),
        "anchor_video_cards": sum(1 for m in cards_meta if m["video_id"] == "LHc-RmcH8DQ" and not m["is_thumbnail"]),
        "sibling_video_cards": sum(1 for m in cards_meta if m["video_id"] != "LHc-RmcH8DQ" and not m["is_thumbnail"]),
        "thumbnail_cards": sum(1 for m in cards_meta if m["is_thumbnail"]),
        "cross_camera_physical_edges": sum(1 for e in physical_edges if e["cross_camera"]),
        "total_physical_edges": len(physical_edges),
        "total_template_edges": len(template_edges),
        "bystander_faces_excised": sum(m["excised_bystander_faces"] for m in cards_meta),
        "fallback_face_quarantined": sum(1 for m in cards_meta if m["fallback_face_quarantine"]),
        "cards": cards_meta,
        "physical_edges": physical_edges,
        "template_edges": template_edges,
    }

    with open(RUN_DIR / "raw_salvage_graph.json", "w") as f:
        json.dump(out_graph, f, ensure_ascii=False, indent=2)

    print(f"[SCION-ICE] COMPLETE in {out_graph['runtime_sec']}s! Cards: {out_graph['total_cards']} "
          f"(Anchor: {out_graph['anchor_video_cards']}, Siblings: {out_graph['sibling_video_cards']}, Thumbs: {out_graph['thumbnail_cards']}), "
          f"Physical RANSAC edges: {out_graph['total_physical_edges']} (cross-cam: {out_graph['cross_camera_physical_edges']}), "
          f"Template edges: {out_graph['total_template_edges']}, "
          f"Faces excised: {out_graph['bystander_faces_excised']}")


if __name__ == "__main__":
    main()
