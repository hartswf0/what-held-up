#!/usr/bin/env python3
"""
SCION Operator Films Renderer — OP-01, OP-02, OP-03
Renders 3 animated MOUNTAINS AND SEA SCION films (1280x720 @ 30fps, 15s each,
H.264 yuv420p CRF 23, 44.1kHz stereo AAC procedural guqin/muyu/water/wind audio)
plus 1920x1080 hero plates using all 458 real salvaged SignCards & 448 tombstones
(906 conserved slots across all 6 NYC protest corridors, 2020-2026).

Hard Invariants:
- 0% UV mirroring or upside-down inversion on any mounted SignCard (runtime audited).
- Crisp CJK + Latin typography via /System/Library/Fonts/PingFang.ttc.
- Compact GitHub-Pages-ready MP4s (~3-7 MB each) with +faststart.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/gaia/what held up")
OBS_BUNDLE = ROOT / "scion_observatory" / "data" / "observatory_bundle.js"
OUT_DIR = ROOT / "mountains_and_sea_build" / "films" / "op_series"
FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
PINGFANG_FONT = "/System/Library/Fonts/PingFang.ttc"
CJK_FALLBACKS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
]
MENLO_FONT = "/System/Library/Fonts/Menlo.ttc"

# Chronological ordering of all 6 NYC protest corridors (2020-2026)
EPOCH_ORDER = [
    ("oct_2023_antihate_bb", "2020 JAN", "2020 Jan Anti-Hate", "2020.01 反仇恨游行", 124, 44, 80),
    ("jun_2020_floyd_bb", "2020 JUN", "2020 Floyd", "2020.06 弗洛伊德桥", 174, 56, 118),
    ("apr_2021_stop_asian_hate", "2021 APR", "2021 #StopAsianHate", "2021.04 停止仇亚", 146, 101, 45),
    ("oct_2023_gaza_bb", "2023 OCT", "2023 Gaza", "2023.10 加沙停火", 120, 31, 89),
    ("jan_2026_foley_ice", "2026 JAN", "Jan 2026 ICE", "2026.01 反ICE集会", 168, 126, 42),
    ("dec_2026_jacky_cai", "2026 DEC", "Dec 2026 Jacky Cai", "2026.12 布碌仑桥", 174, 100, 74),
]

# Palette constants (BGR for OpenCV)
OBSIDIAN_BGR = (11, 8, 7)
XUAN_RGB = (244, 241, 234)
PARCHMENT_RGB = (212, 204, 188)
CINNABAR_RGB = (224, 58, 46)
CINNABAR_BGR = (46, 58, 224)
VERMILION_BGR = (38, 66, 242)
MINERAL_BLUE_BGR = (92, 66, 36)
OCHRE_BGR = (48, 76, 108)
SILVER_BGR = (232, 238, 244)

_FONT_CACHE: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}


def get_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    key = ("mono" if mono else "cjk", size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = ([MENLO_FONT] + CJK_FALLBACKS) if mono else (CJK_FALLBACKS + [MENLO_FONT])
    for p in paths:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size, index=0)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def load_all_protest_corpus(max_card_dim: int = 280) -> Dict:
    """Loads all 458 surviving SignCards & 448 tombstones across all 6 protests."""
    txt = OBS_BUNDLE.read_text(encoding="utf-8")
    data = json.loads(txt[txt.find("{") : txt.rfind("}") + 1])
    cards = data["cards"]
    tombstones = data["tombstones"]
    runs = data["runs"]

    cards_by_run: Dict[str, List[Dict]] = {e[0]: [] for e in EPOCH_ORDER}
    img_cache: Dict[str, np.ndarray] = {}
    all_loaded: List[Dict] = []

    for c in cards:
        cp = c.get("card_path", "")
        p = (ROOT / "scion_observatory" / cp).resolve() if cp.startswith("..") else (ROOT / cp).resolve()
        im = cv2.imread(str(p))
        if im is None or im.size == 0:
            continue
        h, w = im.shape[:2]
        if max(h, w) > max_card_dim:
            sc = max_card_dim / float(max(h, w))
            im = cv2.resize(im, (max(16, int(w * sc)), max(16, int(h * sc))), interpolation=cv2.INTER_AREA)
        uid = c["uid"]
        img_cache[uid] = im
        rec = {
            "uid": uid,
            "run_id": c["run_id"],
            "card_id": c["card_id"],
            "is_ghost": bool(c.get("is_ghost_sign", False)),
            "s_route": float((c.get("spatial_manifold") or {}).get("s_route_0_1", 0.5)),
            "citations": c.get("historical_citations") or [],
            "img": im,
        }
        if c["run_id"] in cards_by_run:
            cards_by_run[c["run_id"]].append(rec)
        all_loaded.append(rec)

    # Sort each run's cards deterministically by s_route then uid
    for rid in cards_by_run:
        cards_by_run[rid].sort(key=lambda r: (r["s_route"], r["uid"]))

    print(f"[corpus] Loaded {len(all_loaded)}/458 SignCards across {len(runs)} runs ({len(tombstones)} tombstones, 906 total slots)")
    return {
        "runs": runs,
        "cards": all_loaded,
        "cards_by_run": cards_by_run,
        "tombstones": tombstones,
        "img_cache": img_cache,
    }


# =============================================================================
# HARD-INVARIANT UV-SAFE SIGNCARD WARPER (0% MIRRORING, 0% INVERSION)
# =============================================================================
def canonicalize_upright_quad(quad_xy, card_aspect: float, pad: float = 0.04, min_dim: float = 8.0):
    """
    Guarantees screen-space TL, TR, BR, BL with:
    - u_TR > u_TL and u_BR > u_BL (0% horizontal mirror)
    - v_BL > v_TL and v_BR > v_TR (0% upside-down inversion)
    - Card aspect ratio preserved via bilinear inset.
    """
    pts = np.array(quad_xy, dtype=np.float32).reshape(4, 2)
    order_y = np.argsort(pts[:, 1])
    top2 = pts[order_y[:2]]
    bot2 = pts[order_y[2:]]
    tl, tr = top2[np.argsort(top2[:, 0])]
    bl, br = bot2[np.argsort(bot2[:, 0])]

    w_mid = 0.5 * (float(np.linalg.norm(tr - tl)) + float(np.linalg.norm(br - bl)))
    h_mid = 0.5 * (float(np.linalg.norm(bl - tl)) + float(np.linalg.norm(br - tr)))
    if w_mid < min_dim or h_mid < min_dim:
        return None
    cross1 = (tr[0] - tl[0]) * (bl[1] - tl[1]) - (tr[1] - tl[1]) * (bl[0] - tl[0])
    cross2 = (br[0] - tr[0]) * (tl[1] - tr[1]) - (br[1] - tr[1]) * (tl[0] - tr[0])
    if cross1 <= 16.0 or cross2 <= 16.0:
        return None
    if tr[0] <= tl[0] + 1.5 or br[0] <= bl[0] + 1.5:
        return None
    if bl[1] <= tl[1] + 1.5 or br[1] <= tr[1] + 1.5:
        return None

    quad_ar = w_mid / max(1.0, h_mid)
    u0, u1 = pad, 1.0 - pad
    v0, v1 = pad, 1.0 - pad
    eff_ar = (quad_ar * (u1 - u0)) / (v1 - v0)
    target_ar = max(0.30, min(3.4, float(card_aspect)))
    if eff_ar > target_ar * 1.04:
        keep = (target_ar / eff_ar) * (u1 - u0)
        u0, u1 = 0.5 - 0.5 * keep, 0.5 + 0.5 * keep
    elif eff_ar < target_ar * 0.96:
        keep = (eff_ar / target_ar) * (v1 - v0)
        v0, v1 = 0.5 - 0.5 * keep, 0.5 + 0.5 * keep

    def bilerp(uu, vv):
        top_p = (1.0 - uu) * tl + uu * tr
        bot_p = (1.0 - uu) * bl + uu * br
        return (1.0 - vv) * top_p + vv * bot_p

    out = np.array([bilerp(u0, v0), bilerp(u1, v0), bilerp(u1, v1), bilerp(u0, v1)], dtype=np.float32)
    if out[1, 0] <= out[0, 0] or out[2, 0] <= out[3, 0] or out[3, 1] <= out[0, 1] or out[2, 1] <= out[1, 1]:
        return None
    return out


def warp_card_quad(
    frame: np.ndarray,
    card_bgr: np.ndarray,
    raw_quad_xy,
    border_bgr: Optional[Tuple[int, int, int]] = (165, 175, 188),
    brightness: float = 1.0,
    pad: float = 0.04,
    min_dim: float = 8.0,
    audit: Optional[Dict[str, int]] = None,
) -> bool:
    H, W = frame.shape[:2]
    if card_bgr is None or card_bgr.size == 0:
        return False
    ch, cw = card_bgr.shape[:2]
    q = canonicalize_upright_quad(raw_quad_xy, cw / max(1.0, float(ch)), pad=pad, min_dim=min_dim)
    if q is None:
        return False
    if np.any(np.isnan(q)) or np.any(q[:, 0] < -160) or np.any(q[:, 0] > W + 160) or np.any(q[:, 1] < -160) or np.any(q[:, 1] > H + 160):
        return False
    area = cv2.contourArea(q)
    if area < 48 or area > W * H * 0.22:
        return False

    src = np.array([[0, 0], [cw - 1, 0], [cw - 1, ch - 1], [0, ch - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src, q)
    bx, by, bw, bh = cv2.boundingRect(q.astype(np.int32))
    x0, y0 = max(0, bx), max(0, by)
    x1, y1 = min(W, bx + bw), min(H, by + bh)
    if x1 <= x0 or y1 <= y0:
        return False

    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], dtype=np.float64)
    img_use = card_bgr if abs(brightness - 1.0) < 0.03 else np.clip(card_bgr.astype(np.float32) * brightness, 0, 255).astype(np.uint8)
    warped = cv2.warpPerspective(img_use, T @ M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    mask = np.zeros((y1 - y0, x1 - x0), dtype=np.uint8)
    q_loc = (q - np.array([[x0, y0]], dtype=np.float32)).astype(np.int32)
    cv2.fillConvexPoly(mask, q_loc, 255)
    roi = frame[y0:y1, x0:x1]
    roi[mask > 0] = warped[mask > 0]
    if border_bgr is not None:
        cv2.polylines(frame, [q.astype(np.int32)], True, border_bgr, 1, cv2.LINE_AA)

    if audit is not None:
        audit["mounted"] = audit.get("mounted", 0) + 1
        if q[1, 0] <= q[0, 0] or q[2, 0] <= q[3, 0]:
            audit["mirrored"] = audit.get("mirrored", 0) + 1
        if q[3, 1] <= q[0, 1] or q[2, 1] <= q[1, 1]:
            audit["inverted"] = audit.get("inverted", 0) + 1
    return True


def blit_card_upright(
    frame: np.ndarray,
    card_bgr: np.ndarray,
    cx: float,
    cy: float,
    max_w: float,
    max_h: float,
    tilt_deg: float = 0.0,
    border_bgr: Optional[Tuple[int, int, int]] = (175, 185, 198),
    brightness: float = 1.0,
    audit: Optional[Dict[str, int]] = None,
) -> bool:
    ch, cw = card_bgr.shape[:2]
    ar = cw / max(1.0, float(ch))
    w = max_w
    h = w / ar
    if h > max_h:
        h = max_h
        w = h * ar
    hw, hh = 0.5 * w, 0.5 * h
    rad = math.radians(max(-18.0, min(18.0, tilt_deg)))
    ca, sa = math.cos(rad), math.sin(rad)
    corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
    rot = np.stack([corners[:, 0] * ca - corners[:, 1] * sa + cx, corners[:, 0] * sa + corners[:, 1] * ca + cy], axis=-1)
    return warp_card_quad(frame, card_bgr, rot, border_bgr=border_bgr, brightness=brightness, pad=0.0, min_dim=7.0, audit=audit)


def project_3d(pts_xyz: np.ndarray, cam_pos: np.ndarray, pitch_rad: float, yaw_rad: float, W: int, H: int, fov_px: float):
    rel = pts_xyz - cam_pos[None, :]
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    x1 = cy * rel[:, 0] - sy * rel[:, 2]
    z1 = sy * rel[:, 0] + cy * rel[:, 2]
    y1 = rel[:, 1]
    y2 = cp * y1 - sp * z1
    z2 = sp * y1 + cp * z1
    z_safe = np.maximum(0.25, z2)
    u = (W * 0.5) + (x1 / z_safe) * fov_px
    v = (H * 0.5) - (y2 / z_safe) * fov_px
    return u, v, z2


def add_glow_layer(base_bgr: np.ndarray, glow_bgr: np.ndarray, sigma: float = 6.0, strength: float = 0.85):
    k = max(3, int(sigma * 3) | 1)
    blurred = cv2.GaussianBlur(glow_bgr, (k, k), sigma)
    cv2.addWeighted(base_bgr, 1.0, blurred, strength, 0.0, dst=base_bgr)
    cv2.addWeighted(base_bgr, 1.0, glow_bgr, 0.65, 0.0, dst=base_bgr)


def draw_axe_cut_cunfa(frame: np.ndarray, quad_int: np.ndarray, shade_bgr, wire_bgr, seed_val: int, strokes: int = 3):
    cv2.fillConvexPoly(frame, quad_int, shade_bgr)
    q = quad_int.astype(np.float32)
    rng = np.random.RandomState(seed_val & 0xFFFFFFFF)
    for k in range(strokes):
        t0 = max(0.08, min(0.92, (k + 0.55) / (strokes + 0.55) + rng.uniform(-0.07, 0.07)))
        p_top = (1.0 - t0) * q[0] + t0 * q[1]
        p_bot = (1.0 - t0) * q[3] + t0 * q[2]
        p_end = p_top + (p_bot - p_top) * rng.uniform(0.45, 0.92)
        c_col = tuple(min(255, int(v * 1.5) + 10) for v in shade_bgr)
        cv2.line(frame, (int(p_top[0]), int(p_top[1])), (int(p_end[0]), int(p_end[1])), c_col, 1, cv2.LINE_AA)
    if wire_bgr is not None:
        cv2.polylines(frame, [quad_int], True, wire_bgr, 1, cv2.LINE_AA)


# =============================================================================
# PROCEDURAL AUDIO SYNTHESIS (GUQIN / MUYU / TECTONIC / WIND / WATER)
# =============================================================================
def _guqin_pluck(n_samples: int, freq: float, sr: int = 44100, decay: float = 1.8) -> np.ndarray:
    t = np.arange(n_samples, dtype=np.float64) / sr
    # Guqin has warm fundamental + 2nd/3rd/5th harmonics + subtle pitch slide (yin/nao)
    slide = 1.0 + 0.008 * np.exp(-t * 14.0) + 0.0025 * np.sin(2.0 * math.pi * 4.5 * t) * np.exp(-t * 1.1)
    phase = 2.0 * math.pi * freq * np.cumsum(slide) / sr
    sig = (
        0.58 * np.sin(phase) * np.exp(-t / decay)
        + 0.24 * np.sin(2.0 * phase) * np.exp(-t / (decay * 0.58))
        + 0.12 * np.sin(3.0 * phase) * np.exp(-t / (decay * 0.35))
        + 0.06 * np.sin(5.0 * phase) * np.exp(-t / (decay * 0.20))
    )
    attack = np.minimum(1.0, t / 0.012)
    return sig * attack


def _muyu_hit(n_samples: int, freq: float = 520.0, sr: int = 44100) -> np.ndarray:
    t = np.arange(n_samples, dtype=np.float64) / sr
    sig = (
        0.70 * np.sin(2.0 * math.pi * freq * t) * np.exp(-t * 28.0)
        + 0.30 * np.sin(2.0 * math.pi * freq * 1.58 * t) * np.exp(-t * 42.0)
    )
    return sig * np.minimum(1.0, t / 0.002)


def _smooth_noise(n: int, rng: np.random.RandomState, win: int) -> np.ndarray:
    x = rng.randn(n)
    k = np.ones(win, dtype=np.float64) / win
    return np.convolve(x, k, mode="same")


def synth_audio_op01(duration: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """OP-01: Tectonic sub-bass drone + pentatonic guqin sweeps + subtle muyu + paper rustle."""
    N = int(duration * sr)
    t = np.arange(N, dtype=np.float64) / sr
    rng = np.random.RandomState(101)

    # Sub-bass tectonic drone rising across 6 protest ridges
    ridge_env = 0.55 + 0.45 * np.sin(math.pi * (t / duration)) ** 1.3 + 0.18 * np.sin(6.0 * math.pi * t / duration) ** 2
    drone_l = (0.18 * np.sin(2 * math.pi * 55.0 * t) + 0.10 * np.sin(2 * math.pi * 82.41 * t + 0.4)) * ridge_env
    drone_r = (0.18 * np.sin(2 * math.pi * 55.3 * t) + 0.10 * np.sin(2 * math.pi * 82.41 * t)) * ridge_env

    # Dry paper-rustle granular bed
    rustle = _smooth_noise(N, rng, 18) * 0.055 * ridge_env
    left = drone_l + rustle
    right = drone_r + _smooth_noise(N, rng, 20) * 0.055 * ridge_env

    # Pentatonic guqin phrases across the 6 epochs (D pentatonic: D3, E3, G3, A3, B3, D4, E4, A4)
    notes = [
        (0.4, 146.83, -0.45), (1.8, 220.00, 0.30), (3.1, 164.81, -0.25),
        (4.6, 196.00, 0.40), (6.0, 293.66, -0.15), (7.5, 246.94, 0.35),
        (9.0, 220.00, -0.35), (10.6, 329.63, 0.25), (12.1, 293.66, -0.10), (13.4, 146.83, 0.0),
    ]
    for st, freq, pan in notes:
        i0 = int(st * sr)
        ln = min(int(2.8 * sr), N - i0)
        if ln > 0:
            p = _guqin_pluck(ln, freq, sr, decay=1.9) * 0.28
            left[i0 : i0 + ln] += p * (0.5 - 0.35 * pan)
            right[i0 : i0 + ln] += p * (0.5 + 0.35 * pan)

    # Muyu epoch boundary ticks
    for k in range(6):
        i0 = int((0.8 + k * 2.35) * sr)
        ln = min(int(0.25 * sr), N - i0)
        if ln > 0:
            m = _muyu_hit(ln, 480.0 + k * 28.0, sr) * 0.14
            left[i0 : i0 + ln] += m * 0.6
            right[i0 : i0 + ln] += m * 0.6

    fade = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (duration - t) / 1.2)
    return left * fade, right * fade


def synth_audio_op02(duration: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """OP-02: High-altitude cliff wind shear + crystalline hollow tombstone glass chimes + guqin."""
    N = int(duration * sr)
    t = np.arange(N, dtype=np.float64) / sr
    rng = np.random.RandomState(202)

    # Wind shear bed (bandpassed smooth noise modulated slowly)
    w_mod = 0.55 + 0.45 * np.sin(2 * math.pi * 0.14 * t + 0.6)
    wind_l = (_smooth_noise(N, rng, 65) - _smooth_noise(N, rng, 280)) * 0.24 * w_mod
    wind_r = (_smooth_noise(N, rng, 70) - _smooth_noise(N, rng, 260)) * 0.24 * (1.1 - 0.3 * w_mod)

    # Low obsidian bedrock resonance
    sub = 0.14 * np.sin(2 * math.pi * 61.74 * t) * (0.6 + 0.4 * np.sin(math.pi * t / duration))
    left = wind_l + sub
    right = wind_r + sub

    # Hollow tombstone prism harmonics (glassy sine pairs crossing camera)
    prism_hits = [
        (1.1, 659.25, -0.5), (2.9, 783.99, 0.45), (4.8, 880.00, -0.35),
        (6.7, 587.33, 0.5), (8.6, 1046.50, -0.25), (10.5, 783.99, 0.35), (12.4, 659.25, 0.0),
    ]
    for st, freq, pan in prism_hits:
        i0 = int(st * sr)
        ln = min(int(2.2 * sr), N - i0)
        if ln > 0:
            tt = np.arange(ln, dtype=np.float64) / sr
            bell = (
                0.65 * np.sin(2 * math.pi * freq * tt) * np.exp(-tt * 1.8)
                + 0.25 * np.sin(2 * math.pi * freq * 2.01 * tt) * np.exp(-tt * 3.1)
                + 0.10 * np.sin(2 * math.pi * freq * 3.03 * tt) * np.exp(-tt * 4.5)
            ) * np.minimum(1.0, tt / 0.04) * 0.18
            left[i0 : i0 + ln] += bell * (0.5 - 0.4 * pan)
            right[i0 : i0 + ln] += bell * (0.5 + 0.4 * pan)

    # Sparse deep guqin anchors
    for st, freq in [(0.5, 130.81), (4.2, 164.81), (8.0, 196.00), (11.5, 146.83)]:
        i0 = int(st * sr)
        ln = min(int(3.0 * sr), N - i0)
        if ln > 0:
            g = _guqin_pluck(ln, freq, sr, decay=2.2) * 0.24
            left[i0 : i0 + ln] += g * 0.55
            right[i0 : i0 + ln] += g * 0.55

    fade = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (duration - t) / 1.2)
    return left * fade, right * fade


def synth_audio_op03(duration: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """OP-03: Multi-band watershed river & cataract roar + guqin water-drop arpeggios + muyu."""
    N = int(duration * sr)
    t = np.arange(N, dtype=np.float64) / sr
    rng = np.random.RandomState(303)

    # Cataract swell peaking as camera reaches waterfall drop
    cataract_env = 0.40 + 0.60 * np.exp(-((t - duration * 0.62) / (duration * 0.34)) ** 2)
    # Multi-band water: low rumble + mid rush + high foam spray
    rumble_l = _smooth_noise(N, rng, 180) * 0.34 * cataract_env
    rumble_r = _smooth_noise(N, rng, 190) * 0.34 * cataract_env
    rush_l = (_smooth_noise(N, rng, 22) - _smooth_noise(N, rng, 95)) * 0.24 * cataract_env
    rush_r = (_smooth_noise(N, rng, 24) - _smooth_noise(N, rng, 90)) * 0.24 * cataract_env
    spray = (_smooth_noise(N, rng, 5) - _smooth_noise(N, rng, 18)) * 0.08 * cataract_env

    left = rumble_l + rush_l + spray
    right = rumble_r + rush_r + spray * 0.9

    # Cascading guqin pentatonic water arpeggios
    arp = [
        (0.6, 293.66, -0.4), (1.4, 329.63, -0.2), (2.2, 392.00, 0.1), (3.1, 440.00, 0.35),
        (4.3, 587.33, -0.3), (5.2, 440.00, 0.2), (6.1, 392.00, -0.15), (7.0, 329.63, 0.3),
        (8.2, 293.66, -0.25), (9.3, 220.00, 0.25), (10.4, 392.00, -0.1), (11.6, 329.63, 0.2),
        (12.8, 293.66, 0.0),
    ]
    for st, freq, pan in arp:
        i0 = int(st * sr)
        ln = min(int(2.1 * sr), N - i0)
        if ln > 0:
            p = _guqin_pluck(ln, freq, sr, decay=1.4) * 0.24
            left[i0 : i0 + ln] += p * (0.5 - 0.38 * pan)
            right[i0 : i0 + ln] += p * (0.5 + 0.38 * pan)

    # Gentle muyu cadence
    for k in range(8):
        i0 = int((1.0 + k * 1.75) * sr)
        ln = min(int(0.22 * sr), N - i0)
        if ln > 0:
            m = _muyu_hit(ln, 540.0 + (k % 3) * 35.0, sr) * 0.11
            left[i0 : i0 + ln] += m * 0.55
            right[i0 : i0 + ln] += m * 0.55

    fade = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (duration - t) / 1.2)
    return left * fade, right * fade


def write_wav(path: Path, left: np.ndarray, right: np.ndarray, sr: int = 44100):
    pcm = (np.stack([np.clip(left, -0.95, 0.95), np.clip(right, -0.95, 0.95)], axis=-1) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def encode_mp4_with_audio(frames_gen, W: int, H: int, fps: int, wav_path: Path, out_mp4: Path, crf: int = 23):
    """Streams raw BGR frames directly into ffmpeg + muxes stereo AAC audio -> compact GitHub-Pages MP4."""
    cmd = [
        FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0",
        "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", str(crf),
        "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        "-shortest", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for frame in frames_gen:
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret} for {out_mp4}")


# =============================================================================
# OP-01: TEN THOUSAND LI MANIFOLD (千里江山图谱)
# =============================================================================
class Op01ManifoldRenderer:
    def __init__(self, corpus: Dict):
        self.corpus = corpus
        # Grid covering all 6 NYC protest corridors along X (0..54) and Brooklyn Bridge s_route along Z (0..26)
        self.nx = 56
        self.nz = 24
        self.xs = np.linspace(-22.0, 38.0, self.nx)
        self.zs = np.linspace(4.0, 34.0, self.nz)
        self.X, self.Z = np.meshgrid(self.xs, self.zs)  # shape (nz, nx)

        # Monumental Northern Song asymmetric ridge heightfield driven by exact corpus mass per epoch
        # Epoch centers along X: -14, -5, 4, 13, 22, 31
        self.epoch_x = [-14.0, -5.0, 4.0, 13.0, 22.0, 31.0]
        epoch_mass = [e[4] / 174.0 for e in EPOCH_ORDER]  # normalized corpus density
        Y = np.zeros_like(self.X)

        # Central canyon valley winding along Brooklyn Bridge s_route_0_1
        valley_z = 16.5 + 3.8 * np.sin(self.X * 0.14 + 0.5) + 1.8 * np.cos(self.X * 0.27)
        dist_valley = np.abs(self.Z - valley_z)

        for idx, (ex, mass) in enumerate(zip(self.epoch_x, epoch_mass)):
            # Asymmetric Northern Song twin escarpments flanking the valley
            # Back ridge (higher)
            dx_b = self.X - (ex + (idx % 2) * 1.4)
            dz_b = self.Z - (24.5 + 2.2 * math.sin(idx * 1.7))
            # Sharp craggy peak (pow 0.72) rather than smooth Gaussian cone
            r_b = np.sqrt((dx_b / 4.8) ** 2 + (dz_b / 4.2) ** 2 + 0.06)
            peak_b = (6.8 + 4.4 * mass) * np.exp(-r_b ** 1.15)
            # Secondary crag
            dx_c = self.X - (ex - 2.2)
            dz_c = self.Z - (28.0 - 1.5 * math.cos(idx * 2.1))
            r_c = np.sqrt((dx_c / 3.8) ** 2 + (dz_c / 3.4) ** 2 + 0.08)
            peak_c = (4.5 + 2.8 * mass) * np.exp(-r_c ** 1.2)
            # Foreground lower ridge
            dx_f = self.X - (ex + 1.1)
            dz_f = self.Z - (10.2 + 1.6 * math.cos(idx * 1.3))
            r_f = np.sqrt((dx_f / 4.4) ** 2 + (dz_f / 3.2) ** 2 + 0.08)
            peak_f = (3.6 + 2.4 * mass) * np.exp(-r_f ** 1.2)
            Y += peak_b + peak_c + peak_f

        # Carve sharp canyon river trough where white provenance filaments flow
        canyon_mask = np.clip((dist_valley - 1.2) / 3.6, 0.0, 1.0)
        Y = Y * (0.14 + 0.86 * (canyon_mask ** 1.25))
        # Fine geological faceting micro-relief
        Y += 0.42 * np.sin(self.X * 0.85 + self.Z * 0.65) * np.cos(self.X * 0.41 - self.Z * 0.53)
        self.Y = np.maximum(0.0, Y)
        self.valley_z = valley_z

        # Precompute per-quad epoch assignment and deterministic SignCard mapping
        self.quad_cards: Dict[Tuple[int, int], Dict] = {}
        rng = np.random.RandomState(701)
        for iz in range(self.nz - 1):
            for ix in range(self.nx - 1):
                xm = float(self.X[iz, ix])
                # Nearest epoch
                e_idx = int(np.argmin([abs(xm - ex) for ex in self.epoch_x]))
                rid = EPOCH_ORDER[e_idx][0]
                pool = self.corpus["cards_by_run"].get(rid) or self.corpus["cards"]
                # Shingle flanks & mid-upper slopes densely with real upright SignCards
                ym = float(self.Y[iz, ix])
                if 0.30 <= ym <= 10.2 and rng.rand() < 0.70:
                    c_rec = pool[(iz * 17 + ix * 7) % len(pool)]
                    self.quad_cards[(iz, ix)] = (e_idx, c_rec)

        # Precompute mist cloud positions
        rng_m = np.random.RandomState(1101)
        self.mist_pts = np.stack([
            rng_m.uniform(-22, 38, 42),
            rng_m.uniform(1.5, 8.5, 42),
            rng_m.uniform(10.0, 32.0, 42),
        ], axis=-1)

    def render_frame(self, t_norm: float, W: int, H: int, audit: Dict[str, int]) -> np.ndarray:
        frame = np.full((H, W, 3), OBSIDIAN_BGR, dtype=np.uint8)
        glow = np.zeros_like(frame)
        sc = W / 1280.0

        # Smooth camera sweep across all 6 NYC protest corridors (2020 -> Dec 2026)
        # Orbital Northern Song elevation framing the full crimson-wired mountain range inside the obsidian void
        cam_x = -8.5 + t_norm * 28.0
        cam_y = 14.8 + 1.8 * math.sin(t_norm * math.pi)
        cam_z = -14.8 - 1.5 * math.sin(t_norm * math.pi * 0.8)
        cam_pos = np.array([cam_x, cam_y, cam_z], dtype=np.float64)
        pitch = -0.35 - 0.04 * math.sin(t_norm * math.pi)
        yaw = 0.06 * math.cos(t_norm * math.pi)
        fov = 820.0 * sc

        # Deep background ghost peaks (P3)
        bg_x = np.linspace(-30, 50, 90)
        bg_y = 6.5 + 3.8 * np.sin(bg_x * 0.18 + 1.1) ** 2 + 2.4 * np.cos(bg_x * 0.31) ** 2
        bg_pts = np.stack([bg_x, bg_y, np.full_like(bg_x, 42.0)], axis=-1)
        bu, bv, bz = project_3d(bg_pts, cam_pos, pitch, yaw, W, H, fov)
        valid_bg = bz > 1.0
        if np.sum(valid_bg) > 2:
            poly = np.stack([bu[valid_bg], bv[valid_bg]], axis=-1).astype(np.int32)
            cv2.polylines(frame, [poly], False, (34, 42, 48), 1, cv2.LINE_AA)
            # Subtle second ghost ridge
            poly2 = poly.copy()
            poly2[:, 1] += int(18 * sc)
            cv2.polylines(frame, [poly2], False, (22, 28, 34), 1, cv2.LINE_AA)

        # Project full terrain mesh
        pts_flat = np.stack([self.X.ravel(), self.Y.ravel(), self.Z.ravel()], axis=-1)
        U, V, D = project_3d(pts_flat, cam_pos, pitch, yaw, W, H, fov)
        U = U.reshape(self.nz, self.nx)
        V = V.reshape(self.nz, self.nx)
        D = D.reshape(self.nz, self.nx)

        # Collect quads back-to-front (painter's algorithm)
        quads = []
        for iz in range(self.nz - 1):
            for ix in range(self.nx - 1):
                d_mean = 0.25 * (D[iz, ix] + D[iz, ix + 1] + D[iz + 1, ix + 1] + D[iz + 1, ix])
                if d_mean < 1.8 or d_mean > 55.0:
                    continue
                u00, u10, u11, u01 = U[iz, ix], U[iz, ix + 1], U[iz + 1, ix + 1], U[iz + 1, ix]
                if max(u00, u10, u11, u01) < -120 or min(u00, u10, u11, u01) > W + 120:
                    continue
                quads.append((d_mean, iz, ix))
        quads.sort(key=lambda x: x[0], reverse=True)

        # Draw terrain facets, shingled upright SignCards, and crimson longmai ridges
        for d_mean, iz, ix in quads:
            q_xy = np.array([
                [U[iz, ix], V[iz, ix]],
                [U[iz, ix + 1], V[iz, ix + 1]],
                [U[iz + 1, ix + 1], V[iz + 1, ix + 1]],
                [U[iz + 1, ix], V[iz + 1, ix]],
            ], dtype=np.float32)
            q_int = q_xy.astype(np.int32)
            y_avg = 0.25 * (self.Y[iz, ix] + self.Y[iz, ix + 1] + self.Y[iz + 1, ix + 1] + self.Y[iz + 1, ix])
            # Slope lighting for Song shan shui mineral-blue / ochre / Xuan-ink stratification
            dy_dx = self.Y[iz, ix + 1] - self.Y[iz, ix]
            shade = max(0.28, min(1.25, 0.62 + 0.16 * dy_dx + 0.04 * y_avg))
            depth_fade = max(0.22, min(1.0, 1.15 - d_mean / 46.0))

            # Layered mineral-blue on high ridges, warm ochre on mid-slopes, Xuan charcoal in valleys
            if y_avg > 4.2:
                base_col = (
                    int(MINERAL_BLUE_BGR[0] * shade * depth_fade),
                    int(MINERAL_BLUE_BGR[1] * shade * depth_fade),
                    int(MINERAL_BLUE_BGR[2] * shade * depth_fade),
                )
            elif y_avg > 1.8:
                base_col = (
                    int(OCHRE_BGR[0] * 0.55 * shade * depth_fade),
                    int(OCHRE_BGR[1] * 0.55 * shade * depth_fade),
                    int(OCHRE_BGR[2] * 0.55 * shade * depth_fade),
                )
            else:
                v_c = int(26 * shade * depth_fade)
                base_col = (v_c + 4, v_c + 2, v_c)

            # Subtle dark grid wireframe on slopes; glowing crimson longmai on ridges
            is_ridge = y_avg > 3.2
            wire_col = (
                (int(36 * depth_fade), int(42 * depth_fade), int(155 * depth_fade))
                if is_ridge
                else (int(34 * depth_fade), int(38 * depth_fade), int(44 * depth_fade))
            )
            draw_axe_cut_cunfa(frame, q_int, base_col, wire_col, iz * 97 + ix * 31, strokes=2)

            # Shingle real upright SignCards onto slopes!
            card_info = self.quad_cards.get((iz, ix))
            if card_info is not None and d_mean < 36.0:
                _, c_rec = card_info
                bright = max(0.45, min(1.05, depth_fade * (0.72 + 0.25 * shade)))
                bdr = (48, 62, 185) if c_rec["is_ghost"] else (155, 165, 178)
                warp_card_quad(
                    frame, c_rec["img"], q_xy,
                    border_bgr=bdr, brightness=bright, pad=0.06, min_dim=8.0 * sc, audit=audit
                )

            # Glowing crimson longmai ridge crest wires
            if y_avg > 3.8:
                c_inten = min(1.0, (y_avg - 3.6) / 4.5) * depth_fade
                c_col = (int(42 * c_inten), int(64 * c_inten), int(245 * c_inten))
                cv2.polylines(glow, [q_int], True, c_col, max(1, int(round(1.4 * sc))), cv2.LINE_AA)

        # Luminous silver-white provenance valley filaments (braided streams snaking through canyon)
        x_fil = np.linspace(-22.0, 38.0, 180)
        for f_idx in range(5):
            off = (f_idx - 2.0) * 0.55
            z_fil = 16.5 + 3.8 * np.sin(x_fil * 0.14 + 0.5) + 1.8 * np.cos(x_fil * 0.27) + off
            y_fil = 0.22 + 0.08 * np.sin(x_fil * 0.6 + f_idx)
            f_pts = np.stack([x_fil, y_fil, z_fil], axis=-1)
            fu, fv, fd = project_3d(f_pts, cam_pos, pitch, yaw, W, H, fov)
            mask = (fd > 1.2) & (fu > -60) & (fu < W + 60)
            if np.sum(mask) > 2:
                poly = np.stack([fu[mask], fv[mask]], axis=-1).astype(np.int32)
                col = (240, 244, 248) if f_idx == 2 else (170, 190, 205)
                cv2.polylines(glow, [poly], False, col, max(1, int(round((2.0 if f_idx == 2 else 1.1) * sc))), cv2.LINE_AA)
                # Traveling glowing provenance pulses along filament
                for p_k in range(6):
                    frac = (t_norm * 1.4 + p_k / 6.0 + f_idx * 0.13) % 1.0
                    pi = int(frac * (len(x_fil) - 1))
                    if fd[pi] > 1.5 and 0 <= fu[pi] < W and 0 <= fv[pi] < H:
                        cv2.circle(glow, (int(fu[pi]), int(fv[pi])), max(2, int(3.2 * sc)), (255, 255, 255), -1, cv2.LINE_AA)

        # Particulate Xuan mist drifts
        mu, mv, md = project_3d(self.mist_pts, cam_pos, pitch, yaw, W, H, fov)
        mist_layer = np.zeros_like(frame)
        for i in range(len(self.mist_pts)):
            if 4.0 < md[i] < 40.0 and -100 < mu[i] < W + 100:
                rx = int((70 + (i % 5) * 22) * sc * (18.0 / md[i]))
                ry = int((18 + (i % 3) * 8) * sc * (18.0 / md[i]))
                drift_x = int(math.sin(t_norm * 3.0 + i) * 18 * sc)
                cv2.ellipse(mist_layer, (int(mu[i]) + drift_x, int(mv[i])), (max(8, rx), max(4, ry)), 0, 0, 360, (24, 28, 34), -1)
        mist_layer = cv2.GaussianBlur(mist_layer, (41, 21), 16)
        cv2.add(frame, mist_layer, dst=frame)

        # Composite additive glow
        add_glow_layer(frame, glow, sigma=5.5 * sc, strength=0.88)

        # Subtle dark HUD scrims at top & bottom for crisp telemetry legibility
        frame[:int(60 * sc), :] = (frame[:int(60 * sc), :].astype(np.float32) * 0.35).astype(np.uint8)
        frame[H - int(58 * sc):, :] = (frame[H - int(58 * sc):, :].astype(np.float32) * 0.30).astype(np.uint8)

        # HUD (P0) via PIL for crisp CJK + Latin typography
        pil_im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_im)
        f_title = get_font(int(17 * sc), mono=False)
        f_sub = get_font(int(12 * sc), mono=True)
        f_tick = get_font(int(12 * sc), mono=False)

        pad_x = int(34 * sc)
        top_y = int(20 * sc)
        draw.text((pad_x, top_y), "SCION OP-01 // TEN THOUSAND LI MANIFOLD · 千里江山图谱", font=f_title, fill=XUAN_RGB)
        seed_txt = "SEED: 0x7E3F4"
        sw = draw.textlength(seed_txt, font=f_sub)
        draw.text((int(W * 0.62 - sw * 0.5), top_y + int(4 * sc)), seed_txt, font=f_sub, fill=PARCHMENT_RGB)
        s_val = 0.05 + 0.90 * t_norm
        coord_txt = f"S_ROUTE: {s_val:.3f} | 458+448=906"
        cw_t = draw.textlength(coord_txt, font=f_sub)
        draw.text((W - pad_x - int(cw_t), top_y + int(4 * sc)), coord_txt, font=f_sub, fill=PARCHMENT_RGB)
        # Top hairline
        line_y = int(50 * sc)
        draw.line([(pad_x, line_y), (W - pad_x, line_y)], fill=(95, 92, 86), width=1)
        draw.line([(pad_x, line_y), (pad_x + int((W - 2 * pad_x) * t_norm), line_y)], fill=CINNABAR_RGB, width=max(2, int(2.5 * sc)))

        # Bottom 6-epoch timeline ruler (clean non-overlapping labels)
        bot_y = H - int(42 * sc)
        draw.line([(pad_x, bot_y), (W - pad_x, bot_y)], fill=(95, 92, 86), width=1)
        active_idx = min(5, int(t_norm * 6.0))
        short_labels = ["2020 JAN ANTI-HATE", "2020 FLOYD", "2021 #STOPASIANHATE", "2023 GAZA", "JAN 2026 ICE", "DEC 2026 JACKY"]
        for idx, txt in enumerate(short_labels):
            ex_px = pad_x + int((W - 2 * pad_x) * (idx / 5.0))
            is_act = (idx == active_idx)
            t_col = CINNABAR_RGB if is_act else (130, 128, 122)
            draw.line([(ex_px, bot_y - int(8 * sc)), (ex_px, bot_y + int(4 * sc))], fill=t_col, width=2 if is_act else 1)
            tw = draw.textlength(txt, font=f_tick)
            tx = max(pad_x, min(W - pad_x - int(tw), ex_px - int(tw * 0.5)))
            draw.text((tx, bot_y + int(8 * sc)), txt, font=f_tick, fill=XUAN_RGB if is_act else (155, 152, 146))

        # Sweeping cinnabar reticle on bottom ruler
        rx = pad_x + int((W - 2 * pad_x) * t_norm)
        draw.polygon([(rx, bot_y - int(11 * sc)), (rx - int(5 * sc), bot_y - int(2 * sc)), (rx + int(5 * sc), bot_y - int(2 * sc))], fill=CINNABAR_RGB)

        return cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)


# =============================================================================
# OP-02: LONGMAI CLEAVAGE STRATA (龙脉劈理层)
# =============================================================================
class Op02CleavageRenderer:
    def __init__(self, corpus: Dict):
        self.corpus = corpus
        # Escarpment cliff mesh on left/center (X: -14 .. +4.5, Y: 0 .. 18, Z: 6 .. 22)
        # Divided into 6 diagonal geological strata bands corresponding to the 6 protest epochs
        self.nu = 26  # along cliff horizontal
        self.nv = 22  # up cliff vertical
        u_grid = np.linspace(-13.5, 4.2, self.nu)
        v_grid = np.linspace(0.0, 16.5, self.nv)
        U, V = np.meshgrid(u_grid, v_grid)

        # Cliff silhouette drops steeply on the right (+X) toward the promontory pavilion
        cliff_top = 15.8 - 0.16 * (U + 4.0) ** 2 - 2.4 * np.maximum(0.0, U - 0.5) ** 1.3
        Y = np.minimum(V, cliff_top)
        # Stepped axe-cut cleavage Z-profile (tilted strata)
        strata_phase = (Y * 0.42 + U * 0.18)
        Z = (
            13.5
            - 0.35 * U
            + 1.6 * np.sin(U * 0.45 + 0.6)
            + 0.75 * np.floor(strata_phase) * 0.38
            + 0.55 * np.sin(Y * 0.9 + U * 0.7)
        )
        self.X, self.Y, self.Z = U, Y, Z
        self.strata_idx = np.clip((strata_phase * 0.85).astype(int) % 6, 0, 5)

        # Assign real SignCards to cleavage facets per epoch
        self.facet_cards: Dict[Tuple[int, int], Dict] = {}
        rng = np.random.RandomState(702)
        for iv in range(self.nv - 1):
            for iu in range(self.nu - 1):
                if self.Y[iv + 1, iu] - self.Y[iv, iu] < 0.25:
                    continue
                s_id = int(self.strata_idx[iv, iu])
                rid = EPOCH_ORDER[s_id][0]
                pool = self.corpus["cards_by_run"].get(rid) or self.corpus["cards"]
                if rng.rand() < 0.68:
                    self.facet_cards[(iv, iu)] = pool[(iv * 19 + iu * 11) % len(pool)]

        # 3D Extruded Hollow Tombstone Prisms anchored directly to cliff rock vertices (zero floating!)
        self.prisms = []
        rng_p = np.random.RandomState(902)
        for k in range(13):
            iu = int(rng_p.randint(2, self.nu - 3))
            iv = int(rng_p.randint(2, self.nv - 4))
            bx, by, bz = float(self.X[iv, iu]), float(self.Y[iv, iu]), float(self.Z[iv, iu])
            pw = rng_p.uniform(0.58, 1.15)
            ph = rng_p.uniform(1.05, 2.05)
            pd = rng_p.uniform(0.30, 0.62)
            self.prisms.append((bx, by, bz, pw, ph, pd, k))

        # Foreground hero extruded hollow tombstone prism for dramatic occlusion pass
        self.hero_prism = (-1.6, 5.8, 9.2, 1.45, 2.35, 0.48)

        # Wind dust motes drifting out of cleavage faults
        rng_d = np.random.RandomState(1202)
        self.dust = np.stack([
            rng_d.uniform(-11.0, 8.5, 95),
            rng_d.uniform(1.5, 15.5, 95),
            rng_d.uniform(7.5, 16.5, 95),
        ], axis=-1)

    def _draw_wireframe_pavilion(self, frame, glow, cam_pos, pitch, yaw, W, H, fov, sc):
        """Draws the white architectural wireframe Song pavilion grounded on the right promontory ledge."""
        # Promontory flat load-bearing rock ledge at (cx=6.2, cy=4.2, cz=13.4)
        cx, cy, cz = 6.2, 4.2, 13.4
        # Solid dark stone promontory pedestal beneath pavilion (zero floating!)
        ped_top = np.array([
            [cx - 2.6, cy, cz - 2.0], [cx + 2.8, cy, cz - 2.0],
            [cx + 3.0, cy, cz + 2.2], [cx - 2.8, cy, cz + 2.2],
        ])
        ped_bot = np.array([
            [cx - 3.4, cy - 6.0, cz - 2.4], [cx + 3.8, cy - 6.0, cz - 2.4],
            [cx + 4.0, cy - 6.0, cz + 2.8], [cx - 3.6, cy - 6.0, cz + 2.8],
        ])
        all_p = np.vstack([ped_top, ped_bot])
        pu, pv, pd = project_3d(all_p, cam_pos, pitch, yaw, W, H, fov)
        pts2 = np.stack([pu, pv], axis=-1).astype(np.int32)
        # Draw front & side stone cliff faces of promontory
        cv2.fillConvexPoly(frame, np.array([pts2[0], pts2[1], pts2[5], pts2[4]]), (28, 25, 24))
        cv2.fillConvexPoly(frame, np.array([pts2[1], pts2[2], pts2[6], pts2[5]]), (20, 18, 18))
        cv2.fillConvexPoly(frame, pts2[:4], (46, 44, 42))
        cv2.polylines(frame, [pts2[:4]], True, (90, 88, 84), 1, cv2.LINE_AA)
        cv2.polylines(glow, [np.array([pts2[0], pts2[1], pts2[5], pts2[4]])], True, (36, 48, 190), 1, cv2.LINE_AA)

        # Pavilion hexagonal/square base + 4 columns + balustrade + sweeping Song upturned roof eaves
        segs = []
        r_base = 1.45
        h_col = 1.65
        h_eave = 1.85
        h_peak = 3.25
        # 6-sided Song pavilion (六角亭)
        angs = [k * math.pi / 3.0 + math.pi / 6.0 for k in range(6)]
        base_ring = [(cx + r_base * math.cos(a), cy, cz + r_base * math.sin(a)) for a in angs]
        rail_ring = [(cx + r_base * math.cos(a), cy + 0.55, cz + r_base * math.sin(a)) for a in angs]
        top_ring = [(cx + r_base * math.cos(a), cy + h_col, cz + r_base * math.sin(a)) for a in angs]
        eave_ring = [(cx + (r_base * 1.48) * math.cos(a), cy + h_eave + 0.16, cz + (r_base * 1.48) * math.sin(a)) for a in angs]
        mid_roof = [(cx + (r_base * 0.72) * math.cos(a), cy + h_eave + 0.72, cz + (r_base * 0.72) * math.sin(a)) for a in angs]
        apex = (cx, cy + h_peak, cz)
        finial = (cx, cy + h_peak + 0.45, cz)

        for k in range(6):
            nk = (k + 1) % 6
            segs.append((base_ring[k], base_ring[nk]))
            segs.append((rail_ring[k], rail_ring[nk]))
            segs.append((top_ring[k], top_ring[nk]))
            segs.append((eave_ring[k], eave_ring[nk]))
            segs.append((mid_roof[k], mid_roof[nk]))
            # Columns grounded at y = cy
            segs.append((base_ring[k], top_ring[k]))
            # Upturned eave ribs
            segs.append((top_ring[k], eave_ring[k]))
            segs.append((eave_ring[k], mid_roof[k]))
            segs.append((mid_roof[k], apex))
        segs.append((apex, finial))
        # Steps grounded on promontory
        for st in range(3):
            sy = cy + st * 0.12
            sz_s = cz - r_base - 0.15 - (2 - st) * 0.22
            segs.append(((cx - 0.45, sy, sz_s), (cx + 0.45, sy, sz_s)))

        pts_a = np.array([s[0] for s in segs], dtype=np.float64)
        pts_b = np.array([s[1] for s in segs], dtype=np.float64)
        ua, va, da = project_3d(pts_a, cam_pos, pitch, yaw, W, H, fov)
        ub, vb, db = project_3d(pts_b, cam_pos, pitch, yaw, W, H, fov)
        lw = max(1, int(round(1.3 * sc)))
        for i in range(len(segs)):
            if da[i] > 1.0 and db[i] > 1.0:
                p0 = (int(ua[i]), int(va[i]))
                p1 = (int(ub[i]), int(vb[i]))
                cv2.line(frame, p0, p1, (238, 240, 244), lw, cv2.LINE_AA)
                cv2.line(glow, p0, p1, (195, 205, 215), lw, cv2.LINE_AA)

    def _draw_hollow_prism(self, frame, glow, cam_pos, pitch, yaw, W, H, fov, sc, bx, by, bz, pw, ph, pd, bright=1.0):
        """Draws a 3D extruded hollow tombstone wireframe prism grounded at (bx, by, bz)."""
        hw = pw * 0.5
        corners = np.array([
            [bx - hw, by, bz], [bx + hw, by, bz], [bx + hw, by + ph, bz], [bx - hw, by + ph, bz],
            [bx - hw, by, bz - pd], [bx + hw, by, bz - pd], [bx + hw, by + ph, bz - pd], [bx - hw, by + ph, bz - pd],
        ], dtype=np.float64)
        u, v, d = project_3d(corners, cam_pos, pitch, yaw, W, H, fov)
        if np.any(d < 0.8):
            return
        pts = np.stack([u, v], axis=-1).astype(np.int32)
        edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
        col_f = tuple(min(255, int(c * bright)) for c in (210, 232, 248))
        col_g = tuple(min(255, int(c * bright)) for c in (165, 200, 232))
        lw = max(1, int(round(1.15 * sc)))
        for a, b in edges:
            cv2.line(frame, tuple(pts[a]), tuple(pts[b]), col_f, lw, cv2.LINE_AA)
            cv2.line(glow, tuple(pts[a]), tuple(pts[b]), col_g, lw, cv2.LINE_AA)

    def render_frame(self, t_norm: float, W: int, H: int, audit: Dict[str, int]) -> np.ndarray:
        frame = np.full((H, W, 3), OBSIDIAN_BGR, dtype=np.uint8)
        glow = np.zeros_like(frame)
        sc = W / 1280.0

        # Weighted crane climb & dolly push along cliff face toward the promontory pavilion
        cam_x = -4.2 + t_norm * 5.2
        cam_y = 5.2 + t_norm * 3.8 + 0.5 * math.sin(t_norm * math.pi)
        cam_z = -2.2 + t_norm * 2.4
        cam_pos = np.array([cam_x, cam_y, cam_z], dtype=np.float64)
        pitch = -0.06 - 0.08 * t_norm
        yaw = 0.05 - 0.10 * t_norm
        fov = 880.0 * sc

        # Raking theatrical side-light sweeping across rock normals over time
        light_angle = -0.8 + t_norm * 1.9
        light_dir = np.array([math.cos(light_angle), 0.45, -math.sin(light_angle)], dtype=np.float64)
        light_dir /= np.linalg.norm(light_dir)

        # Project cliff mesh
        pts_flat = np.stack([self.X.ravel(), self.Y.ravel(), self.Z.ravel()], axis=-1)
        U, V, D = project_3d(pts_flat, cam_pos, pitch, yaw, W, H, fov)
        U = U.reshape(self.nv, self.nu)
        V = V.reshape(self.nv, self.nu)
        D = D.reshape(self.nv, self.nu)

        # Sort cliff facets back-to-front
        facets = []
        for iv in range(self.nv - 1):
            for iu in range(self.nu - 1):
                if self.Y[iv + 1, iu] - self.Y[iv, iu] < 0.22:
                    continue
                dm = 0.25 * (D[iv, iu] + D[iv, iu + 1] + D[iv + 1, iu + 1] + D[iv + 1, iu])
                if dm < 1.5:
                    continue
                facets.append((dm, iv, iu))
        facets.sort(key=lambda x: x[0], reverse=True)

        # Draw promontory pavilion first if behind near cliff, or sort properly — here pavilion is at Z=13.4, X=6.2 (right side)
        self._draw_wireframe_pavilion(frame, glow, cam_pos, pitch, yaw, W, H, fov, sc)

        # Draw sheared geological rock strata + upright embedded SignCards + vermilion cleavage faults
        for dm, iv, iu in facets:
            q_xy = np.array([
                [U[iv + 1, iu], V[iv + 1, iu]],
                [U[iv + 1, iu + 1], V[iv + 1, iu + 1]],
                [U[iv, iu + 1], V[iv, iu + 1]],
                [U[iv, iu], V[iv, iu]],
            ], dtype=np.float32)
            if np.max(q_xy[:, 0]) < -100 or np.min(q_xy[:, 0]) > W + 100:
                continue
            q_int = q_xy.astype(np.int32)

            # Compute surface normal for raking key light
            p00 = np.array([self.X[iv, iu], self.Y[iv, iu], self.Z[iv, iu]])
            p10 = np.array([self.X[iv, iu + 1], self.Y[iv, iu + 1], self.Z[iv, iu + 1]])
            p01 = np.array([self.X[iv + 1, iu], self.Y[iv + 1, iu], self.Z[iv + 1, iu]])
            nrm = np.cross(p10 - p00, p01 - p00)
            n_len = np.linalg.norm(nrm)
            if n_len > 1e-6:
                nrm /= n_len
            ndotl = max(0.18, min(1.25, 0.35 + 0.85 * abs(float(np.dot(nrm, light_dir)))))

            # Slight strata mineral tint by epoch
            s_id = int(self.strata_idx[iv, iu])
            strata_tint = [(32, 34, 38), (38, 34, 30), (34, 42, 46), (30, 28, 34), (42, 36, 30), (36, 38, 42)][s_id]
            rock_col = tuple(min(255, int(c * ndotl)) for c in strata_tint)

            # Check if this facet lies on a cleavage fault boundary between epochs
            is_fault = (iv > 0 and self.strata_idx[iv, iu] != self.strata_idx[iv - 1, iu]) or (iu > 0 and self.strata_idx[iv, iu] != self.strata_idx[iv, iu - 1])
            wire_col = (40, 56, 175) if is_fault else (44, 46, 52)
            draw_axe_cut_cunfa(frame, q_int, rock_col, wire_col, iv * 131 + iu * 47, strokes=3)

            # Mount real upright SignCard onto rock cleavage facet
            c_rec = self.facet_cards.get((iv, iu))
            if c_rec is not None:
                bright = max(0.45, min(1.12, 0.45 + 0.65 * ndotl))
                bdr = (48, 66, 210) if c_rec["is_ghost"] else (150, 158, 168)
                warp_card_quad(
                    frame, c_rec["img"], q_xy,
                    border_bgr=bdr, brightness=bright, pad=0.05, min_dim=9.0 * sc, audit=audit
                )

            # Glowing vermilion cleavage fault line along strata seam
            if is_fault:
                p_start = tuple(q_int[3])
                p_end = tuple(q_int[2])
                cv2.line(glow, p_start, p_end, VERMILION_BGR, max(1, int(round(2.0 * sc))), cv2.LINE_AA)
                cv2.line(frame, p_start, p_end, (70, 95, 250), max(1, int(round(1.1 * sc))), cv2.LINE_AA)

        # Draw extruded 3D hollow tombstone prisms rising out of cliff face
        for bx, by, bz, pw, ph, pd, k in self.prisms:
            pulse = 0.72 + 0.28 * math.sin(t_norm * math.pi * 4.0 + k * 0.8)
            self._draw_hollow_prism(frame, glow, cam_pos, pitch, yaw, W, H, fov, sc, bx, by, bz, pw, ph, pd, bright=pulse)

        # Foreground hero hollow tombstone prism for dramatic parallax occlusion
        hx, hy, hz, hpw, hph, hpd = self.hero_prism
        self._draw_hollow_prism(frame, glow, cam_pos, pitch, yaw, W, H, fov, sc, hx, hy, hz, hpw, hph, hpd, bright=1.15)

        # Subtle wind-dust particles drifting out of cleavage faults
        dust_now = self.dust.copy()
        dust_now[:, 0] += t_norm * 2.8
        dust_now[:, 1] += np.sin(t_norm * 6.0 + np.arange(len(dust_now))) * 0.45
        du, dv, dd = project_3d(dust_now, cam_pos, pitch, yaw, W, H, fov)
        for i in range(len(dust_now)):
            if 2.0 < dd[i] < 24.0 and 0 <= du[i] < W and 0 <= dv[i] < H:
                cv2.circle(glow, (int(du[i]), int(dv[i])), max(1, int(1.6 * sc)), (140, 155, 170), -1)

        add_glow_layer(frame, glow, sigma=5.0 * sc, strength=0.85)

        # Minimalist forensic telemetry HUD matching LONGMAI_CLEAVAGE_STRATA.jpeg
        pil_im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_im)
        f_title = get_font(int(18 * sc), mono=False)
        f_sub = get_font(int(13 * sc), mono=True)
        f_sm = get_font(int(12 * sc), mono=False)

        # Right-upper telemetry block (cleanly in obsidian negative space above pavilion)
        tx = int(W * 0.63)
        ty = int(H * 0.14)
        draw.text((tx, ty), "LONGMAI CLEAVAGE STRATA · 龙脉劈理层", font=f_title, fill=XUAN_RGB)
        draw.text((tx, ty + int(26 * sc)), "6 NYC PROTEST EPOCHS // 2020–2026", font=f_sub, fill=PARCHMENT_RGB)

        # Subtle 8x4 architectural grid glyph
        gx0, gy0 = tx, ty + int(52 * sc)
        cell = int(14 * sc)
        for r in range(5):
            draw.line([(gx0, gy0 + r * cell), (gx0 + 8 * cell, gy0 + r * cell)], fill=(75, 76, 78), width=1)
        for c in range(9):
            draw.line([(gx0 + c * cell, gy0), (gx0 + c * cell, gy0 + 4 * cell)], fill=(75, 76, 78), width=1)

        # Elevation crosshair above pavilion (no overlap with pavilion eaves)
        cx_h, cy_h = int(W * 0.69), int(H * 0.40)
        z_m = 4680 + int(t_norm * 141)
        x_m = 348900 + int(t_norm * 308)
        draw.line([(cx_h - int(65 * sc), cy_h), (cx_h + int(8 * sc), cy_h)], fill=(140, 138, 132), width=1)
        draw.line([(cx_h, cy_h - int(8 * sc)), (cx_h, cy_h + int(45 * sc))], fill=(140, 138, 132), width=1)
        draw.text((cx_h - int(72 * sc), cy_h - int(22 * sc)), f"Z: +{z_m:,}m", font=f_sub, fill=XUAN_RGB)
        draw.text((cx_h + int(10 * sc), cy_h + int(8 * sc)), f"X: {x_m:,}", font=f_sub, fill=PARCHMENT_RGB)

        # Active strata epoch indicator bottom-left
        act_e = EPOCH_ORDER[min(5, int(t_norm * 6.0))]
        bx0, by0 = int(34 * sc), H - int(58 * sc)
        draw.rectangle([(bx0 - int(8 * sc), by0 - int(6 * sc)), (bx0 + int(430 * sc), by0 + int(34 * sc))], fill=(12, 10, 10))
        draw.line([(bx0 - int(8 * sc), by0 - int(6 * sc)), (bx0 - int(8 * sc), by0 + int(34 * sc))], fill=CINNABAR_RGB, width=3)
        draw.text((bx0 + int(6 * sc), by0), f"STRATA FAULT // {act_e[2]} · {act_e[3]}", font=f_sm, fill=XUAN_RGB)
        draw.text((bx0 + int(6 * sc), by0 + int(17 * sc)), f"SURVIVING: {act_e[5]}  |  EXTRUDED TOMBSTONES: {act_e[6]}  |  TOTAL: 458+448=906", font=f_sub, fill=PARCHMENT_RGB)

        return cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)


# =============================================================================
# OP-03: CAUSAL WATERSHED FLUX (因果水系流)
# =============================================================================
class Op03WatershedRenderer:
    def __init__(self, corpus: Dict):
        self.corpus = corpus
        # Historical citation watershed nodes flowing monotonically downhill (Z_head=34 -> Z_cataract=12 -> Z_pool=4)
        self.citations = [
            (31.5, -1.8, "1982 VINCENT CHIN · 陈果仁"),
            (26.0, 2.2, "2020 GEORGE FLOYD · 弗洛伊德"),
            (20.5, -2.5, "2021 ATLANTA / #STOPASIANHATE"),
            (15.2, 2.0, "2023 GAZA CEASEFIRE"),
            (8.5, 0.0, "2026 RENEE GOOD / JACKY CAI"),
        ]
        # Build river terrain mesh (left & right calligraphic banks + central river channel + twin cataract drop at Z=11.5)
        self.nx = 46
        self.nz = 36
        self.xs = np.linspace(-18.0, 18.0, self.nx)
        self.zs = np.linspace(3.5, 34.0, self.nz)
        self.X, self.Z = np.meshgrid(self.xs, self.zs)

        # Winding river centerline x_river(z)
        self.river_cx = lambda z: 2.6 * np.sin(z * 0.21 + 0.4) - 1.1 * np.cos(z * 0.11)
        rcx = self.river_cx(self.Z)
        # River width widens as tributaries converge downstream, then fans out in plunge pool (Z < 10.5)
        rw = np.where(self.Z > 11.5, 2.2 + 0.09 * (34.0 - self.Z), 4.6 + 0.55 * (11.5 - self.Z))
        dist = np.abs(self.X - rcx)

        # Base river bed elevation: gentle downhill slope above Z=11.8, steep waterfall plunge from Z=11.8 to 9.6, flat pool below
        z_drop = np.maximum(0.0, (self.Z - 9.6) / 2.2)
        bed_y = np.where(
            self.Z >= 11.8,
            4.2 + 0.16 * (self.Z - 11.8),
            np.where(self.Z >= 9.6, 0.4 + 3.8 * (z_drop ** 1.4), 0.35),
        )
        # Calligraphic mountain banks rising steeply on both sides of the river
        bank_factor = np.clip((dist - rw) / 2.6, 0.0, 1.0)
        bank_h = (
            (5.2 + 2.8 * np.sin(self.Z * 0.28 + self.X * 0.19) ** 2 + 1.9 * np.cos(self.X * 0.35 - self.Z * 0.15) ** 2)
            * (bank_factor ** 1.15)
        )
        # Twin cataract central dark rock boulder dividing the waterfall into two foaming chutes at Z ~ 11.0
        boulder = 2.8 * np.exp(-(((self.X - self.river_cx(11.2)) / 1.15) ** 2 + ((self.Z - 11.1) / 1.1) ** 2))
        self.Y = bed_y + bank_h + boulder
        self.is_water = (dist < rw * 1.02) & (boulder < 0.85)
        self.bed_y = bed_y

        # Bank-perched archival cards
        self.bank_cards: Dict[Tuple[int, int], Dict] = {}
        rng = np.random.RandomState(703)
        cards_all = self.corpus["cards"]
        for iz in range(self.nz - 1):
            for ix in range(self.nx - 1):
                if not self.is_water[iz, ix] and self.Y[iz, ix] > 2.0 and rng.rand() < 0.24:
                    self.bank_cards[(iz, ix)] = cards_all[(iz * 23 + ix * 13) % len(cards_all)]

        # 64 advected upright SignCard parcels flowing monotonically downhill from headwaters -> bridge -> twin cataract -> plunge pool
        self.parcels = []
        rng_p = np.random.RandomState(903)
        for i in range(68):
            c_rec = cards_all[(i * 7) % len(cards_all)]
            lane = rng_p.uniform(-0.82, 0.82)
            phase = (i / 68.0 + rng_p.uniform(-0.01, 0.01)) % 1.0
            speed = rng_p.uniform(0.92, 1.12)
            self.parcels.append((c_rec, lane, phase, speed, i))

    def _draw_arch_bridge(self, frame, glow, cam_pos, pitch, yaw, W, H, fov, sc):
        """Draws the white vector arch bridge spanning the narrows at Z=15.0 (cross-lineage transfer edge)."""
        zb = 14.8
        cx = float(self.river_cx(zb))
        x_span = np.linspace(cx - 5.2, cx + 5.2, 22)
        y_deck = 5.4 + 0.95 * np.cos((x_span - cx) / 5.2 * math.pi * 0.5)
        y_rail = y_deck + 0.62
        y_arch = 4.65 + 1.25 * np.cos((x_span - cx) / 5.2 * math.pi * 0.5)

        segs = []
        for k in range(len(x_span) - 1):
            for dz in (-0.42, 0.42):
                segs.append(((x_span[k], y_deck[k], zb + dz), (x_span[k + 1], y_deck[k + 1], zb + dz)))
                segs.append(((x_span[k], y_rail[k], zb + dz), (x_span[k + 1], y_rail[k + 1], zb + dz)))
                segs.append(((x_span[k], y_arch[k], zb + dz), (x_span[k + 1], y_arch[k + 1], zb + dz)))
            # Vertical posts & cross ties
            segs.append(((x_span[k], y_arch[k], zb - 0.42), (x_span[k], y_rail[k], zb - 0.42)))
            segs.append(((x_span[k], y_arch[k], zb + 0.42), (x_span[k], y_rail[k], zb + 0.42)))
            segs.append(((x_span[k], y_deck[k], zb - 0.42), (x_span[k], y_deck[k], zb + 0.42)))
        # Bridge piers grounded into rocky river banks
        for px in (cx - 4.4, cx + 4.4):
            segs.append(((px, 3.6, zb - 0.4), (px, 5.5, zb - 0.4)))
            segs.append(((px, 3.6, zb + 0.4), (px, 5.5, zb + 0.4)))

        pa = np.array([s[0] for s in segs], dtype=np.float64)
        pb = np.array([s[1] for s in segs], dtype=np.float64)
        ua, va, da = project_3d(pa, cam_pos, pitch, yaw, W, H, fov)
        ub, vb, db = project_3d(pb, cam_pos, pitch, yaw, W, H, fov)
        lw = max(1, int(round(1.3 * sc)))
        for i in range(len(segs)):
            if da[i] > 1.0 and db[i] > 1.0:
                cv2.line(frame, (int(ua[i]), int(va[i])), (int(ub[i]), int(vb[i])), (240, 244, 248), lw, cv2.LINE_AA)
                cv2.line(glow, (int(ua[i]), int(va[i])), (int(ub[i]), int(vb[i])), (195, 210, 222), lw, cv2.LINE_AA)

    def render_frame(self, t_norm: float, W: int, H: int, audit: Dict[str, int]) -> np.ndarray:
        frame = np.full((H, W, 3), OBSIDIAN_BGR, dtype=np.uint8)
        glow = np.zeros_like(frame)
        sc = W / 1280.0

        # Smooth descent glide framing the braided headwaters -> arch bridge -> twin cataract -> fanning plunge pool
        cam_x = -0.5 + 1.2 * math.sin(t_norm * math.pi)
        cam_y = 17.6 - t_norm * 2.4
        cam_z = -7.8 + t_norm * 2.2
        cam_pos = np.array([cam_x, cam_y, cam_z], dtype=np.float64)
        pitch = -0.45 + 0.03 * math.sin(t_norm * math.pi)
        yaw = -0.03 * math.sin(t_norm * math.pi)
        fov = 840.0 * sc

        # Project terrain mesh
        pts_flat = np.stack([self.X.ravel(), self.Y.ravel(), self.Z.ravel()], axis=-1)
        U, V, D = project_3d(pts_flat, cam_pos, pitch, yaw, W, H, fov)
        U = U.reshape(self.nz, self.nx)
        V = V.reshape(self.nz, self.nx)
        D = D.reshape(self.nz, self.nx)

        # Draw terrain facets back-to-front
        quads = []
        for iz in range(self.nz - 1):
            for ix in range(self.nx - 1):
                dm = 0.25 * (D[iz, ix] + D[iz, ix + 1] + D[iz + 1, ix + 1] + D[iz + 1, ix])
                if dm < 1.5:
                    continue
                quads.append((dm, iz, ix))
        quads.sort(key=lambda x: x[0], reverse=True)

        for dm, iz, ix in quads:
            q_xy = np.array([
                [U[iz, ix], V[iz, ix]],
                [U[iz, ix + 1], V[iz, ix + 1]],
                [U[iz + 1, ix + 1], V[iz + 1, ix + 1]],
                [U[iz + 1, ix], V[iz + 1, ix]],
            ], dtype=np.float32)
            if np.max(q_xy[:, 0]) < -100 or np.min(q_xy[:, 0]) > W + 100:
                continue
            q_int = q_xy.astype(np.int32)
            depth_fade = max(0.25, min(1.0, 1.15 - dm / 44.0))

            if self.is_water[iz, ix]:
                # Luminous ink-wash river surface & foaming cataract (darker mineral-slate so white foam & SignCards pop!)
                z_mid = float(self.Z[iz, ix])
                is_falls = (9.5 <= z_mid <= 12.0)
                if is_falls:
                    w_col = (int(98 * depth_fade), int(106 * depth_fade), int(112 * depth_fade))
                else:
                    w_col = (int(56 * depth_fade), int(50 * depth_fade), int(38 * depth_fade))
                cv2.fillConvexPoly(frame, q_int, w_col)
            else:
                # Calligraphic charcoal rock banks with crimson/white wireframe crests
                y_m = float(self.Y[iz, ix])
                dy = self.Y[iz, ix + 1] - self.Y[iz, ix]
                sh = max(0.30, min(1.2, 0.55 + 0.14 * dy + 0.03 * y_m)) * depth_fade
                rock_col = (int(34 * sh), int(38 * sh), int(42 * sh))
                is_crest = y_m > 7.8
                wire_col = (int(42 * depth_fade), int(56 * depth_fade), int(185 * depth_fade)) if (is_crest and ix % 2 == 0) else (int(56 * depth_fade), int(62 * depth_fade), int(68 * depth_fade))
                draw_axe_cut_cunfa(frame, q_int, rock_col, wire_col, iz * 89 + ix * 41, strokes=2)
                if is_crest:
                    g_col = (int(36 * depth_fade), int(52 * depth_fade), int(210 * depth_fade)) if ix < self.nx // 2 else (int(150 * depth_fade), int(165 * depth_fade), int(175 * depth_fade))
                    cv2.polylines(glow, [q_int], True, g_col, 1, cv2.LINE_AA)

                c_rec = self.bank_cards.get((iz, ix))
                if c_rec is not None and dm < 30.0:
                    warp_card_quad(
                        frame, c_rec["img"], q_xy,
                        border_bgr=(140, 150, 160), brightness=0.82 * depth_fade, pad=0.07, min_dim=8.0 * sc, audit=audit
                    )

        # Luminous braided watershed streamlines flowing monotonically downhill
        z_line = np.linspace(33.5, 4.2, 120)
        for s_idx in range(9):
            lane = (s_idx - 4.0) / 4.2
            x_l = []
            y_l = []
            for zv in z_line:
                rcx = float(self.river_cx(zv))
                rw = (2.1 + 0.08 * (34.0 - zv)) if zv > 11.5 else (4.4 + 0.52 * (11.5 - zv))
                # Split around twin cataract boulder at Z ~ 11.1
                xv = rcx + lane * rw
                if 9.8 < zv < 12.2 and abs(lane) < 0.25:
                    xv += (1.1 if lane >= 0 else -1.1)
                if zv >= 11.8:
                    yv = 4.28 + 0.16 * (zv - 11.8)
                elif zv >= 9.6:
                    yv = 0.45 + 3.8 * ((zv - 9.6) / 2.2) ** 1.4
                else:
                    yv = 0.42
                x_l.append(xv)
                y_l.append(yv)
            s_pts = np.stack([np.array(x_l), np.array(y_l), z_line], axis=-1)
            su, sv, sd = project_3d(s_pts, cam_pos, pitch, yaw, W, H, fov)
            valid = sd > 1.2
            if np.sum(valid) > 2:
                poly = np.stack([su[valid], sv[valid]], axis=-1).astype(np.int32)
                col = (232, 238, 245) if s_idx % 2 == 0 else (150, 175, 195)
                cv2.polylines(glow, [poly], False, col, max(1, int(round(1.3 * sc))), cv2.LINE_AA)
                # Animated foam & current sparkles moving downhill
                for pk in range(5):
                    frac = (t_norm * 1.6 + pk / 5.0 + s_idx * 0.11) % 1.0
                    pi = int(frac * (len(z_line) - 1))
                    if sd[pi] > 1.2 and 0 <= su[pi] < W and 0 <= sv[pi] < H:
                        r_sp = int((3.8 if 9.4 <= z_line[pi] <= 11.6 else 2.2) * sc)
                        cv2.circle(glow, (int(su[pi]), int(sv[pi])), max(1, r_sp), (255, 255, 255), -1, cv2.LINE_AA)

        # Cataract mist plume at base of twin waterfall (Z ~ 9.6)
        mist_c = np.array([[float(self.river_cx(9.6)), 0.9, 9.6]], dtype=np.float64)
        mcu, mcv, mcd = project_3d(mist_c, cam_pos, pitch, yaw, W, H, fov)
        if mcd[0] > 1.0:
            mist_buf = np.zeros_like(frame)
            cv2.ellipse(mist_buf, (int(mcu[0]), int(mcv[0])), (int(135 * sc), int(38 * sc)), 0, 0, 360, (130, 138, 148), -1)
            mist_buf = cv2.GaussianBlur(mist_buf, (51, 31), 22)
            cv2.addWeighted(frame, 1.0, mist_buf, 0.55, 0.0, dst=frame)

        # Advected upright SignCards gliding downhill (sorted far-to-near)
        parcel_draw = []
        for c_rec, lane, phase, speed, pid in self.parcels:
            prog = (phase + t_norm * 0.42 * speed) % 1.0  # monotonically increasing downhill
            zv = 32.8 - prog * 28.2
            rcx = float(self.river_cx(zv))
            rw = (2.0 + 0.08 * (34.0 - zv)) if zv > 11.5 else (4.5 + 0.52 * (11.5 - zv))
            # Ghost-sign eddies swirl slightly toward outer plunge-pool edges
            eddy_l = lane + (0.22 * math.sin(prog * 14.0 + pid) if (c_rec["is_ghost"] and zv < 10.5) else 0.0)
            xv = rcx + eddy_l * rw
            if 9.8 < zv < 12.2 and abs(eddy_l) < 0.28:
                xv += (1.15 if eddy_l >= 0 else -1.15)
            if zv >= 11.8:
                yv = 4.45 + 0.16 * (zv - 11.8)
            elif zv >= 9.6:
                yv = 0.65 + 3.8 * ((zv - 9.6) / 2.2) ** 1.4
            else:
                yv = 0.55
            p3 = np.array([[xv, yv, zv]], dtype=np.float64)
            pu, pv, pd = project_3d(p3, cam_pos, pitch, yaw, W, H, fov)
            if pd[0] > 1.5 and -80 < pu[0] < W + 80 and -80 < pv[0] < H + 80:
                parcel_draw.append((float(pd[0]), float(pu[0]), float(pv[0]), zv, c_rec, pid))

        # Draw parcels behind the arch bridge first, then bridge, then parcels in front of bridge!
        parcel_draw.sort(key=lambda x: x[0], reverse=True)
        bridge_drawn = False
        for pd_val, pu_val, pv_val, zv, c_rec, pid in parcel_draw:
            if not bridge_drawn and zv < 14.8:
                self._draw_arch_bridge(frame, glow, cam_pos, pitch, yaw, W, H, fov, sc)
                bridge_drawn = True
            # Scale card cleanly by perspective distance
            card_sz = max(14.0, min(68.0, (560.0 / pd_val) * sc))
            # Slight natural current tilt (strictly <= 12 deg so always upright!)
            tilt = 7.5 * math.sin(t_norm * 4.0 + pid * 0.9)
            bdr = VERMILION_BGR if c_rec["is_ghost"] else (210, 218, 226)
            bright = max(0.55, min(1.08, 1.15 - pd_val / 38.0))
            blit_card_upright(
                frame, c_rec["img"], pu_val, pv_val,
                max_w=card_sz, max_h=card_sz * 0.85, tilt_deg=tilt,
                border_bgr=bdr, brightness=bright, audit=audit
            )
            if c_rec["is_ghost"]:
                # Luminous cinnabar ghost-eddy halo dot
                cv2.circle(glow, (int(pu_val), int(pv_val - card_sz * 0.45)), max(2, int(2.6 * sc)), VERMILION_BGR, -1, cv2.LINE_AA)
        if not bridge_drawn:
            self._draw_arch_bridge(frame, glow, cam_pos, pitch, yaw, W, H, fov, sc)

        add_glow_layer(frame, glow, sigma=5.0 * sc, strength=0.82)

        # HUD (P0) via PIL matching CAUSAL_WATERSHED_FLUX.jpeg
        pil_im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_im)
        f_title = get_font(int(18 * sc), mono=False)
        f_sub = get_font(int(13 * sc), mono=True)
        f_lbl = get_font(int(12 * sc), mono=False)

        pad_x = int(34 * sc)
        top_y = int(22 * sc)
        draw.line([(pad_x - int(10 * sc), top_y), (pad_x - int(10 * sc), top_y + int(42 * sc))], fill=XUAN_RGB, width=2)
        draw.text((pad_x, top_y), "SCION OP-03 // CAUSAL WATERSHED FLUX · 因果水系流", font=f_title, fill=XUAN_RGB)
        draw.text((pad_x, top_y + int(24 * sc)), "906 NODES // 1982–2026 HISTORICAL CITATION TRIBUTARIES (t_dst >= t_src)", font=f_sub, fill=PARCHMENT_RGB)

        # Left vertical temporal calibration scale (1982 -> 2020 -> 2021 -> 2023 -> 2026)
        rx = int(28 * sc)
        y_top_r, y_bot_r = int(110 * sc), H - int(54 * sc)
        draw.line([(rx, y_top_r), (rx, y_bot_r)], fill=(115, 112, 108), width=1)
        for k in range(41):
            yy = y_top_r + int((y_bot_r - y_top_r) * (k / 40.0))
            tl = int(10 * sc) if k % 10 == 0 else int(5 * sc)
            draw.line([(rx, yy), (rx + tl, yy)], fill=(125, 122, 116), width=1)
        years = ["1982", "2020", "2021", "2023", "2026"]
        for i, yr in enumerate(years):
            yy = y_top_r + int((y_bot_r - y_top_r) * (i / 4.0))
            draw.text((rx + int(15 * sc), yy - int(7 * sc)), yr, font=f_sub, fill=PARCHMENT_RGB)
        # Animated cinnabar flux cursor flowing strictly downhill
        cy_cur = y_top_r + int((y_bot_r - y_top_r) * t_norm)
        draw.polygon([(rx + int(2 * sc), cy_cur), (rx + int(12 * sc), cy_cur - int(5 * sc)), (rx + int(12 * sc), cy_cur + int(5 * sc))], fill=CINNABAR_RGB)

        # Floating historical citation tributary callouts on right edge
        cx_r = W - int(295 * sc)
        for i, (_, _, c_txt) in enumerate(self.citations):
            cy_r = int(115 * sc) + i * int(34 * sc)
            is_act = (i == min(4, int(t_norm * 5.0)))
            dot_c = CINNABAR_RGB if is_act else (140, 148, 156)
            draw.ellipse([(cx_r - int(12 * sc), cy_r + int(4 * sc)), (cx_r - int(4 * sc), cy_r + int(12 * sc))], fill=dot_c)
            draw.text((cx_r, cy_r), c_txt, font=f_lbl, fill=XUAN_RGB if is_act else (155, 152, 146))

        return cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)


# =============================================================================
# MAIN DRIVER
# =============================================================================
def run_film(name: str, renderer, audio_fn, mp4_name: str, hero_name: str, hero_t: float, duration: float = 15.0, fps: int = 30, crf: int = 23, heroes_only: bool = False):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mp4_path = OUT_DIR / mp4_name
    hero_path = OUT_DIR / hero_name
    wav_path = OUT_DIR / f".tmp_{name}.wav"

    t0 = time.time()
    print(f"[{name}] Rendering 1920x1080 hero plate at t={hero_t:.2f} -> {hero_path.name}...")
    hero_audit: Dict[str, int] = {}
    hero_bgr = renderer.render_frame(hero_t, 1920, 1080, hero_audit)
    cv2.imwrite(str(hero_path), hero_bgr)
    print(f"[{name}] Hero audit: {hero_audit}")
    assert hero_audit.get("mirrored", 0) == 0 and hero_audit.get("inverted", 0) == 0, f"UV violation in {name} hero!"
    if heroes_only:
        return

    print(f"[{name}] Synthesizing 44.1kHz stereo procedural audio ({duration:.1f}s)...")
    left, right = audio_fn(duration, 44100)
    write_wav(wav_path, left, right, 44100)

    n_frames = int(round(duration * fps))
    print(f"[{name}] Streaming {n_frames} frames (1280x720 @ {fps}fps) into ffmpeg (CRF {crf}) -> {mp4_path.name}...")
    film_audit: Dict[str, int] = {}

    def gen():
        for i in range(n_frames):
            tn = i / max(1.0, float(n_frames - 1))
            yield renderer.render_frame(tn, 1280, 720, film_audit)
            if (i + 1) % 90 == 0 or i == n_frames - 1:
                print(f"  [{name}] frame {i + 1}/{n_frames} (mounted={film_audit.get('mounted', 0)}, mirrored={film_audit.get('mirrored', 0)}, inverted={film_audit.get('inverted', 0)})", flush=True)

    encode_mp4_with_audio(gen(), 1280, 720, fps, wav_path, mp4_path, crf=crf)
    wav_path.unlink(missing_ok=True)
    assert film_audit.get("mirrored", 0) == 0 and film_audit.get("inverted", 0) == 0, f"UV violation in {name} film!"
    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[{name}] DONE in {time.time() - t0:.1f}s -> {mp4_path.name} ({size_mb:.2f} MB) | audit={film_audit}\n", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["all", "op01", "op02", "op03"], default="all")
    parser.add_argument("--crf", type=int, default=23)
    parser.add_argument("--heroes-only", action="store_true")
    args = parser.parse_args()

    corpus = load_all_protest_corpus(max_card_dim=280)

    if args.only in ("all", "op01"):
        run_film(
            "op01", Op01ManifoldRenderer(corpus), synth_audio_op01,
            "op01_ten_thousand_li_manifold.mp4", "op01_hero.png", hero_t=0.48, duration=15.0, fps=30, crf=args.crf, heroes_only=args.heroes_only
        )
    if args.only in ("all", "op02"):
        run_film(
            "op02", Op02CleavageRenderer(corpus), synth_audio_op02,
            "op02_longmai_cleavage_strata.mp4", "op02_hero.png", hero_t=0.55, duration=15.0, fps=30, crf=args.crf, heroes_only=args.heroes_only
        )
    if args.only in ("all", "op03"):
        run_film(
            "op03", Op03WatershedRenderer(corpus), synth_audio_op03,
            "op03_causal_watershed_flux.mp4", "op03_hero.png", hero_t=0.52, duration=15.0, fps=30, crf=args.crf, heroes_only=args.heroes_only
        )


if __name__ == "__main__":
    main()
