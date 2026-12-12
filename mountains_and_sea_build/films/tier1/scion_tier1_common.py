#!/usr/bin/env python3
"""
Shared geometry, UV-invariant SignCard warper, procedural Jiehua / Fan Kuan / Crane drawing,
and audio/ffmpeg muxing utilities for SCION Tier-1 Cinema Operators (OP-05, OP-06, OP-07).
"""
import math
import json
import os
import wave
import subprocess
from pathlib import Path
from typing import List, Tuple, Optional, Dict

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/gaia/what held up")
MS_BUILD = ROOT / "mountains_and_sea_build"
DATA_JSON = MS_BUILD / "data" / "scion_mountains_sea_v2.json"
OUT_DIR = MS_BUILD / "films" / "tier1"
ANCHOR_MP4 = ROOT / "20261205,美国华人布碌仑桥大游行 - 树新风 (720p).mp4"
FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
ARTIFACT_DIR = Path("/Users/gaia/.gemini/antigravity/brain/63d14e71-6e0e-467c-b8ef-3ed80aba51a0")


def load_font(size: int = 18):
    candidates = [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size, index=0)
            except Exception:
                pass
    return ImageFont.load_default()


def load_cjk_font(size: int = 16):
    for p in ["/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc"]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size, index=0)
            except Exception:
                pass
    return load_font(size)


def load_corpus_data():
    v2 = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    signs = v2["surviving_signs"]
    slots = v2["conservation_matrix_174"]
    tombstones = [s for s in slots if s.get("status") != "SURVIVING_VERIFIED_SIGN"]
    anchor_signs = sorted(
        [s for s in signs if s.get("video_id") == "6a6u6p6IvEo" and not s.get("is_thumbnail")],
        key=lambda x: x["peak_sec"],
    )
    ghost_anchor = [s for s in anchor_signs if s.get("is_ghost_sign")]
    witnessed_signs = [s for s in signs if not s.get("is_ghost_sign")]

    card_cache: Dict[str, np.ndarray] = {}
    scored_cards: List[Tuple[float, str, np.ndarray]] = []
    for s in signs:
        p = ROOT / s["card_path"]
        im = cv2.imread(str(p))
        if im is not None and im.size > 0:
            card_cache[s["card_id"]] = im
            b, g, r = im.mean(axis=(0, 1))
            red_gold = float(r - 0.35 * b + 0.25 * max(0.0, g - b))
            scored_cards.append((red_gold, s["card_id"], im))

    scored_cards.sort(key=lambda x: x[0], reverse=True)
    all_imgs = [card_cache[s["card_id"]] for s in signs if s["card_id"] in card_cache]
    vivid_imgs = [x[2] for x in scored_cards]
    ghost_imgs = [card_cache[s["card_id"]] for s in ghost_anchor if s["card_id"] in card_cache]
    witnessed_imgs = [card_cache[s["card_id"]] for s in witnessed_signs if s["card_id"] in card_cache]
    anchor_imgs = [card_cache[s["card_id"]] for s in anchor_signs if s["card_id"] in card_cache]

    return {
        "v2": v2,
        "signs": signs,
        "tombstones": tombstones,
        "anchor_signs": anchor_signs,
        "ghost_anchor": ghost_anchor,
        "card_cache": card_cache,
        "all_imgs": all_imgs,
        "vivid_imgs": vivid_imgs,
        "ghost_imgs": ghost_imgs,
        "witnessed_imgs": witnessed_imgs,
        "anchor_imgs": anchor_imgs,
    }


def project_3d(pts_xyz: np.ndarray, cam_pos: np.ndarray, pitch_rad: float, yaw_rad: float, W: int, H: int, fov_px: float = 920.0):
    rel = pts_xyz - cam_pos[None, :]
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    x1 = cy * rel[:, 0] - sy * rel[:, 2]
    z1 = sy * rel[:, 0] + cy * rel[:, 2]
    y1 = rel[:, 1]
    y2 = cp * y1 - sp * z1
    z2 = sp * y1 + cp * z1
    x2 = x1
    z_safe = np.maximum(0.25, z2)
    u = (W * 0.5) + (x2 / z_safe) * fov_px
    v = (H * 0.5) - (y2 / z_safe) * fov_px
    return u, v, z2


def canonicalize_upright_unmirrored_quad(quad_xy, card_aspect: float, pad: float = 0.05, min_dim: float = 9.0):
    """
    Hard-invariant UV canonicalizer:
    - Guarantees TL, TR, BR, BL in screen space with u_TR > u_TL (0% horizontal mirror)
      and v_BL > v_TL (0% upside-down inversion).
    - Preserves card_aspect = cw / ch within <= 6% via bilinear inset (0% squashing).
    - Rejects degenerate, tiny, or inverted quads.
    """
    pts = np.array(quad_xy, dtype=np.float32).reshape(4, 2)
    order_y = np.argsort(pts[:, 1])
    top2 = pts[order_y[:2]]
    bot2 = pts[order_y[2:]]
    tl, tr = top2[np.argsort(top2[:, 0])]
    bl, br = bot2[np.argsort(bot2[:, 0])]

    w_top = float(np.linalg.norm(tr - tl))
    w_bot = float(np.linalg.norm(br - bl))
    h_left = float(np.linalg.norm(bl - tl))
    h_right = float(np.linalg.norm(br - tr))
    w_mid = 0.5 * (w_top + w_bot)
    h_mid = 0.5 * (h_left + h_right)
    if w_mid < min_dim or h_mid < min_dim:
        return None
    # Positive screen-space winding (clockwise in image coords: +X right, +Y down)
    cross1 = (tr[0] - tl[0]) * (bl[1] - tl[1]) - (tr[1] - tl[1]) * (bl[0] - tl[0])
    cross2 = (br[0] - tr[0]) * (tl[1] - tr[1]) - (br[1] - tr[1]) * (tl[0] - tr[0])
    if cross1 <= 20.0 or cross2 <= 20.0:
        return None
    if tr[0] <= tl[0] + 2.0 or br[0] <= bl[0] + 2.0:
        return None
    if bl[1] <= tl[1] + 2.0 or br[1] <= tr[1] + 2.0:
        return None

    quad_ar = w_mid / max(1.0, h_mid)
    u0, u1 = pad, 1.0 - pad
    v0, v1 = pad, 1.0 - pad
    eff_ar = (quad_ar * (u1 - u0)) / (v1 - v0)
    target_ar = max(0.28, min(3.6, float(card_aspect)))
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
    # Final invariant check
    if out[1, 0] <= out[0, 0] or out[2, 0] <= out[3, 0] or out[3, 1] <= out[0, 1] or out[2, 1] <= out[1, 1]:
        return None
    return out


def warp_card_onto_quad(
    frame: np.ndarray,
    card_bgr: np.ndarray,
    raw_quad_xy,
    border_bgr: Optional[Tuple[int, int, int]] = (165, 178, 195),
    brightness: float = 1.0,
    pad: float = 0.05,
    min_dim: float = 9.0,
    audit: Optional[Dict[str, int]] = None,
) -> bool:
    H, W = frame.shape[:2]
    if card_bgr is None or card_bgr.size == 0:
        return False
    ch, cw = card_bgr.shape[:2]
    q = canonicalize_upright_unmirrored_quad(raw_quad_xy, cw / max(1.0, ch), pad=pad, min_dim=min_dim)
    if q is None:
        return False
    if np.any(np.isnan(q)) or np.any(q[:, 0] < -180) or np.any(q[:, 0] > W + 180) or np.any(q[:, 1] < -180) or np.any(q[:, 1] > H + 180):
        return False
    area = cv2.contourArea(q)
    if area < 65 or area > W * H * 0.25:
        return False

    src = np.array([[0, 0], [cw - 1, 0], [cw - 1, ch - 1], [0, ch - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src, q)
    bx, by, bw, bh = cv2.boundingRect(q.astype(np.int32))
    x0, y0 = max(0, bx), max(0, by)
    x1, y1 = min(W, bx + bw), min(H, by + bh)
    if x1 <= x0 or y1 <= y0:
        return False

    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], dtype=np.float64)
    img_use = card_bgr if abs(brightness - 1.0) < 0.02 else np.clip(card_bgr.astype(np.float32) * brightness, 0, 255).astype(np.uint8)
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
    border_bgr: Optional[Tuple[int, int, int]] = (170, 182, 198),
    brightness: float = 1.0,
    audit: Optional[Dict[str, int]] = None,
) -> bool:
    """Places a SignCard upright and unmirrored centered at (cx, cy) with exact aspect ratio."""
    ch, cw = card_bgr.shape[:2]
    ar = cw / max(1.0, float(ch))
    w = max_w
    h = w / ar
    if h > max_h:
        h = max_h
        w = h * ar
    hw, hh = 0.5 * w, 0.5 * h
    rad = math.radians(max(-22.0, min(22.0, tilt_deg)))
    ca, sa = math.cos(rad), math.sin(rad)
    corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
    rot = np.stack([corners[:, 0] * ca - corners[:, 1] * sa + cx, corners[:, 0] * sa + corners[:, 1] * ca + cy], axis=-1)
    return warp_card_onto_quad(frame, card_bgr, rot, border_bgr=border_bgr, brightness=brightness, pad=0.0, min_dim=7.0, audit=audit)


def draw_axe_cut_cunfa_quad(frame: np.ndarray, quad_int: np.ndarray, shade_bgr, wire_bgr, seed_val: int, strokes: int = 3):
    cv2.fillConvexPoly(frame, quad_int, shade_bgr)
    q = quad_int.astype(np.float32)
    rng = np.random.RandomState(seed_val & 0xFFFFFFFF)
    for k in range(strokes):
        t0 = (k + 0.6) / (strokes + 0.6) + rng.uniform(-0.06, 0.06)
        t0 = max(0.08, min(0.92, t0))
        p_top = (1.0 - t0) * q[0] + t0 * q[1]
        p_bot = (1.0 - t0) * q[3] + t0 * q[2]
        p_end = p_top + (p_bot - p_top) * rng.uniform(0.45, 0.92)
        c_col = tuple(min(255, int(v * 1.55) + 12) for v in shade_bgr)
        cv2.line(frame, (int(p_top[0]), int(p_top[1])), (int(p_end[0]), int(p_end[1])), c_col, 1, cv2.LINE_AA)
    cv2.polylines(frame, [quad_int], True, wire_bgr, 1, cv2.LINE_AA)


def draw_cliff_pine(frame: np.ndarray, bx: float, by: float, scale: float, direction: int, col_trunk, col_needle, seed: int = 1):
    """Draws a gnarled Song-style cliff pine with layered needle pads."""
    rng = np.random.RandomState(seed)
    pts = [(bx, by)]
    x, y = bx, by
    ang = -math.pi * 0.5 + direction * 0.45
    for i in range(6):
        step = scale * (26.0 - i * 2.2)
        ang += direction * (0.14 if i < 3 else -0.08) + rng.uniform(-0.12, 0.12)
        nx = x + math.cos(ang) * step
        ny = y + math.sin(ang) * step
        thick = max(1, int(round((6 - i) * 0.9 * scale)))
        cv2.line(frame, (int(x), int(y)), (int(nx), int(ny)), col_trunk, thick, cv2.LINE_AA)
        pts.append((nx, ny))
        # Lateral branches + needle pads
        if i >= 1:
            for side in (-1, 1):
                b_len = scale * rng.uniform(22, 46) * (1.0 - i * 0.08)
                b_ang = ang + side * rng.uniform(0.55, 1.05)
                ex = nx + math.cos(b_ang) * b_len
                ey = ny + math.sin(b_ang) * b_len * 0.55
                cv2.line(frame, (int(nx), int(ny)), (int(ex), int(ey)), col_trunk, max(1, thick - 1), cv2.LINE_AA)
                # Fan-shaped pine needle pad (Song ink cluster)
                for n_k in range(11):
                    na = -math.pi * 0.9 + (n_k / 10.0) * math.pi * 0.8
                    nr = scale * rng.uniform(10, 22)
                    px = ex + math.cos(na) * nr * 1.45
                    py = ey + math.sin(na) * nr * 0.55
                    cv2.line(frame, (int(ex), int(ey)), (int(px), int(py)), col_needle, 1, cv2.LINE_AA)
        x, y = nx, ny


def draw_winter_tree(frame: np.ndarray, bx: float, by: float, scale: float, col_bgr, seed: int = 7):
    """Draws a stark Northern Song bone-white bare winter tree (Fan Kuan style)."""
    rng = np.random.RandomState(seed)

    def branch(x0, y0, length, angle, depth, thick):
        if depth <= 0 or length < 3.5:
            return
        x1 = x0 + math.cos(angle) * length
        y1 = y0 + math.sin(angle) * length
        cv2.line(frame, (int(x0), int(y0)), (int(x1), int(y1)), col_bgr, max(1, int(round(thick))), cv2.LINE_AA)
        n_sub = 2 if depth > 2 else 3
        for k in range(n_sub):
            spread = rng.uniform(-0.62, 0.62) + (k - (n_sub - 1) * 0.5) * 0.42
            branch(x1, y1, length * rng.uniform(0.62, 0.78), angle + spread, depth - 1, max(1.0, thick * 0.68))

    branch(bx, by, 34.0 * scale, -math.pi * 0.5 + rng.uniform(-0.18, 0.18), 4, 2.4 * scale)


def mux_video_and_audio(
    temp_vid: Path,
    temp_wav: Path,
    final_mp4: Path,
    duration_sec: float,
    street_offset_sec: float = 520.0,
    proc_vol: float = 0.85,
    street_vol: float = 0.30,
):
    mux_cmd = [
        FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(temp_vid),
        "-i", str(temp_wav),
        "-ss", f"{street_offset_sec:.1f}", "-t", f"{duration_sec:.2f}", "-i", str(ANCHOR_MP4),
        "-filter_complex",
        f"[1:a]volume={proc_vol:.2f}[a_proc];"
        f"[2:a]highpass=f=180,lowpass=f=6500,volume={street_vol:.2f}[a_street];"
        f"[a_proc][a_street]amix=inputs=2:duration=first,"
        f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.5, duration_sec - 1.8):.2f}:d=1.8[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "19",
        "-c:a", "aac", "-b:a", "160k",
        "-shortest", str(final_mp4),
    ]
    subprocess.run(mux_cmd, check=True)
    temp_vid.unlink(missing_ok=True)
    temp_wav.unlink(missing_ok=True)


def write_stereo_wav(wav_path: Path, left: np.ndarray, right: np.ndarray, sr: int = 44100):
    pcm = (np.stack([np.clip(left, -0.95, 0.95), np.clip(right, -0.95, 0.95)], axis=-1) * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
