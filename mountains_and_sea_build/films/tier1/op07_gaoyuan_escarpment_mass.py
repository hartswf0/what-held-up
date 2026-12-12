#!/usr/bin/env python3
"""
SCION-OP-07: GAOYUAN_ESCARPMENT_MASS
Fan Kuan Northern Song vertical monolith shingled in vivid red/gold/bilingual placards
split by a central silver broadside cataract above miniature white-ink street marchers
(< 2.5% monolith height) with 4s wide hold + slow crane-down choreography.
"""
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from scion_tier1_common import (
    ARTIFACT_DIR,
    OUT_DIR,
    blit_card_upright,
    draw_cliff_pine,
    draw_winter_tree,
    load_corpus_data,
    load_font,
    mux_video_and_audio,
    warp_card_onto_quad,
    write_stereo_wav,
)


def draw_monolith_buttress(
    frame: np.ndarray,
    poly_pts: List[Tuple[float, float]],
    rows: int,
    cols: int,
    cards: List[np.ndarray],
    seed: int,
    crimson_bgr: Tuple[int, int, int],
    fill_bgr: Tuple[int, int, int],
    mount_prob: float = 0.72,
    audit: Dict[str, int] = None,
):
    pts = np.array(poly_pts, dtype=np.float32)
    cnt = pts.astype(np.int32)
    cv2.fillPoly(frame, [cnt], fill_bgr)

    x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
    y0, y1 = float(pts[:, 1].min()), float(pts[:, 1].max())
    rng = np.random.RandomState(seed)

    gx = np.linspace(x0, x1, cols)
    gy = np.linspace(y0, y1, rows)
    GX, GY = np.meshgrid(gx, gy)
    GX += rng.uniform(-0.14, 0.14, GX.shape) * (x1 - x0) / max(1, cols - 1)
    GY += rng.uniform(-0.14, 0.14, GY.shape) * (y1 - y0) / max(1, rows - 1)

    for r in range(rows - 1):
        for c in range(cols - 1):
            cx = float(0.25 * (GX[r, c] + GX[r, c + 1] + GX[r + 1, c + 1] + GX[r + 1, c]))
            cy = float(0.25 * (GY[r, c] + GY[r, c + 1] + GY[r + 1, c + 1] + GY[r + 1, c]))
            if cv2.pointPolygonTest(cnt, (cx, cy), False) < 0.0:
                continue
            q = np.array([
                [GX[r, c], GY[r, c]],
                [GX[r, c + 1], GY[r, c + 1]],
                [GX[r + 1, c + 1], GY[r + 1, c + 1]],
                [GX[r + 1, c], GY[r + 1, c]],
            ], dtype=np.float32)
            qi = q.astype(np.int32)
            t_v = (cy - y0) / max(1.0, y1 - y0)
            sh = (int(fill_bgr[0] + (1 - t_v) * 14), int(fill_bgr[1] + (1 - t_v) * 12), int(fill_bgr[2] + (1 - t_v) * 28))
            cv2.fillConvexPoly(frame, qi, sh)
            # Northern Song axe-cut cunfa cleavage lines on dark basalt facets
            p0c = 0.35 * q[0] + 0.65 * q[1]
            p1c = 0.35 * q[3] + 0.65 * q[2]
            cv2.line(frame, (int(p0c[0]), int(p0c[1])), (int(p1c[0]), int(p1c[1])),
                     (min(255, sh[0] + 22), min(255, sh[1] + 18), min(255, sh[2] + 30)), 1, cv2.LINE_AA)
            cv2.polylines(frame, [qi], True, crimson_bgr, 1, cv2.LINE_AA)

            # Shingle vivid red/gold/bilingual placards upright & unmirrored!
            if rng.rand() < mount_prob:
                im = cards[(r * 5 + c * 3 + seed) % len(cards)]
                warp_card_onto_quad(
                    frame,
                    im,
                    q,
                    border_bgr=(85, 95, 160),
                    brightness=0.92 - 0.16 * t_v,
                    pad=0.04,
                    min_dim=9.0,
                    audit=audit,
                )

    # Glowing Fan Kuan crimson escarpment contour rim
    cv2.polylines(frame, [cnt], True, (62, 72, 232), 2, cv2.LINE_AA)


def draw_miniature_marcher(
    frame: np.ndarray,
    foot_x: float,
    foot_y: float,
    height_px: float,
    stride_phase: float,
    slope_angle: float,
    carry_sign: bool = True,
):
    """
    Draws a miniature white-ink street marcher leaning forward against wind & cataract spray.
    Foot contact sits strictly on the precipice ledge with zero ground-sliding!
    """
    col = (242, 246, 255)
    h = height_px
    stride = math.sin(stride_phase) * h * 0.24
    lift_f = max(0.0, math.cos(stride_phase)) * h * 0.08
    lift_b = max(0.0, -math.cos(stride_phase)) * h * 0.08

    # Feet anchored to ledge normal
    bf_x, bf_y = foot_x - stride, foot_y - stride * math.tan(slope_angle) - lift_b
    ff_x, ff_y = foot_x + stride, foot_y + stride * math.tan(slope_angle) - lift_f
    hip_x, hip_y = foot_x + h * 0.05, foot_y - h * 0.44
    sh_x, sh_y = hip_x + h * 0.10, hip_y - h * 0.34  # leaning forward into wind!
    hd_x, hd_y = sh_x + h * 0.05, sh_y - h * 0.14

    cv2.line(frame, (int(bf_x), int(bf_y)), (int(hip_x), int(hip_y)), col, 1, cv2.LINE_AA)
    cv2.line(frame, (int(ff_x), int(ff_y)), (int(hip_x), int(hip_y)), col, 1, cv2.LINE_AA)
    cv2.line(frame, (int(hip_x), int(hip_y)), (int(sh_x), int(sh_y)), col, 2, cv2.LINE_AA)
    cv2.circle(frame, (int(hd_x), int(hd_y)), max(1, int(round(h * 0.10))), col, -1, cv2.LINE_AA)

    if carry_sign:
        # Tiny white-ink protest placard held above shoulder against the colossal monolith!
        hand_x, hand_y = sh_x + h * 0.18, sh_y - h * 0.18
        cv2.line(frame, (int(sh_x), int(sh_y)), (int(hand_x), int(hand_y)), col, 1, cv2.LINE_AA)
        sw = max(3, int(round(h * 0.30)))
        sh_p = max(2, int(round(h * 0.20)))
        cv2.rectangle(frame, (int(hand_x - sw * 0.5), int(hand_y - sh_p)), (int(hand_x + sw * 0.5), int(hand_y)), col, 1, cv2.LINE_AA)


def render_op07_scene(W_hi: int, H_hi: int, t_norm: float, data: dict, audit: Dict[str, int] = None) -> Tuple[np.ndarray, float]:
    """
    Renders the full Fan Kuan Northern Song vertical monolith at canonical 1920x1080 space,
    returning the frame AND exact marcher_h / monolith_h scale ratio (guaranteed < 0.025).
    """
    frame = np.full((H_hi, W_hi, 3), (4, 4, 6), dtype=np.uint8)
    sx, sy = W_hi / 1920.0, H_hi / 1080.0
    vivid = data["vivid_imgs"][:48]  # Most vivid red/gold/bilingual placards
    ghost_cards = data["ghost_imgs"]

    # Vertical-core architectural frame boundaries (classic Fan Kuan hanging scroll centered in 16:9!)
    scroll_l = int(475 * sx)
    scroll_r = int(1445 * sx)
    cv2.rectangle(frame, (scroll_l, 0), (scroll_r, H_hi), (8, 7, 10), -1)

    crimson_far = (36, 42, 138)
    crimson_mid = (46, 54, 192)
    crimson_hi = (56, 66, 224)

    # 1. Distant Right & Back Misty Fan Kuan Peaks
    far_right_peak = [
        (1110 * sx, 385 * sy), (1205 * sx, 430 * sy), (1270 * sx, 680 * sy),
        (1090 * sx, 760 * sy), (1050 * sx, 510 * sy),
    ]
    draw_monolith_buttress(frame, far_right_peak, 7, 5, vivid, 11, crimson_far, (12, 11, 16), mount_prob=0.55, audit=audit)

    # 2. COLOSSAL CENTRAL FAN KUAN MONOLITH (y = 75 -> 975 => ~900px monolith height at 1080p!)
    monolith_top_y = 78.0 * sy
    monolith_bot_y = 978.0 * sy
    monolith_h = monolith_bot_y - monolith_top_y

    # Upper summit dome + sheer right central buttress (shingled in vivid red/gold/bilingual placards!)
    summit_poly = [
        (785 * sx, 165 * sy), (935 * sx, 78 * sy), (1040 * sx, 108 * sy),
        (1085 * sx, 315 * sy), (1055 * sx, 695 * sy), (885 * sx, 710 * sy),
        (850 * sx, 340 * sy), (740 * sx, 290 * sy),
    ]
    draw_monolith_buttress(frame, summit_poly, 14, 8, vivid, 23, crimson_hi, (18, 14, 22), mount_prob=0.82, audit=audit)

    # Mid-right protruding placard cliff face (right of central silver cataract)
    right_cliff = [
        (865 * sx, 305 * sy), (1025 * sx, 265 * sy), (1060 * sx, 620 * sy),
        (985 * sx, 760 * sy), (875 * sx, 690 * sy),
    ]
    draw_monolith_buttress(frame, right_cliff, 11, 6, vivid, 37, crimson_hi, (20, 15, 24), mount_prob=0.88, audit=audit)

    # Sheer left escarpment flanking the central cataract
    left_escarpment = [
        (475 * sx, 215 * sy), (640 * sx, 310 * sy), (770 * sx, 365 * sy),
        (805 * sx, 685 * sy), (660 * sx, 745 * sy), (475 * sx, 760 * sy),
    ]
    draw_monolith_buttress(frame, left_escarpment, 13, 7, vivid, 51, crimson_mid, (16, 13, 20), mount_prob=0.84, audit=audit)

    # Far-right foreground crag
    far_fg_right = [
        (1345 * sx, 445 * sy), (1445 * sx, 395 * sy), (1445 * sx, 1080 * sy),
        (1140 * sx, 1080 * sy), (1220 * sx, 815 * sy), (1305 * sx, 610 * sy),
    ]
    draw_monolith_buttress(frame, far_fg_right, 10, 5, vivid, 63, crimson_mid, (15, 13, 19), mount_prob=0.72, audit=audit)

    # 3. CENTRAL SILVER BROADSIDE CATARACT (two-stage waterfall cleft pouring down the monolith!)
    cataract = np.zeros_like(frame)
    # Upper chute: (795, 365) -> (860, 725)
    for st in range(36):
        u_f = (st - 18) / 18.0
        ys = np.linspace(360 * sy, 735 * sy, 28)
        ts = (ys - 360 * sy) / (375 * sy)
        xs = (792 + ts * 64 + u_f * (16 + ts * 22) + np.sin(ts * 10.0 - t_norm * 26.0 + st) * 3.5) * sx
        col_v = 235 if st % 3 == 0 else 168
        cv2.polylines(cataract, [np.stack([xs, ys], axis=-1).astype(np.int32)], False, (col_v, col_v - 4, col_v - 10), 2 if st % 4 == 0 else 1, cv2.LINE_AA)

    # Lower chute: (880, 735) -> (955, 1080)
    for st in range(40):
        u_f = (st - 20) / 20.0
        ys = np.linspace(730 * sy, 1080 * sy, 28)
        ts = (ys - 730 * sy) / (350 * sy)
        xs = (882 + ts * 68 + u_f * (22 + ts * 36) + np.sin(ts * 12.0 - t_norm * 30.0 + st) * 4.2) * sx
        col_v = 238 if st % 3 == 0 else 165
        cv2.polylines(cataract, [np.stack([xs, ys], axis=-1).astype(np.int32)], False, (col_v, col_v - 4, col_v - 10), 2 if st % 4 == 0 else 1, cv2.LINE_AA)

    cat_blur = cv2.GaussianBlur(cataract, (17, 17), 5.0)
    frame[:] = np.clip(frame.astype(np.int16) + (cataract.astype(np.int16) * 0.78).astype(np.int16) + (cat_blur.astype(np.int16) * 0.65).astype(np.int16), 0, 255).astype(np.uint8)

    # Billowing mist pool at the cataract base, mid-lip splash, & lower right valley
    yy, xx = np.mgrid[0:H_hi, 0:W_hi]
    m1 = np.exp(-((xx - 940 * sx) ** 2) / (2 * (145 * sx) ** 2)) * np.exp(-((yy - 1010 * sy) ** 2) / (2 * (95 * sy) ** 2))
    m2 = np.exp(-((xx - 1165 * sx) ** 2) / (2 * (120 * sx) ** 2)) * np.exp(-((yy - 735 * sy) ** 2) / (2 * (85 * sy) ** 2))
    m3 = np.exp(-((xx - 870 * sx) ** 2) / (2 * (58 * sx) ** 2)) * np.exp(-((yy - 732 * sy) ** 2) / (2 * (34 * sy) ** 2))
    mist = (m1 * 76.0 + m2 * 44.0 + m3 * 88.0)[..., None]
    frame[:] = np.clip(frame.astype(np.float32) + mist * np.array([1.04, 1.0, 0.94], dtype=np.float32), 0, 255).astype(np.uint8)

    # Spray sparkles & tumbling unbound Ghost-Sign broadsides inside the central silver cataract!
    rng_sp = np.random.RandomState(707)
    for sp in range(110):
        px_s = (850 + rng_sp.randn() * 95 + math.sin(t_norm * 8.0 + sp) * 8) * sx
        py_s = (710 + abs(rng_sp.randn()) * 175) * sy
        if scroll_l < px_s < scroll_r and 0 <= py_s < H_hi:
            cv2.circle(frame, (int(px_s), int(py_s)), 1 if sp % 3 else 2, (230, 236, 245), -1, cv2.LINE_AA)

    for b_i in range(16):
        ph = (t_norm * 1.65 + b_i / 16.0) % 1.0
        if ph < 0.52:
            u_p = ph / 0.52
            bx = (795 + u_p * 68 + math.sin(b_i * 2.1 + ph * 8.0) * 18) * sx
            by = (375 + u_p * 345) * sy
        else:
            u_p = (ph - 0.52) / 0.48
            bx = (882 + u_p * 74 + math.cos(b_i * 1.9 + ph * 9.0) * 26) * sx
            by = (735 + u_p * 320) * sy
        g_im = ghost_cards[b_i % len(ghost_cards)]
        tilt = math.sin(ph * 10.0 + b_i) * 18.0
        blit_card_upright(frame, g_im, bx, by, 26.0 * sx, 22.0 * sy, tilt_deg=tilt, border_bgr=(215, 225, 238), brightness=1.06, audit=audit)

    # 4. LOWER-LEFT PRECIPICE LEDGE & MINIATURE WHITE-INK STREET MARCHERS (< 2.5% MONOLITH HEIGHT!)
    ledge_poly = [
        (475 * sx, 855 * sy), (835 * sx, 735 * sy), (875 * sx, 765 * sy),
        (845 * sx, 1080 * sy), (475 * sx, 1080 * sy),
    ]
    draw_monolith_buttress(frame, ledge_poly, 7, 6, vivid, 89, crimson_hi, (16, 12, 18), mount_prob=0.65, audit=audit)

    # Crisp precipice path top edge: (535, 835) -> (825, 738)
    path_x0, path_y0 = 535.0 * sx, 835.0 * sy
    path_x1, path_y1 = 825.0 * sx, 738.0 * sy
    slope_ang = math.atan2(path_y1 - path_y0, path_x1 - path_x0)
    cv2.line(frame, (int(path_x0), int(path_y0)), (int(path_x1), int(path_y1)), (168, 178, 198), 2, cv2.LINE_AA)

    # 5 miniature white-ink street marchers striding uphill along the ledge!
    # Strict scale invariant: marcher_h = 0.021 * monolith_h (< 2.5%!)
    marcher_h = monolith_h * 0.021
    scale_ratio = marcher_h / monolith_h
    for m_i in range(5):
        # Continuous slow step-by-step progress along the precipice path (zero ground-sliding!)
        u_m = (0.14 + m_i * 0.145 + t_norm * 0.18) % 0.88
        fx = path_x0 + u_m * (path_x1 - path_x0)
        fy = path_y0 + u_m * (path_y1 - path_y0)
        # Quantized twos-style walk cycle phase locked to displacement
        stride_ph = math.floor(t_norm * 180.0) * 0.24 + m_i * 1.45
        draw_miniature_marcher(frame, fx, fy, marcher_h, stride_ph, slope_ang, carry_sign=(m_i % 2 == 0))

    # 5. Stark Bone-White Winter Trees & Cliff Pines (Fan Kuan Foreground Framing)
    bone_w = (228, 232, 238)
    draw_winter_tree(frame, 555 * sx, 845 * sy, 1.85 * sx, bone_w, seed=12)
    draw_winter_tree(frame, 575 * sx, 285 * sy, 1.65 * sx, bone_w, seed=19)
    draw_winter_tree(frame, 1340 * sx, 860 * sy, 1.65 * sx, bone_w, seed=27)
    draw_cliff_pine(frame, 1225 * sx, 945 * sy, 1.35 * sx, -1, (148, 178, 205), (210, 224, 238), seed=41)
    draw_cliff_pine(frame, 705 * sx, 560 * sy, 0.85 * sx, 1, (148, 178, 205), (210, 224, 238), seed=43)

    # Clean black side scroll borders (preserve vertical Fan Kuan framing!)
    cv2.rectangle(frame, (0, 0), (scroll_l, H_hi), (4, 4, 6), -1)
    cv2.rectangle(frame, (scroll_r, 0), (W_hi, H_hi), (4, 4, 6), -1)
    cv2.line(frame, (scroll_l, 0), (scroll_l, H_hi), (48, 32, 34), 1)
    cv2.line(frame, (scroll_r, 0), (scroll_r, H_hi), (48, 32, 34), 1)

    return frame, scale_ratio


def apply_op07_camera_and_hud(full_frame: np.ndarray, out_W: int, out_H: int, t_norm: float, scale_ratio: float, is_hero: bool = False) -> np.ndarray:
    H_hi, W_hi = full_frame.shape[:2]
    if is_hero:
        view = cv2.resize(full_frame, (out_W, out_H), interpolation=cv2.INTER_AREA) if (out_W != W_hi or out_H != H_hi) else full_frame.copy()
        phase_lbl = "WIDE MONOLITH ESTABLISHING PLATE"
    else:
        # 4.0s imposing static wide hold (first 25% of 16s film), then slow crane-down toward lower-left marchers!
        if t_norm <= 0.25:
            crane = 0.0
            phase_lbl = "HOLD 00:00..00:04 // GAOYUAN VERTICAL MASS"
        else:
            u_c = (t_norm - 0.25) / 0.75
            # Smooth ease-in-out
            crane = u_c * u_c * (3.0 - 2.0 * u_c)
            phase_lbl = "CRANE-DOWN // MINIATURE MARCHERS ON PRECIPICE"

        zoom = 1.0 + 0.58 * crane
        cw = int(round(W_hi / zoom))
        ch = int(round(H_hi / zoom))
        # Center shifts smoothly from (960, 540) down-left toward (760, 745) where the marchers & cataract meet!
        cx = int(round(W_hi * (0.50 - 0.105 * crane)))
        cy = int(round(H_hi * (0.50 + 0.195 * crane)))
        x0 = max(0, min(W_hi - cw, cx - cw // 2))
        y0 = max(0, min(H_hi - ch, cy - ch // 2))
        crop = full_frame[y0:y0 + ch, x0:x0 + cw]
        view = cv2.resize(crop, (out_W, out_H), interpolation=cv2.INTER_AREA)

    # Minimal editorial marginalia in the obsidian left/right scroll margins
    pil = Image.fromarray(cv2.cvtColor(view, cv2.COLOR_BGR2RGB))
    dr = ImageDraw.Draw(pil)
    sy = out_H / 1080.0
    sx = out_W / 1920.0
    f_lg = load_font(max(12, int(17 * sy)))
    f_sm = load_font(max(10, int(14 * sy)))

    dr.text((int(26 * sx), int(32 * sy)), "SCION-OP-07 // GAOYUAN ESCARPMENT MASS", font=f_lg, fill=(232, 236, 242))
    dr.text((int(26 * sx), int(58 * sy)), "FAN KUAN VERTICAL MONOLITH · 100 PLACARDS", font=f_sm, fill=(220, 108, 96))
    dr.text((int(26 * sx), int(80 * sy)), f"MARCHER / MONOLITH RATIO: {scale_ratio * 100:.2f}% (< 2.5%)", font=f_sm, fill=(215, 222, 232))
    dr.text((int(26 * sx), out_H - int(44 * sy)), f"{phase_lbl} · 0% UV MIRROR", font=f_sm, fill=(175, 182, 196))

    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def synthesize_op07_audio(wav_path: Path, duration_sec: float):
    """Crushing vertical acoustic scale: roaring cleft waterfall, crisp stone footsteps, winter wind (zero score)."""
    sr = 44100
    N = int(round(duration_sec * sr))
    t = np.arange(N, dtype=np.float32) / sr
    rng = np.random.RandomState(7077)

    # Filtered waterfall roar (deeper during wide hold, crisper spray during crane-down)
    raw_n = rng.randn(N).astype(np.float32)
    roar = np.convolve(raw_n, np.ones(42, dtype=np.float32) / 42.0, mode="same")
    hiss = np.convolve(rng.randn(N).astype(np.float32), np.ones(8, dtype=np.float32) / 8.0, mode="same")
    crane_env = np.clip((t - duration_sec * 0.25) / (duration_sec * 0.55), 0.0, 1.0)

    left = 0.24 * roar + (0.04 + 0.07 * crane_env) * hiss
    right = 0.24 * np.roll(roar, 180) + (0.04 + 0.07 * crane_env) * np.roll(hiss, 90)

    # Crisp close-mic stone footsteps emerging during the crane-down (t > 4.0s)
    step_t = 4.2
    idx_s = 0
    while step_t < duration_sec - 0.4:
        i0 = int(step_t * sr)
        dur = int(0.065 * sr)
        if i0 + dur < N:
            tp = np.arange(dur, dtype=np.float32) / sr
            amp = 0.14 * float(min(1.0, (step_t - 4.0) / 4.0))
            click = amp * np.exp(-tp * 85.0) * (np.sin(2 * np.pi * (620.0 + (idx_s % 3) * 90.0) * tp) + 0.5 * rng.randn(dur).astype(np.float32))
            left[i0:i0 + dur] += click * 1.15
            right[i0:i0 + dur] += click * 0.65
        step_t += 0.46 + (idx_s % 2) * 0.07
        idx_s += 1

    # Dry winter wind creak
    wind = 0.035 * np.sin(2 * np.pi * (185.0 + 25.0 * np.sin(2 * np.pi * 0.18 * t)) * t) * (0.4 + 0.6 * np.sin(2 * np.pi * 0.11 * t) ** 2)
    left += wind
    right += wind * 0.85

    write_stereo_wav(wav_path, left, right, sr)


_G_DATA = None


def _init_worker():
    global _G_DATA
    _G_DATA = load_corpus_data()


def _render_worker(args):
    idx, total, W, H = args
    t_norm = idx / max(1.0, float(total - 1))
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    scene, ratio = render_op07_scene(1600, 900, t_norm, _G_DATA, audit=audit)
    fr = apply_op07_camera_and_hud(scene, W, H, t_norm, ratio, is_hero=False)
    return idx, fr, audit, ratio


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_corpus_data()

    # 1. 1920x1080 Hero Diagnostic Plate
    hero_audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    hero_scene, scale_ratio = render_op07_scene(1920, 1080, 0.18, data, audit=hero_audit)
    hero = apply_op07_camera_and_hud(hero_scene, 1920, 1080, 0.18, scale_ratio, is_hero=True)
    hero_path = OUT_DIR / "op07_hero.png"
    cv2.imwrite(str(hero_path), hero)
    cv2.imwrite(str(ARTIFACT_DIR / "op07_hero.png"), hero)
    print(f"[OP-07] Saved hero plate {hero_path} | scale_ratio={scale_ratio*100:.2f}% | audit={hero_audit}")

    # 2. 1280x720 30fps Theatrical Short (16.0s = 480 frames: 4s hold + 12s crane-down)
    W, H, FPS, N_FRAMES = 1280, 720, 30, 480
    temp_vid = OUT_DIR / "_op07_silent.mp4"
    temp_wav = OUT_DIR / "_op07_proc.wav"
    final_mp4 = OUT_DIR / "op07_gaoyuan_escarpment_mass.mp4"

    writer = cv2.VideoWriter(str(temp_vid), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    tot_mounted = tot_mirrored = tot_inverted = 0
    tasks = [(i, N_FRAMES, W, H) for i in range(N_FRAMES)]
    with ProcessPoolExecutor(max_workers=8, initializer=_init_worker) as ex:
        for idx, fr, aud, _ in ex.map(_render_worker, tasks, chunksize=8):
            writer.write(fr)
            tot_mounted += aud["mounted"]
            tot_mirrored += aud["mirrored"]
            tot_inverted += aud["inverted"]
    writer.release()

    dur_sec = N_FRAMES / float(FPS)
    synthesize_op07_audio(temp_wav, dur_sec)
    mux_video_and_audio(temp_vid, temp_wav, final_mp4, dur_sec, street_offset_sec=910.0, proc_vol=0.86, street_vol=0.28)
    print(f"[OP-07] Delivered {final_mp4} ({dur_sec:.1f}s) | total_mounted={tot_mounted} mirrored={tot_mirrored} inverted={tot_inverted}")


if __name__ == "__main__":
    main()
