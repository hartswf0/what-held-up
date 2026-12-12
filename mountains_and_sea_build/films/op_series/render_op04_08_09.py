#!/usr/bin/env python3
"""
SCION Autonomous Archival Cinema Renderer:
  - OP-04: Helical Scroll Torsion (`op04_helical_scroll_torsion.mp4` + `op04_hero.png`)
  - OP-08: Pingyuan Estuary Dispersal (`op08_pingyuan_estuary_dispersal.mp4` + `op08_hero.png`)
  - OP-09: Morton Octree Excavation (`op09_morton_octree_excavation.mp4` + `op09_hero.png`)
  - Asian Hate Reverse-Twin (2021 <-> 2026 Brooklyn Bridge) (`asian_hate_2021_2026_twin_film.mp4` + `asian_hate_twin_hero.png`)

Hard Visual & Technical Invariants:
  - Zero UV mirroring or upside-down inversion on any mounted SignCard (verified per-frame).
  - Real salvaged SignCard WebPs & stele rubbings from all 6 counter-archive runs (906 slots = 458 surviving + 448 tombstones).
  - /System/Library/Fonts/PingFang.ttc for crisp CJK + Latin typography.
  - /opt/homebrew/bin/ffmpeg: 1280x720 @ 30fps, H.264 yuv420p CRF 23 (+faststart), 44.1kHz stereo AAC audio.
  - Native 1920x1080 hero plates.
"""

import argparse
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/gaia/what held up")
MS_BUILD = ROOT / "mountains_and_sea_build"
OUT_DIR = MS_BUILD / "films" / "op_series"
FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
PINGFANG_PATH = "/System/Library/Fonts/PingFang.ttc"
MENLO_PATH = "/System/Library/Fonts/Menlo.ttc"

RUN_SPECS = [
    ("2020_06", "2020.06 FLOYD", "2020.06", ROOT / "runs/2020_06_brooklyn_bridge_floyd",
     ROOT / "runs/2020_06_brooklyn_bridge_floyd/scion_v2.json", (150, 175, 205)),
    ("2021_04", "2021.04 ASIAN HATE", "2021.04", ROOT / "runs/2021_0404_brooklyn_bridge",
     ROOT / "runs/2021_0404_brooklyn_bridge/scion_v2.json", (188, 172, 128)),
    ("2023_04", "2023.04 ANTI-HATE", "2023.04", ROOT / "runs/2023_brooklyn_bridge_antihate",
     ROOT / "runs/2023_brooklyn_bridge_antihate/scion_v2.json", (135, 185, 165)),
    ("2023_10", "2023.10 GAZA", "2023.10", ROOT / "runs/2023_brooklyn_bridge_gaza",
     ROOT / "runs/2023_brooklyn_bridge_gaza/scion_v2.json", (165, 140, 190)),
    ("2026_01", "2026.01 FOLEY ICE", "2026.01", ROOT / "runs/2026_01_foley_square_ice",
     ROOT / "runs/2026_01_foley_square_ice/scion_v2.json", (140, 185, 215)),
    ("2026_12", "2026.12 BRIDGE TWIN", "2026.12", ROOT,
     MS_BUILD / "data/scion_mountains_sea_v2.json", (95, 130, 228)),
]

# ---------------------------------------------------------------------------
# Typography (PingFang.ttc for CJK + Latin)
# ---------------------------------------------------------------------------

_FONT_CACHE: Dict[Tuple[str, int, int], ImageFont.FreeTypeFont] = {}
_RESOLVED_PINGFANG: Optional[str] = None


def _find_pingfang() -> str:
    global _RESOLVED_PINGFANG
    if _RESOLVED_PINGFANG is not None:
        return _RESOLVED_PINGFANG
    candidates = [
        PINGFANG_PATH,
        "/System/Library/AssetsV2/com_apple_MobileAsset_Font7/3419f2a427639ad8c8e139149a287865a90fa17e.asset/AssetData/PingFang.ttc",
    ]
    import glob as _glob
    candidates.extend(_glob.glob("/System/Library/AssetsV2/**/PingFang.ttc", recursive=True))
    candidates.extend([
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
    ])
    for p in candidates:
        if os.path.exists(p):
            try:
                ImageFont.truetype(p, 18, index=0)
                _RESOLVED_PINGFANG = p
                return p
            except Exception:
                pass
    _RESOLVED_PINGFANG = ""
    return ""


def get_font(size: int = 18, mono: bool = False, bold: bool = False, text: str = "") -> ImageFont.FreeTypeFont:
    has_cjk = any(ord(ch) > 0x2000 for ch in text)
    pf = _find_pingfang()
    path = MENLO_PATH if (mono and not has_cjk and os.path.exists(MENLO_PATH)) else pf
    idx = 2 if (bold and path and "PingFang" in path) else (1 if (bold and path == MENLO_PATH) else 0)
    key = (path, size, idx)
    if key not in _FONT_CACHE:
        for try_p, try_i in [(path, idx), (path, 0), (pf, 0), ("/System/Library/Fonts/STHeiti Medium.ttc", 0)]:
            if try_p and os.path.exists(try_p):
                try:
                    _FONT_CACHE[key] = ImageFont.truetype(try_p, size, index=try_i)
                    return _FONT_CACHE[key]
                except Exception:
                    pass
        _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def draw_pil_texts(frame_bgr: np.ndarray, commands: List[dict]) -> np.ndarray:
    """
    Renders crisp anti-aliased CJK + Latin typography and optional subtle pills/seals
    onto a BGR numpy frame using PIL and PingFang.ttc.
    Each command dict:
      {'text': str, 'pos': (x, y), 'size': int, 'color': (R,G,B) or (R,G,B,A),
       'mono': bool, 'bold': bool, 'anchor': 'lt'|'mt'|'rt'|'lm'|'mm'|'rm',
       'shadow': bool, 'bg': Optional[(R,G,B,A)], 'pad': int}
    """
    if not commands:
        return frame_bgr
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    base = Image.fromarray(rgb).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for cmd in commands:
        txt = cmd["text"]
        x, y = cmd["pos"]
        size = int(cmd.get("size", 18))
        font = get_font(size, mono=cmd.get("mono", False), bold=cmd.get("bold", False), text=txt)
        col = cmd.get("color", (236, 232, 220, 245))
        if len(col) == 3:
            col = (col[0], col[1], col[2], 245)
        anchor = cmd.get("anchor", "lt")
        bbox = draw.textbbox((x, y), txt, font=font, anchor=anchor)
        if cmd.get("bg") is not None:
            pad = int(cmd.get("pad", 5))
            border = cmd.get("border", None)
            draw.rectangle(
                [bbox[0] - pad, bbox[1] - pad + 1, bbox[2] + pad, bbox[3] + pad],
                fill=cmd["bg"],
                outline=border,
                width=1 if border else 0,
            )
        if cmd.get("shadow", True):
            draw.text((x + 1, y + 1), txt, font=font, fill=(4, 5, 7, min(220, col[3])), anchor=anchor)
        draw.text((x, y), txt, font=font, fill=col, anchor=anchor)

    out = Image.alpha_composite(base, overlay).convert("RGB")
    return cv2.cvtColor(np.asarray(out), cv2.COLOR_RGB2BGR)


# ---------------------------------------------------------------------------
# Multi-Run Corpus Loader (All 6 Runs = 906 slots = 458 surviving + 448 tombstones)
# ---------------------------------------------------------------------------

def load_all_runs(max_card_dim: int = 340) -> Dict:
    all_cards = []
    by_run: Dict[str, List[dict]] = {}
    run_meta = []
    total_slots = 0
    total_surviving = 0
    total_tombstones = 0

    for idx, (code, label, short_yr, base_dir, json_path, bgr_accent) in enumerate(RUN_SPECS):
        d = json.loads(json_path.read_text(encoding="utf-8"))
        cc = d.get("corpus_conservation_contract", {})
        surv = d.get("surviving_signs", [])
        n_tot = int(cc.get("canonical_ingest_total", len(surv)))
        n_surv = int(cc.get("surviving_verified_signs", len(surv)))
        n_tomb = int(cc.get("tombstone_lacunae_total", n_tot - n_surv))
        total_slots += n_tot
        total_surviving += n_surv
        total_tombstones += n_tomb

        run_cards = []
        for s in surv:
            cp = base_dir / s["card_path"]
            im = cv2.imread(str(cp), cv2.IMREAD_COLOR)
            if im is None or im.size == 0:
                continue
            ch, cw = im.shape[:2]
            if max(ch, cw) > max_card_dim:
                sc = max_card_dim / float(max(ch, cw))
                im = cv2.resize(im, (max(8, int(cw * sc)), max(8, int(ch * sc))), interpolation=cv2.INTER_AREA)

            rub_im = None
            rp = s.get("rubbing_path")
            if rp:
                p1 = base_dir / rp
                p2 = MS_BUILD / rp
                rpath = p1 if p1.exists() else (p2 if p2.exists() else None)
                if rpath is not None:
                    rim = cv2.imread(str(rpath), cv2.IMREAD_COLOR)
                    if rim is not None and rim.size > 0:
                        rh, rw = rim.shape[:2]
                        if max(rh, rw) > 220:
                            sc = 220.0 / float(max(rh, rw))
                            rim = cv2.resize(rim, (max(8, int(rw * sc)), max(8, int(rh * sc))), interpolation=cv2.INTER_AREA)
                        rub_im = rim

            pal = s.get("paleography", {}) or {}
            rec = {
                "run_idx": idx,
                "run_code": code,
                "run_label": label,
                "short_yr": short_yr,
                "accent_bgr": bgr_accent,
                "card_id": s["card_id"],
                "img": im,
                "rubbing": rub_im,
                "is_ghost": bool(s.get("is_ghost_sign", False)),
                "quality": float(s.get("quality", 1.0)),
                "peak_sec": float(s.get("peak_sec", 0.0)),
                "verbatim": str(pal.get("verbatim_text", "")).strip(),
                "english": str(pal.get("english_translation", "")).strip(),
                "lang": str(pal.get("language_mode", "en")),
                "slot_index": int(s.get("slot_index", 0)),
            }
            run_cards.append(rec)
            all_cards.append(rec)

        run_cards.sort(key=lambda x: x["quality"], reverse=True)
        by_run[code] = run_cards
        run_meta.append({
            "idx": idx,
            "code": code,
            "label": label,
            "short_yr": short_yr,
            "accent_bgr": bgr_accent,
            "total": n_tot,
            "surviving": n_surv,
            "tombstones": n_tomb,
            "ghosts": sum(1 for x in run_cards if x["is_ghost"]),
        })

    return {
        "all_cards": all_cards,
        "by_run": by_run,
        "run_meta": run_meta,
        "total_slots": total_slots,
        "total_surviving": total_surviving,
        "total_tombstones": total_tombstones,
    }


# ---------------------------------------------------------------------------
# Strict UV-Invariant Upright Unmirrored SignCard Blitter
# ---------------------------------------------------------------------------

def canonicalize_upright_unmirrored_quad(quad_xy, card_aspect: float, pad: float = 0.04, min_dim: float = 8.0):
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
    target_ar = max(0.32, min(3.4, float(card_aspect)))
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


def warp_card_onto_quad(
    frame: np.ndarray,
    card_bgr: np.ndarray,
    raw_quad_xy,
    border_bgr: Optional[Tuple[int, int, int]] = (180, 192, 208),
    brightness: float = 1.0,
    alpha: float = 1.0,
    pad: float = 0.0,
    min_dim: float = 7.0,
    vermilion_seal: bool = False,
    audit: Optional[Dict[str, int]] = None,
) -> bool:
    H, W = frame.shape[:2]
    if card_bgr is None or card_bgr.size == 0 or alpha <= 0.03:
        return False
    ch, cw = card_bgr.shape[:2]
    q = canonicalize_upright_unmirrored_quad(raw_quad_xy, cw / max(1.0, float(ch)), pad=pad, min_dim=min_dim)
    if q is None:
        return False
    if np.any(np.isnan(q)) or np.any(q[:, 0] < -200) or np.any(q[:, 0] > W + 200) or np.any(q[:, 1] < -200) or np.any(q[:, 1] > H + 200):
        return False
    area = cv2.contourArea(q)
    if area < 48 or area > W * H * 0.30:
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
    if alpha >= 0.98:
        roi[mask > 0] = warped[mask > 0]
    else:
        m = mask > 0
        roi[m] = (roi[m].astype(np.float32) * (1.0 - alpha) + warped[m].astype(np.float32) * alpha).astype(np.uint8)

    if border_bgr is not None:
        cv2.polylines(frame, [q.astype(np.int32)], True, border_bgr, 1, cv2.LINE_AA)

    if vermilion_seal:
        # Small crisp vermilion archival chop in top-right corner of the card
        tr = q[1]
        tl = q[0]
        br = q[2]
        v_left = (tl - tr) * 0.18
        v_down = (br - tr) * 0.22
        if np.linalg.norm(v_left) >= 3.0 and np.linalg.norm(v_down) >= 3.0:
            p0 = tr + v_left * 0.22 + v_down * 0.22
            seal_poly = np.array([p0, p0 + v_left, p0 + v_left + v_down, p0 + v_down], dtype=np.int32)
            cv2.fillConvexPoly(frame, seal_poly, (48, 52, 212))
            cv2.polylines(frame, [seal_poly], True, (110, 120, 245), 1, cv2.LINE_AA)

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
    border_bgr: Optional[Tuple[int, int, int]] = (182, 194, 206),
    brightness: float = 1.0,
    alpha: float = 1.0,
    vermilion_seal: bool = False,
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
    rad = math.radians(max(-16.0, min(16.0, tilt_deg)))
    ca, sa = math.cos(rad), math.sin(rad)
    corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
    rot = np.stack([corners[:, 0] * ca - corners[:, 1] * sa + cx,
                    corners[:, 0] * sa + corners[:, 1] * ca + cy], axis=-1)
    return warp_card_onto_quad(
        frame, card_bgr, rot,
        border_bgr=border_bgr, brightness=brightness, alpha=alpha,
        pad=0.0, min_dim=6.5, vermilion_seal=vermilion_seal, audit=audit,
    )


def project_3d(pts_xyz: np.ndarray, cam_pos: np.ndarray, pitch: float, yaw: float, roll: float,
               W: int, H: int, fov: float):
    rel = pts_xyz - cam_pos[None, :]
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)

    # Yaw around Y
    x1 = cy * rel[:, 0] - sy * rel[:, 2]
    z1 = sy * rel[:, 0] + cy * rel[:, 2]
    y1 = rel[:, 1]
    # Pitch around X
    y2 = cp * y1 - sp * z1
    z2 = sp * y1 + cp * z1
    x2 = x1
    # Roll around Z
    x3 = cr * x2 - sr * y2
    y3 = sr * x2 + cr * y2
    z3 = z2

    z_safe = np.maximum(0.25, z3)
    u = (W * 0.5) + (x3 / z_safe) * fov
    v = (H * 0.5) - (y3 / z_safe) * fov
    return u, v, z3


# ---------------------------------------------------------------------------
# Procedural Audio & FFmpeg Muxing
# ---------------------------------------------------------------------------

def write_stereo_wav(wav_path: Path, left: np.ndarray, right: np.ndarray, sr: int = 44100):
    n = min(len(left), len(right))
    l = np.asarray(left[:n], dtype=np.float64)
    r = np.asarray(right[:n], dtype=np.float64)
    # Smooth fade in/out (0.6s)
    fade = min(int(0.6 * sr), n // 6)
    env = np.ones(n, dtype=np.float64)
    env[:fade] = np.linspace(0.0, 1.0, fade)
    env[-fade:] = np.linspace(1.0, 0.0, fade)
    l *= env
    r *= env
    peak = max(float(np.max(np.abs(l))), float(np.max(np.abs(r))), 1e-6)
    scale = 0.72 / peak
    l = np.clip(l * scale * 32767.0, -32767, 32767).astype(np.int16)
    r = np.clip(r * scale * 32767.0, -32767, 32767).astype(np.int16)
    interleaved = np.empty(n * 2, dtype=np.int16)
    interleaved[0::2] = l
    interleaved[1::2] = r
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())


def synth_audio_op04(duration_sec: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """Shepard-Risset helical harmonic drone + subtle silk/bamboo tension creaks."""
    n = int(duration_sec * sr)
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    # 5-octave Shepard-Risset slow glide
    base_f = 55.0
    for k in range(5):
        phase_oct = (k + t * 0.055) % 5.0
        freq = base_f * (2.0 ** phase_oct)
        gauss = np.exp(-0.5 * ((phase_oct - 2.3) / 1.15) ** 2)
        phi = 2.0 * np.pi * np.cumsum(freq) / sr
        pan = 0.5 + 0.35 * np.sin(0.35 * t + k * 1.2)
        sig = gauss * np.sin(phi) * 0.24
        left += sig * (1.0 - pan)
        right += sig * pan
    # Pentatonic resonant chime pulses at epoch crossings
    rng = np.random.default_rng(404)
    notes = [220.0, 261.63, 293.66, 329.63, 392.0, 440.0]
    for i, f0 in enumerate(notes):
        t0 = 1.4 + i * (duration_sec - 2.8) / len(notes)
        idx = int(t0 * sr)
        dur = min(int(2.6 * sr), n - idx)
        if dur > 0:
            lt = np.linspace(0.0, dur / sr, dur, endpoint=False)
            chime = np.exp(-lt * 1.9) * (0.18 * np.sin(2 * np.pi * f0 * lt) + 0.07 * np.sin(2 * np.pi * f0 * 2.003 * lt))
            p = 0.25 + 0.5 * (i % 2)
            left[idx:idx + dur] += chime * (1.0 - p)
            right[idx:idx + dur] += chime * p
    # Subtle filtered silk tension whisper
    noise = rng.normal(0.0, 1.0, n)
    ker = np.ones(64) / 64.0
    silk = np.convolve(noise, ker, mode="same") * (0.04 + 0.03 * np.sin(2 * np.pi * 0.18 * t))
    left += silk * 0.9
    right += silk * 1.1
    return left, right


def synth_audio_op08(duration_sec: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """Nocturnal Pingyuan estuary: deep resonant water silence, gentle pole-dip droplets, stereo reed rustle."""
    n = int(duration_sec * sr)
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    # Deep calm estuary floor
    drone = 0.16 * np.sin(2 * np.pi * 65.41 * t) * (0.8 + 0.2 * np.sin(0.25 * t))
    drone += 0.09 * np.sin(2 * np.pi * 98.0 * t + 0.4) * (0.7 + 0.3 * np.cos(0.19 * t))
    left = drone * 0.95
    right = drone * 1.05
    # Gentle oar-dip water droplets
    rng = np.random.default_rng(808)
    for k in range(11):
        t0 = 0.8 + k * 1.32 + rng.uniform(-0.18, 0.18)
        idx = int(t0 * sr)
        dur = min(int(0.42 * sr), n - idx)
        if idx >= 0 and dur > 0:
            lt = np.linspace(0.0, dur / sr, dur, endpoint=False)
            f_start = rng.uniform(420.0, 740.0)
            f_sweep = f_start * (1.0 + 0.45 * (1.0 - np.exp(-lt * 18.0)))
            phi = 2 * np.pi * np.cumsum(f_sweep) / sr
            drop = 0.22 * np.exp(-lt * 11.5) * np.sin(phi)
            pan = rng.uniform(0.18, 0.82)
            left[idx:idx + dur] += drop * (1.0 - pan)
            right[idx:idx + dur] += drop * pan
    # Soft stereo-panned dry reed rustle
    raw = rng.normal(0.0, 1.0, n)
    band = raw - np.convolve(raw, np.ones(18) / 18.0, mode="same")
    band = np.convolve(band, np.ones(5) / 5.0, mode="same")
    sway = 0.045 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.14 * t))
    left += band * sway * (0.6 + 0.4 * np.sin(0.22 * t))
    right += band * sway * (0.6 - 0.4 * np.sin(0.22 * t))
    return left, right


def synth_audio_op09(duration_sec: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """Morton Octree: optical-instrument clicks + octave frequency-doubling matching 2^3 splits + brush wash."""
    n = int(duration_sec * sr)
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    left = 0.14 * np.sin(2 * np.pi * 73.42 * t) * (0.85 + 0.15 * np.sin(0.3 * t))
    right = 0.14 * np.sin(2 * np.pi * 110.0 * t + 0.5) * (0.85 + 0.15 * np.cos(0.27 * t))
    # Octave-doubling harmonic layers entering at LOD 0 -> LOD 4 -> LOD 8
    oct_freqs = [146.83, 293.66, 587.33, 880.0]
    enters = [0.5, 4.0, 8.0, 11.2]
    for i, (f0, te) in enumerate(zip(oct_freqs, enters)):
        gate = np.clip((t - te) / 1.2, 0.0, 1.0)
        sig = gate * (0.11 / (1.0 + 0.35 * i)) * np.sin(2 * np.pi * f0 * t)
        left += sig * (0.65 if i % 2 == 0 else 0.35)
        right += sig * (0.35 if i % 2 == 0 else 0.65)
    # Crisp optical Morton-split clicks
    rng = np.random.default_rng(909)
    click_times = [1.2, 2.8, 4.0, 5.1, 6.2, 7.3, 8.0, 8.8, 9.6, 10.4, 11.2, 12.2, 13.4, 14.6]
    for k, tc in enumerate(click_times):
        idx = int(tc * sr)
        dur = min(int(0.085 * sr), n - idx)
        if dur > 0:
            lt = np.linspace(0.0, dur / sr, dur, endpoint=False)
            f_c = 1100.0 + (k % 4) * 420.0
            clk = 0.24 * np.exp(-lt * 65.0) * np.sin(2 * np.pi * f_c * lt)
            p = 0.2 + 0.6 * ((k * 0.37) % 1.0)
            left[idx:idx + dur] += clk * (1.0 - p)
            right[idx:idx + dur] += clk * p
    # Brush-on-paper wash
    wash = np.convolve(rng.normal(0.0, 1.0, n), np.ones(48) / 48.0, mode="same") * 0.04
    left += wash
    right += wash
    return left, right


def synth_audio_twin(duration_sec: float, sr: int = 44100) -> Tuple[np.ndarray, np.ndarray]:
    """Asian Hate Reverse-Twin: stereo counterpoint (L: 2021 cool high bell; R: 2026 grounded cadence) converging."""
    n = int(duration_sec * sr)
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    # Left channel: 2021 cool harmonic fifth (A2 + E3)
    left = 0.16 * np.sin(2 * np.pi * 110.0 * t) + 0.10 * np.sin(2 * np.pi * 164.81 * t)
    # Right channel: 2026 warm grounded cadence (D2 + A2)
    right = 0.18 * np.sin(2 * np.pi * 73.42 * t) + 0.11 * np.sin(2 * np.pi * 110.0 * t + 0.3)
    # Alternating bridge-plank pulses (L=2021, R=2026)
    notes_21 = [440.0, 523.25, 587.33, 659.25, 587.33, 523.25]
    notes_26 = [220.0, 261.63, 293.66, 329.63, 392.00, 329.63]
    for i in range(12):
        t0 = 1.0 + i * 1.32
        idx = int(t0 * sr)
        dur = min(int(1.6 * sr), n - idx)
        if dur > 0:
            lt = np.linspace(0.0, dur / sr, dur, endpoint=False)
            f21 = notes_21[i % len(notes_21)]
            f26 = notes_26[i % len(notes_26)]
            s21 = 0.15 * np.exp(-lt * 2.8) * np.sin(2 * np.pi * f21 * lt)
            s26 = 0.17 * np.exp(-lt * 2.3) * (np.sin(2 * np.pi * f26 * lt) + 0.3 * np.sin(2 * np.pi * f26 * 2.0 * lt))
            conv = np.clip((t0 - 11.5) / 5.5, 0.0, 1.0)
            left[idx:idx + dur] += s21 * (0.85 - 0.3 * conv) + s26 * (0.2 + 0.3 * conv)
            right[idx:idx + dur] += s26 * (0.85 - 0.3 * conv) + s21 * (0.2 + 0.3 * conv)
    # Act III unified warm resolution chord (12s..18s)
    gate3 = np.clip((t - 12.0) / 2.2, 0.0, 1.0)
    chord = gate3 * (0.09 * np.sin(2 * np.pi * 220.0 * t) + 0.07 * np.sin(2 * np.pi * 293.66 * t) + 0.06 * np.sin(2 * np.pi * 329.63 * t))
    left += chord
    right += chord
    return left, right


class FFmpegPipeWriter:
    def __init__(self, out_mp4: Path, wav_path: Path, W: int, H: int, fps: int = 30, crf: int = 23):
        self.out_mp4 = out_mp4
        self.wav_path = wav_path
        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "bgr24", "-r", str(fps),
            "-i", "-",
            "-i", str(wav_path),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "medium",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame_bgr: np.ndarray):
        self.proc.stdin.write(frame_bgr.tobytes())

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        rc = self.proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {rc} for {self.out_mp4}")


# ---------------------------------------------------------------------------
# Procedural Xuan-Silk Ink Wash Texture Generator
# ---------------------------------------------------------------------------

def make_shan_shui_strip(width: int = 1600, height: int = 220, seed: int = 42) -> np.ndarray:
    """Generates a warm mineral-ochre Xuan-silk ink-wash handscroll strip (BGR)."""
    rng = np.random.default_rng(seed)
    y_norm = np.linspace(0.0, 1.0, height)[:, None]
    x_norm = np.linspace(0.0, 1.0, width)[None, :]

    # Warm Xuan silk base (BGR)
    base_b = 152.0 - 18.0 * y_norm + 6.0 * np.sin(x_norm * 22.0)
    base_g = 178.0 - 14.0 * y_norm + 5.0 * np.cos(x_norm * 17.0)
    base_r = 196.0 - 10.0 * y_norm + 4.0 * np.sin(x_norm * 13.0)
    silk = np.stack([base_b, base_g, base_r], axis=-1)

    # Fine paper fiber grain
    grain = rng.normal(0.0, 4.5, (height, width, 1))
    silk = np.clip(silk + grain, 0, 255).astype(np.uint8)

    # Multi-layer mineral mountain silhouettes & celadon washes
    for layer, (amp, freq, y_base, col_bgr) in enumerate([
        (0.22, 5.0, 0.56, (108, 126, 112)),  # distant celadon ridge
        (0.28, 9.0, 0.68, (76, 92, 86)),     # mid pine-ink mountain
        (0.18, 15.0, 0.80, (48, 56, 54)),    # foreground dark ink escarpment
    ]):
        xs = np.arange(width)
        profile = (
            y_base
            - amp * (0.5 + 0.5 * np.sin(2 * np.pi * freq * xs / width + layer * 1.7))
            - 0.08 * np.sin(2 * np.pi * (freq * 2.3) * xs / width + layer)
            - 0.04 * np.cos(2 * np.pi * (freq * 4.7) * xs / width)
        )
        ys = np.clip((profile * height).astype(np.int32), 10, height - 4)
        pts = np.vstack([np.column_stack([xs, ys]), [[width - 1, height - 1], [0, height - 1]]])
        layer_img = silk.copy()
        cv2.fillPoly(layer_img, [pts], col_bgr)
        silk = cv2.addWeighted(silk, 0.42, layer_img, 0.58, 0)
        # Ink contour ridge line
        cv2.polylines(silk, [np.column_stack([xs, ys])], False, (34, 40, 38), 1, cv2.LINE_AA)

    # Subtle mineral-gold horizontal river mist lines
    for _ in range(18):
        yy = int(rng.integers(int(height * 0.2), int(height * 0.88)))
        x0 = int(rng.integers(0, width - 120))
        x1 = x0 + int(rng.integers(60, 220))
        cv2.line(silk, (x0, yy), (min(width - 1, x1), yy), (186, 206, 214), 1, cv2.LINE_AA)

    return silk


def make_vignette(W: int, H: int, strength: float = 0.35) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    r2 = nx * nx + ny * ny
    v = np.clip(1.0 - strength * np.maximum(0.0, r2 - 0.35), 0.35, 1.0)
    return v[:, :, None]


# ===========================================================================
# FILM 1: OP-04 HELICAL SCROLL TORSION
# ===========================================================================

def render_op04_frame(
    W: int, H: int, t_norm: float, corpus: dict,
    silk_strip: np.ndarray, bg_base: np.ndarray, vignette: np.ndarray, audit: Dict[str, int]
) -> np.ndarray:
    frame = bg_base.copy()
    fov = W * 0.88
    sc = W / 1280.0

    # Camera pulls smoothly back along the helical Z axis with gentle damped Frenet roll
    cam_z = -4.2 - 3.6 * t_norm + 0.45 * math.sin(2.0 * math.pi * t_norm)
    cam_x = 0.55 * math.sin(2.0 * math.pi * t_norm * 0.8)
    cam_y = 0.32 * math.cos(2.0 * math.pi * t_norm * 0.6)
    cam_pos = np.array([cam_x, cam_y, cam_z], dtype=np.float64)
    yaw = -0.06 * math.sin(2.0 * math.pi * t_norm)
    pitch = 0.04 * math.cos(2.0 * math.pi * t_norm)
    roll = 0.14 * math.sin(2.0 * math.pi * t_norm * 0.5)  # smooth, motion-sickness-safe

    # Parametric 3D helical ribbon: 4.6 full coils across 6 runs (2020.06 -> 2026.12)
    N_SEG = 260
    s_vals = np.linspace(0.0, 1.0, N_SEG)
    spin = t_norm * 2.2 * math.pi
    theta = s_vals * (4.6 * 2.0 * math.pi) - spin
    radius = 0.65 + 4.35 * (s_vals ** 1.12)
    z_axis = 13.5 * (1.0 - s_vals) + 0.8  # tight inner core deep at z=14.3, outer coil near camera

    # Ribbon width expands with radius; inner band = silk, outer band = wireframe cage
    half_w = 0.24 + 0.42 * s_vals
    cx = radius * np.cos(theta)
    cy = radius * np.sin(theta)
    cz = z_axis

    # Inner edge & outer edge along Z-tangent + slight helical torsion tilt
    r_in = radius - half_w * 0.45
    r_out = radius + half_w * 0.55
    p_in = np.stack([r_in * np.cos(theta), r_in * np.sin(theta), cz - half_w * 0.55], axis=-1)
    p_out = np.stack([r_out * np.cos(theta), r_out * np.sin(theta), cz + half_w * 0.55], axis=-1)
    p_cage_out = np.stack([(r_out + 0.28 + 0.18 * s_vals) * np.cos(theta),
                           (r_out + 0.28 + 0.18 * s_vals) * np.sin(theta),
                           cz + half_w * 0.72], axis=-1)
    p_crimson = np.stack([(r_out + 0.12 + 0.10 * s_vals) * np.cos(theta + 0.04 * np.sin(s_vals * 18.0 + t_norm * 6.0)),
                          (r_out + 0.12 + 0.10 * s_vals) * np.sin(theta + 0.04 * np.sin(s_vals * 18.0 + t_norm * 6.0)),
                          cz + half_w * 0.30], axis=-1)
    p_gold = np.stack([(r_in + 0.10) * np.cos(theta - 0.03 * np.cos(s_vals * 14.0)),
                       (r_in + 0.10) * np.sin(theta - 0.03 * np.cos(s_vals * 14.0)),
                       cz - half_w * 0.18], axis=-1)

    u_in, v_in, z_in = project_3d(p_in, cam_pos, pitch, yaw, roll, W, H, fov)
    u_out, v_out, z_out = project_3d(p_out, cam_pos, pitch, yaw, roll, W, H, fov)
    u_co, v_co, z_co = project_3d(p_cage_out, cam_pos, pitch, yaw, roll, W, H, fov)
    u_cr, v_cr, z_cr = project_3d(p_crimson, cam_pos, pitch, yaw, roll, W, H, fov)
    u_gd, v_gd, z_gd = project_3d(p_gold, cam_pos, pitch, yaw, roll, W, H, fov)

    # Draw silk ribbon quads sorted back-to-front by Z depth
    sh, sw = silk_strip.shape[:2]
    seg_order = np.argsort(0.5 * (z_in[:-1] + z_out[1:]))[::-1]

    for i in seg_order:
        zm = 0.5 * (z_in[i] + z_out[i + 1])
        if zm < 0.8 or zm > 24.0:
            continue
        quad = np.array([
            [u_in[i], v_in[i]],
            [u_in[i + 1], v_in[i + 1]],
            [u_out[i + 1], v_out[i + 1]],
            [u_out[i], v_out[i]],
        ], dtype=np.float32)
        if np.any(quad[:, 0] < -260) or np.any(quad[:, 0] > W + 260) or np.any(quad[:, 1] < -260) or np.any(quad[:, 1] > H + 260):
            continue

        # Depth atmospheric shading
        atten = max(0.22, min(1.0, 1.15 - zm / 19.5))
        # Sample warm silk + mineral ink color from silk_strip
        sx = int((s_vals[i] * (sw - 2)))
        col_top = silk_strip[int(sh * 0.35), sx].astype(np.float32)
        col_bot = silk_strip[int(sh * 0.72), sx].astype(np.float32)
        col = (0.55 * col_top + 0.45 * col_bot) * atten
        cv2.fillConvexPoly(frame, quad.astype(np.int32), tuple(int(c) for c in col))

        # Subtle painted ridge stripe inside the ribbon
        mid_a = 0.55 * quad[0] + 0.45 * quad[3]
        mid_b = 0.55 * quad[1] + 0.45 * quad[2]
        ridge_col = tuple(int(c * 0.55) for c in col)
        cv2.line(frame, tuple(mid_a.astype(int)), tuple(mid_b.astype(int)), ridge_col, 1, cv2.LINE_AA)

        # Outer wireframe armature ribs (bone-white / silver lattice)
        wf_c = int(175 * atten)
        wf_bgr = (wf_c, int(wf_c * 0.98), int(wf_c * 0.94))
        cv2.line(frame, (int(u_out[i]), int(v_out[i])), (int(u_out[i + 1]), int(v_out[i + 1])), wf_bgr, 1, cv2.LINE_AA)
        cv2.line(frame, (int(u_co[i]), int(v_co[i])), (int(u_co[i + 1]), int(v_co[i + 1])), (int(wf_c * 0.75), int(wf_c * 0.74), int(wf_c * 0.72)), 1, cv2.LINE_AA)
        if i % 3 == 0:
            cv2.line(frame, (int(u_in[i]), int(v_in[i])), (int(u_co[i]), int(v_co[i])), (int(wf_c * 0.65), int(wf_c * 0.65), int(wf_c * 0.65)), 1, cv2.LINE_AA)

        # Luminous crimson torsion axis line & warm white thread
        cr_col = (int(62 * atten), int(76 * atten), int(238 * atten))
        gd_col = (int(180 * atten), int(218 * atten), int(242 * atten))
        cv2.line(frame, (int(u_cr[i]), int(v_cr[i])), (int(u_cr[i + 1]), int(v_cr[i + 1])), cr_col, max(1, int(round(1.6 * sc * atten))), cv2.LINE_AA)
        cv2.line(frame, (int(u_gd[i]), int(v_gd[i])), (int(u_gd[i + 1]), int(v_gd[i + 1])), gd_col, 1, cv2.LINE_AA)

    # Mount upright orbiting SignCards from all 6 runs along the outer wireframe lattice (sorted back-to-front)
    card_draws = []
    # Pick 78 crisp cards distributed across all 6 runs (13 per run)
    for r_idx, meta in enumerate(corpus["run_meta"]):
        rcards = corpus["by_run"][meta["code"]]
        n_pick = min(13, len(rcards))
        for j in range(n_pick):
            s_c = (r_idx + (j + 0.4) / n_pick) / 6.0
            s_c = 0.08 + 0.89 * s_c
            th = s_c * (4.6 * 2.0 * math.pi) - spin
            rad = 0.65 + 4.35 * (s_c ** 1.12) + 0.25 + 0.36 * s_c
            zz = 13.5 * (1.0 - s_c) + 0.8
            pt = np.array([[rad * math.cos(th), rad * math.sin(th), zz]], dtype=np.float64)
            uc, vc, zc = project_3d(pt, cam_pos, pitch, yaw, roll, W, H, fov)
            if 1.0 < zc[0] < 19.5 and -80 < uc[0] < W + 80 and -80 < vc[0] < H + 80:
                card_draws.append((float(zc[0]), float(uc[0]), float(vc[0]), s_c, rcards[j]))

    card_draws.sort(key=lambda x: x[0], reverse=True)
    for zc, uc, vc, s_c, rec in card_draws:
        atten = max(0.38, min(1.0, 1.12 - zc / 19.0))
        sz = (440.0 * sc) / max(1.8, zc)
        sz = max(16.0 * sc, min(92.0 * sc, sz))
        border = (78, 86, 232) if rec["is_ghost"] else (208, 214, 222)
        tilt = 5.5 * math.sin(s_c * 14.0 + t_norm * 4.0)
        blit_card_upright(
            frame, rec["img"], uc, vc,
            max_w=sz * 1.22, max_h=sz,
            tilt_deg=tilt, border_bgr=border,
            brightness=0.72 + 0.28 * atten,
            vermilion_seal=rec["is_ghost"] and sz > 28 * sc,
            audit=audit,
        )

    # Apply subtle vignette
    frame = np.clip(frame.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    # Epoch callout leader lines on the 6 runs
    texts = [
        {"text": "SCION-OP-04 // HELICAL SCROLL TORSION · 螺旋卷軸扭轉", "pos": (int(28 * sc), int(22 * sc)),
         "size": int(20 * sc), "color": (240, 236, 226, 250), "bold": True},
        {"text": f"6 BROOKLYN BRIDGE & FOLEY SQ RUNS (2020–2026)  |  906 SLOTS (458 SURVIVING · 448 TOMBSTONES)",
         "pos": (int(28 * sc), int(50 * sc)), "size": int(13 * sc), "color": (190, 184, 170, 225), "mono": True},
        {"text": f"θ-PHASE: {(spin % (2*math.pi)):.2f} rad   //   FRENET AXIAL GLIDE   //   0% UV INVERSION",
         "pos": (int(W - 28 * sc), int(H - 28 * sc)), "size": int(12 * sc), "color": (224, 118, 108, 230),
         "mono": True, "anchor": "rt"},
    ]

    for r_idx, meta in enumerate(corpus["run_meta"]):
        s_e = 0.14 + 0.80 * (r_idx / 5.0)
        th = s_e * (4.6 * 2.0 * math.pi) - spin
        rad = 0.65 + 4.35 * (s_e ** 1.12) + 0.35
        zz = 13.5 * (1.0 - s_e) + 0.8
        pt = np.array([[rad * math.cos(th), rad * math.sin(th), zz]], dtype=np.float64)
        ue, ve, ze = project_3d(pt, cam_pos, pitch, yaw, roll, W, H, fov)
        x0, y0 = int(ue[0]), int(ve[0])
        if 75 * sc < x0 < W - 150 * sc and 85 * sc < y0 < H - 65 * sc and 1.2 < ze[0] < 17.0:
            dx = int(52 * sc) if x0 > W * 0.5 else int(-52 * sc)
            dy = int(-32 * sc) if y0 < H * 0.55 else int(32 * sc)
            x1, y1 = x0 + dx, y0 + dy
            x2 = x1 + (int(86 * sc) if dx > 0 else int(-86 * sc))
            cv2.circle(frame, (x0, y0), max(2, int(3 * sc)), (90, 102, 238), -1, cv2.LINE_AA)
            cv2.line(frame, (x0, y0), (x1, y1), (185, 182, 175), 1, cv2.LINE_AA)
            cv2.line(frame, (x1, y1), (x2, y1), (185, 182, 175), 1, cv2.LINE_AA)
            texts.append({
                "text": meta["label"],
                "pos": (x1 + (int(4 * sc) if dx > 0 else int(-4 * sc)), y1 - int(4 * sc)),
                "size": int(12 * sc),
                "color": (238, 234, 222, 240),
                "mono": True,
                "anchor": "lb" if dx > 0 else "rb",
                "bg": (10, 12, 16, 175),
                "pad": 3,
            })

    frame = draw_pil_texts(frame, texts)
    return frame


# ===========================================================================
# FILM 2: OP-08 PINGYUAN ESTUARY DISPERSAL
# ===========================================================================

def _build_sandbar_polygons():
    """Defines 5 braided alluvial sandbar polygons in world (x, z) coordinates with generous ~0.54 open water."""
    # World space: x in [-10, 10], z (depth into horizon) in [2.5, 22.0]
    bars = [
        # Left foreground bank
        [(-9.8, 3.2), (-5.2, 3.5), (-3.0, 5.2), (-2.6, 7.6), (-4.4, 9.2), (-8.8, 9.6), (-10.2, 6.2)],
        # Center-left mid island
        [(-5.6, 10.6), (-1.4, 10.2), (0.4, 12.2), (-0.8, 14.8), (-4.2, 15.2), (-6.8, 13.0)],
        # Bottom foreground shoal tip
        [(-2.4, 2.2), (0.8, 2.2), (1.4, 3.6), (-0.4, 4.6), (-2.6, 3.8)],
        # Right mid-far delta bank
        [(3.2, 8.2), (8.6, 7.6), (10.5, 11.2), (9.4, 14.8), (4.6, 14.2), (2.4, 11.4)],
        # Far horizon shoal
        [(-1.2, 16.8), (4.8, 16.4), (7.6, 18.6), (5.2, 20.6), (-0.4, 20.2), (-2.8, 18.4)],
    ]
    return bars


def render_op08_frame(
    W: int, H: int, t_norm: float, corpus: dict,
    vignette: np.ndarray, audit: Dict[str, int]
) -> np.ndarray:
    # Pitch-black mirror estuary water (liubai ~0.54 negative space)
    frame = np.full((H, W, 3), (4, 5, 7), dtype=np.uint8)
    sc = W / 1280.0
    horizon_y = int(H * 0.29)

    # Ultra-subtle low-horizon Xuan mist glow band
    mist = np.zeros_like(frame)
    for dy in range(-55, 75):
        yy = horizon_y + int(dy * sc)
        if 0 <= yy < H:
            g = math.exp(-0.5 * (dy / 28.0) ** 2)
            v = int(20 * g)
            mist[yy, :, :] = (v, int(v * 1.06), int(v * 1.12))
    frame = cv2.add(frame, mist)

    # High-altitude oblique pingyuan camera gliding ultra-slowly rightward and forward
    cam_pos = np.array([-0.85 + 1.70 * t_norm, 3.45 - 0.12 * math.sin(math.pi * t_norm), -2.2 + 0.95 * t_norm], dtype=np.float64)
    pitch = -0.32
    yaw = 0.04 * math.sin(2.0 * math.pi * t_norm * 0.5)
    fov = W * 0.86

    def proj_xz(pts_xz: np.ndarray, y_val: float = 0.0):
        pts3 = np.stack([pts_xz[:, 0], np.full(len(pts_xz), y_val), pts_xz[:, 1]], axis=-1)
        return project_3d(pts3, cam_pos, pitch, yaw, 0.0, W, H, fov)

    bars = _build_sandbar_polygons()

    # Draw braided alluvial sandbars with Xuan silt fill, reed micro-strokes, and razor-thin crimson shoreline contours
    for b_idx, poly in enumerate(bars):
        # Subdivide polygon smoothly for organic river curves
        pts = np.array(poly, dtype=np.float64)
        u, v, z = proj_xz(pts, 0.0)
        if np.all(z < 0.8):
            continue
        screen_poly = np.column_stack([u, v]).astype(np.int32)
        zm = float(np.mean(z))
        atten = max(0.30, min(1.0, 1.12 - zm / 24.0))

        # Xuan silt mudflat base
        silt_bgr = (int(34 * atten), int(38 * atten), int(42 * atten))
        cv2.fillPoly(frame, [screen_poly], silt_bgr)

        # Inner bright sandbar terrace
        centroid = np.mean(pts, axis=0)
        inner_pts = centroid + 0.78 * (pts - centroid)
        ui, vi, _ = proj_xz(inner_pts, 0.01)
        inner_poly = np.column_stack([ui, vi]).astype(np.int32)
        terrace_bgr = (int(56 * atten), int(62 * atten), int(68 * atten))
        cv2.fillPoly(frame, [inner_poly], terrace_bgr)

        # Outer concentric water-level contour (faint silver)
        outer_pts = centroid + 1.07 * (pts - centroid)
        uo, vo, _ = proj_xz(outer_pts, 0.0)
        cv2.polylines(frame, [np.column_stack([uo, vo]).astype(np.int32)], True,
                      (int(52 * atten), int(58 * atten), int(64 * atten)), 1, cv2.LINE_AA)

        # Razor-thin luminous crimson shoreline contour
        cv2.polylines(frame, [screen_poly], True,
                      (int(64 * atten), int(74 * atten), int(218 * atten)), 1, cv2.LINE_AA)

        # Fine ink reed micro-strokes along sandbar rims (gentle wind sway)
        rng = np.random.default_rng(800 + b_idx * 31)
        for _ in range(38):
            k0 = int(rng.integers(0, len(pts)))
            k1 = (k0 + 1) % len(pts)
            frac = rng.uniform(0.0, 1.0)
            p_edge = pts[k0] * (1.0 - frac) + pts[k1] * frac
            p_in = centroid + 0.86 * (p_edge - centroid) + rng.normal(0.0, 0.16, 2)
            ur, vr, zr = proj_xz(p_in[None, :], 0.02)
            if 1.0 < zr[0] < 22.0:
                rx, ry = int(ur[0]), int(vr[0])
                rh = max(2, int((16.0 * sc) / max(1.8, zr[0])))
                sway = int(round(math.sin(t_norm * 2.0 * math.pi + b_idx + rx * 0.03) * 2.0 * sc))
                cv2.line(frame, (rx, ry), (rx + sway, ry - rh),
                         (int(88 * atten), int(96 * atten), int(94 * atten)), 1, cv2.LINE_AA)

    # Partition cards: Broadcast-surviving signs on bright sandbars vs Ghost Signs drifting in open estuary water
    witnessed = [c for c in corpus["all_cards"] if not c["is_ghost"]]
    ghosts = [c for c in corpus["all_cards"] if c["is_ghost"]]
    witnessed.sort(key=lambda x: x["quality"], reverse=True)
    ghosts.sort(key=lambda x: x["quality"], reverse=True)

    # 1) Mount Broadcast-Surviving SignCards on the 5 bright sandbar terraces
    sandbar_draws = []
    w_idx = 0
    for b_idx, poly in enumerate(bars):
        pts = np.array(poly, dtype=np.float64)
        c_xy = np.mean(pts, axis=0)
        rng = np.random.default_rng(1800 + b_idx * 17)
        n_cards = 8 if b_idx in (0, 1, 3) else 5
        for j in range(n_cards):
            ang = (j / max(1, n_cards)) * 2.0 * math.pi + b_idx * 0.6
            rad_f = 0.25 + 0.42 * rng.uniform(0.0, 1.0)
            v_pick = pts[j % len(pts)]
            px = c_xy[0] + (v_pick[0] - c_xy[0]) * rad_f
            pz = c_xy[1] + (v_pick[1] - c_xy[1]) * rad_f
            u, v, z = proj_xz(np.array([[px, pz]]), 0.04)
            if 1.2 < z[0] < 22.0 and -60 < u[0] < W + 60 and horizon_y < v[0] < H + 40:
                sandbar_draws.append((float(z[0]), float(u[0]), float(v[0]), witnessed[w_idx % len(witnessed)]))
                w_idx += 1

    sandbar_draws.sort(key=lambda x: x[0], reverse=True)
    for zc, uc, vc, rec in sandbar_draws:
        atten = max(0.42, min(1.0, 1.15 - zc / 23.0))
        sz = max(18.0 * sc, min(68.0 * sc, (340.0 * sc) / max(2.0, zc)))
        blit_card_upright(
            frame, rec["img"], uc, vc,
            max_w=sz * 1.25, max_h=sz,
            tilt_deg=0.0, border_bgr=(206, 212, 218),
            brightness=0.78 + 0.22 * atten,
            vermilion_seal=False, audit=audit,
        )

    # 2) Ghost Signs drifting as vermilion-stamped ink slips in open pitch-black estuary channels
    # Curated open-water channel paths (guaranteed inside water, never overlapping sandbars)
    channel_tracks = [
        (0.2, 6.4, 0.38, 0.22),
        (1.6, 8.8, 0.30, 0.18),
        (-1.2, 7.6, 0.26, 0.25),
        (1.8, 5.2, 0.35, 0.15),
        (-2.2, 16.0, 0.28, 0.12),
        (2.5, 15.2, 0.24, 0.14),
        (0.6, 10.6, 0.32, 0.20),
        (3.8, 5.6, 0.36, 0.16),
        (-0.3, 13.4, 0.22, 0.16),
        (5.4, 4.4, 0.34, 0.12),
        (-4.8, 3.0, 0.25, 0.10),
        (2.8, 3.6, 0.32, 0.14),
    ]
    ghost_draws = []
    for k, (gx0, gz0, vx, vz) in enumerate(channel_tracks):
        gx = gx0 + vx * (t_norm * 3.8 - 1.5) + 0.18 * math.sin(2.0 * math.pi * t_norm + k)
        gz = gz0 + vz * (t_norm * 2.5 - 1.0)
        u, v, z = proj_xz(np.array([[gx, gz]]), 0.03)
        if 1.2 < z[0] < 21.0 and -60 < u[0] < W + 60 and horizon_y < v[0] < H + 40:
            rec = ghosts[(k * 3) % len(ghosts)]
            ghost_draws.append((float(z[0]), float(u[0]), float(v[0]), k, rec))

    ghost_draws.sort(key=lambda x: x[0], reverse=True)
    for zc, uc, vc, k, rec in ghost_draws:
        atten = max(0.38, min(1.0, 1.10 - zc / 21.0))
        sz = max(18.0 * sc, min(62.0 * sc, (300.0 * sc) / max(2.2, zc)))
        # Subtle expanding dark-water drift ripple under the ink slip
        rip_r = int(sz * (0.72 + 0.18 * math.sin(2.0 * math.pi * t_norm * 2.0 + k)))
        cv2.ellipse(frame, (int(uc), int(vc + sz * 0.35)), (rip_r, max(3, int(rip_r * 0.28))),
                    0, 0, 360, (int(68 * atten), int(72 * atten), int(122 * atten)), 1, cv2.LINE_AA)
        # Use rubbing if available on alternating slips for rich ink-slip contrast, else Ghost SignCard
        img_use = rec["rubbing"] if (k % 2 == 1 and rec["rubbing"] is not None) else rec["img"]
        blit_card_upright(
            frame, img_use, uc, vc,
            max_w=sz * 1.18, max_h=sz,
            tilt_deg=3.0 * math.sin(2.0 * math.pi * t_norm + k),
            border_bgr=(72, 82, 224),
            brightness=0.72 + 0.24 * atten,
            alpha=0.92,
            vermilion_seal=True,
            audit=audit,
        )

    # 3) Three solitary white-wireframe pole-skiffs gliding in open dark channels with radiating wakes
    skiffs = [
        (-1.5 + 1.6 * t_norm, 6.2 + 0.5 * math.sin(math.pi * t_norm), 1.0),
        (2.4 + 1.1 * t_norm, 9.8 - 0.6 * t_norm, 0.85),
        (4.6 - 0.9 * t_norm, 4.0 + 0.4 * t_norm, 1.1),
    ]
    for s_i, (sx, sz_w, sk_sc) in enumerate(skiffs):
        us, vs, zs = proj_xz(np.array([[sx, sz_w]]), 0.05)
        if 1.4 < zs[0] < 19.0:
            x, y = int(us[0]), int(vs[0])
            L = max(14, int((78.0 * sc * sk_sc) / max(2.2, zs[0])))
            h_b = max(4, int(L * 0.24))
            # Radiating elliptical water ripple from skiff pole
            for r_i in range(3):
                ph = (t_norm * 2.2 + s_i * 0.33 + r_i * 0.33) % 1.0
                rx = int(L * (0.45 + 1.45 * ph))
                ry = max(3, int(rx * 0.26))
                alpha_r = max(0.0, 1.0 - ph)
                c_r = int(135 * alpha_r)
                cv2.ellipse(frame, (x - int(L * 0.15), y + h_b), (rx, ry), 0, 0, 360, (c_r, c_r, int(c_r * 1.05)), 1, cv2.LINE_AA)
            # Wireframe sampan hull
            hull = np.array([
                [x - L // 2, y], [x - L // 4, y + h_b], [x + L // 4, y + h_b], [x + L // 2, y - h_b // 2],
                [x + L // 5, y], [x - L // 4, y]
            ], dtype=np.int32)
            cv2.polylines(frame, [hull], True, (226, 224, 218), 1, cv2.LINE_AA)
            # Poleman & diagonal bamboo punting pole
            cv2.line(frame, (x + L // 5, y), (x + L // 5, y - int(h_b * 2.2)), (230, 228, 220), 1, cv2.LINE_AA)
            cv2.line(frame, (x + L // 5, y - int(h_b * 1.6)), (x + int(L * 0.62), y + int(h_b * 1.4)), (205, 202, 195), 1, cv2.LINE_AA)

    # 4) Gossamer horizontal mist particles drifting softly across open water
    rng_m = np.random.default_rng(888)
    px_m = (rng_m.uniform(0, W, 160) + t_norm * 95.0 * sc) % W
    py_m = rng_m.uniform(horizon_y - 10 * sc, H - 40 * sc, 160)
    for xm, ym in zip(px_m, py_m):
        cv2.circle(frame, (int(xm), int(ym)), 1, (105, 112, 118), -1, cv2.LINE_AA)

    # Measure empirical dark-water liubai ratio for live telemetry
    gray = cv2.cvtColor(frame[horizon_y:, :], cv2.COLOR_BGR2GRAY)
    void_ratio = float(np.mean(gray < 18))

    frame = np.clip(frame.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    # Left vertical elevation ticks & bottom horizon timeline (matching PINGYUAN_ESTUARY_DISPERSAL.jpeg)
    for k in range(28):
        ty = int(88 * sc + k * (H - 145 * sc) / 27.0)
        tl = int(12 * sc) if k % 5 == 0 else int(6 * sc)
        cv2.line(frame, (int(28 * sc), ty), (int(28 * sc) + tl, ty), (135, 132, 125), 1)

    timeline_y = int(H - 36 * sc)
    cv2.line(frame, (int(48 * sc), timeline_y), (int(W - 48 * sc), timeline_y), (110, 108, 102), 1)
    texts = [
        {"text": "SCION-OP-08 // PINGYUAN ESTUARY DISPERSAL · 平遠河口沖積", "pos": (int(28 * sc), int(22 * sc)),
         "size": int(20 * sc), "color": (238, 234, 224, 250), "bold": True},
        {"text": f"LIUBAI VOID RATIO: {void_ratio:.2f} (TARGET 0.54)  //  WITNESSED ON SANDBARS · GHOST SLIPS IN ESTUARY",
         "pos": (int(28 * sc), int(50 * sc)), "size": int(13 * sc), "color": (190, 184, 172, 228), "mono": True},
        {"text": "X: +3,142,000  //  906 ARCHIVAL SLOTS", "pos": (int(48 * sc), int(horizon_y - 14 * sc)),
         "size": int(11 * sc), "color": (175, 172, 165, 210), "mono": True},
    ]
    for i, meta in enumerate(corpus["run_meta"]):
        tx = int(68 * sc + i * (W - 136 * sc) / 5.0)
        cv2.line(frame, (tx, timeline_y - int(8 * sc)), (tx, timeline_y + int(4 * sc)), (200, 196, 188), 1)
        texts.append({
            "text": meta["short_yr"],
            "pos": (tx, timeline_y + int(8 * sc)),
            "size": int(12 * sc),
            "color": (212, 208, 198, 230),
            "mono": True,
            "anchor": "mt",
        })

    frame = draw_pil_texts(frame, texts)
    return frame


# ===========================================================================
# FILM 3: OP-09 MORTON OCTREE EXCAVATION
# ===========================================================================

def _draw_wire_cube(frame, center, half_ext, cam_pos, pitch, yaw, W, H, fov, color_bgr, thickness=1, dashed=False):
    cx, cy, cz = center
    hx, hy, hz = half_ext
    corners = np.array([
        [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz],
        [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
        [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz],
        [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
    ], dtype=np.float64)
    u, v, z = project_3d(corners, cam_pos, pitch, yaw, 0.0, W, H, fov)
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for a, b in edges:
        if z[a] > 0.5 and z[b] > 0.5:
            p0 = (int(u[a]), int(v[a]))
            p1 = (int(u[b]), int(v[b]))
            if not dashed:
                cv2.line(frame, p0, p1, color_bgr, thickness, cv2.LINE_AA)
            else:
                for k in range(0, 8, 2):
                    f0, f1 = k / 8.0, (k + 1) / 8.0
                    qa = (int(p0[0] + (p1[0] - p0[0]) * f0), int(p0[1] + (p1[1] - p0[1]) * f0))
                    qb = (int(p0[0] + (p1[0] - p0[0]) * f1), int(p0[1] + (p1[1] - p0[1]) * f1))
                    cv2.line(frame, qa, qb, color_bgr, thickness, cv2.LINE_AA)
    return u, v, z


def render_op09_frame(
    W: int, H: int, t_norm: float, corpus: dict,
    vignette: np.ndarray, audit: Dict[str, int]
) -> np.ndarray:
    frame = np.full((H, W, 3), (5, 6, 8), dtype=np.uint8)
    sc = W / 1280.0
    fov = W * 0.92

    # Smooth isometric orbit + semantic zoom dive toward the excavated voxel cube
    # Note: project_3d rotates by +yaw around Y, so cam_pos at (-dist*sin(yaw), y, -dist*cos(yaw)) keeps origin DEAD CENTER!
    yaw = -0.58 + 0.34 * math.sin(math.pi * t_norm) + 0.12 * t_norm
    pitch = -0.32 + 0.04 * math.sin(2.0 * math.pi * t_norm)
    dist = 9.2 - 1.9 * (0.5 - 0.5 * math.cos(math.pi * min(1.0, t_norm * 1.15)))
    cam_pos = np.array([-dist * math.sin(yaw), dist * 0.42, -dist * math.cos(yaw)], dtype=np.float64)

    # Excavation progress:
    # 0.00..0.25: LOD 0 macro ink-wash mountain slab + outer Morton cube
    # 0.25..0.68: LOD 4 recursive subdivision; 448 tombstone octants peel outward & dissolve
    # 0.68..1.00: LOD 8 nested 458 surviving SignCards shine inside excavated amber/white cubes
    subdiv_p = float(np.clip((t_norm - 0.18) / 0.35, 0.0, 1.0))
    peel_p = float(np.clip((t_norm - 0.28) / 0.45, 0.0, 1.0))
    peel_ease = peel_p * peel_p * (3.0 - 2.0 * peel_p)
    reveal_p = float(np.clip((t_norm - 0.40) / 0.38, 0.0, 1.0))

    # 1) Render suspended Song/Ming ink-wash mountain terrain slab inside the LOD 0 cube
    # Grid of 28x28 mountain heightfield quads (sorted back-to-front)
    G = 26
    xs = np.linspace(-2.8, 2.8, G)
    zs = np.linspace(-2.2, 2.2, G)
    XX, ZZ = np.meshgrid(xs, zs)
    # Two dramatic Song/Ming peaks + valley
    YY = (
        1.15 * np.exp(-((XX + 1.05) ** 2 + (ZZ - 0.35) ** 2) / 1.45)
        + 1.35 * np.exp(-((XX - 1.15) ** 2 + (ZZ + 0.25) ** 2) / 1.30)
        + 0.45 * np.exp(-((XX + 0.1) ** 2 + (ZZ + 1.1) ** 2) / 0.90)
        + 0.16 * np.sin(XX * 2.8) * np.cos(ZZ * 2.4)
        - 0.48
    )
    pts_grid = np.stack([XX.ravel(), YY.ravel(), ZZ.ravel()], axis=-1)
    ug, vg, zg = project_3d(pts_grid, cam_pos, pitch, yaw, 0.0, W, H, fov)
    ug = ug.reshape(G, G)
    vg = vg.reshape(G, G)
    zg = zg.reshape(G, G)

    # Fade mountain slab selectively in the excavated amber/crimson right-front octants so cards emerge geometrically
    quads = []
    for r in range(G - 1):
        for c in range(G - 1):
            zm = 0.25 * (zg[r, c] + zg[r, c + 1] + zg[r + 1, c + 1] + zg[r + 1, c])
            xm = 0.25 * (XX[r, c] + XX[r, c + 1] + XX[r + 1, c + 1] + XX[r + 1, c])
            ym = 0.25 * (YY[r, c] + YY[r, c + 1] + YY[r + 1, c + 1] + YY[r + 1, c])
            z_world = 0.25 * (ZZ[r, c] + ZZ[r, c + 1] + ZZ[r + 1, c + 1] + ZZ[r + 1, c])
            # Clean rectangular cutaway window (no checkerboard artifacts): peel away terrain inside excavated front-right octant as reveal_p rises
            in_excavation = (xm > 0.25 and z_world < 0.45)
            if in_excavation and reveal_p > 0.52:
                continue
            quads.append((zm, r, c, ym, in_excavation))

    quads.sort(key=lambda x: x[0], reverse=True)
    for zm, r, c, ym, in_exc in quads:
        if zm < 1.0:
            continue
        q = np.array([
            [ug[r, c], vg[r, c]], [ug[r, c + 1], vg[r, c + 1]],
            [ug[r + 1, c + 1], vg[r + 1, c + 1]], [ug[r + 1, c], vg[r + 1, c]],
        ], dtype=np.int32)
        h_norm = np.clip((ym + 0.55) / 1.75, 0.0, 1.0)
        # Warm Xuan ochre ridges + ink-wash valleys
        dim = 0.55 if (in_exc and reveal_p > 0.35) else 1.0
        b = int((46 + 102 * h_norm) * dim)
        g = int((52 + 114 * h_norm) * dim)
        rr = int((56 + 124 * h_norm) * dim)
        cv2.fillConvexPoly(frame, q, (b, g, rr))
        if (r + c) % 3 == 0:
            cv2.polylines(frame, [q], True, (int(b * 0.68), int(g * 0.68), int(rr * 0.68)), 1, cv2.LINE_AA)

    # 2) Outer LOD 0 Morton Octree Bounding Cube (bone-white + crimson + amber octant highlights)
    _draw_wire_cube(frame, (0.0, 0.15, 0.0), (2.95, 1.55, 2.35), cam_pos, pitch, yaw, W, H, fov, (135, 134, 128), 1)
    # Left crimson macro-octant (matching MORTON_OCTREE_EXCAVATION.jpeg)
    _draw_wire_cube(frame, (-1.47, 0.15, 0.0), (1.47, 1.55, 2.35), cam_pos, pitch, yaw, W, H, fov, (82, 92, 232), max(1, int(round(1.6 * sc))))
    # Right amber macro-octant
    _draw_wire_cube(frame, (1.47, 0.15, 0.0), (1.47, 1.55, 2.35), cam_pos, pitch, yaw, W, H, fov, (96, 174, 234), max(1, int(round(1.6 * sc))))

    # 3) Recursive LOD 4 subdivision + Peeling away 448 wireframe tombstone octants
    oct_defs = [
        # (center, is_tombstone, color_bgr)
        ((-0.74, 0.92, -1.17), True, (80, 88, 224)),
        ((0.74, 0.92, -1.17), False, (102, 182, 238)),
        ((-2.20, 0.92, -1.17), True, (80, 88, 224)),
        ((2.20, 0.92, -1.17), False, (102, 182, 238)),
        ((-0.74, -0.62, -1.17), False, (220, 218, 212)),
        ((0.74, -0.62, -1.17), False, (108, 188, 240)),
        ((-2.20, -0.62, -1.17), True, (80, 88, 224)),
        ((2.20, -0.62, -1.17), True, (80, 88, 224)),
        ((-0.74, 0.92, 1.17), True, (75, 82, 210)),
        ((0.74, 0.92, 1.17), True, (75, 82, 210)),
        ((-0.74, -0.62, 1.17), False, (210, 208, 202)),
        ((0.74, -0.62, 1.17), False, (108, 188, 240)),
    ]

    if subdiv_p > 0.02:
        for idx_o, (ctr, is_tomb, col) in enumerate(oct_defs):
            cx, cy, cz = ctr
            if is_tomb:
                # Tombstone octants peel outward radially and dissolve as peel_ease rises
                drift = peel_ease * (1.85 + 0.35 * (idx_o % 3))
                dir_v = np.array([cx, cy + 0.35, cz], dtype=np.float64)
                dir_v /= max(0.2, float(np.linalg.norm(dir_v)))
                nc = (cx + dir_v[0] * drift, cy + dir_v[1] * drift, cz + dir_v[2] * drift)
                fade = max(0.10, 1.0 - 0.82 * peel_ease) * subdiv_p
                c_fade = tuple(int(c * fade) for c in col)
                _draw_wire_cube(frame, nc, (0.70, 0.72, 1.12), cam_pos, pitch, yaw, W, H, fov, c_fade, 1, dashed=True)
            else:
                # Surviving archival octants subdivide into nested LOD 8 amber/white cells
                c_vis = tuple(int(c * subdiv_p) for c in col)
                _draw_wire_cube(frame, ctr, (0.72, 0.75, 1.14), cam_pos, pitch, yaw, W, H, fov, c_vis, 1)
                if reveal_p > 0.15:
                    # Inner LOD 8 subdivision wireframe
                    _draw_wire_cube(frame, ctr, (0.38, 0.40, 0.58), cam_pos, pitch, yaw, W, H, fov,
                                    tuple(int(c * reveal_p * 0.85) for c in (128, 198, 244)), 1)

    # 4) Morton Z-order space-filling curve pulsing through the excavated surviving cells
    z_order_pts = np.array([
        [-1.1, -0.5, -0.9], [-0.4, -0.5, -0.9], [-1.1, 0.3, -0.9], [-0.4, 0.3, -0.9],
        [0.4, -0.5, -0.9], [1.4, -0.5, -0.9], [0.4, 0.4, -0.9], [1.4, 0.4, -0.9],
        [1.4, 0.4, 0.5], [0.4, 0.4, 0.5], [1.4, -0.5, 0.5], [0.4, -0.5, 0.5],
    ], dtype=np.float64)
    uz, vz, zz = project_3d(z_order_pts, cam_pos, pitch, yaw, 0.0, W, H, fov)
    n_seg_z = int(len(z_order_pts) * min(1.0, t_norm * 1.45))
    for k in range(max(0, n_seg_z - 1)):
        if zz[k] > 0.8 and zz[k + 1] > 0.8:
            cv2.line(frame, (int(uz[k]), int(vz[k])), (int(uz[k + 1]), int(vz[k + 1])), (86, 178, 245), 1, cv2.LINE_AA)

    # 5) Nested 3D matrices of real upright surviving SignCards emerging inside the excavated octants
    if reveal_p > 0.05:
        all_c = corpus["all_cards"]
        card_entries = []
        # Populate 3 rich excavated clusters (front-left white/crimson, front-right amber, mid-right amber)
        clusters = [
            ((-0.75, -0.45, -0.95), (3, 3, 2), (0.42, 0.38, 0.48), 0),
            ((0.95, 0.38, -0.95), (4, 3, 2), (0.46, 0.40, 0.48), 24),
            ((1.35, -0.52, -0.35), (3, 3, 2), (0.44, 0.38, 0.46), 54),
        ]
        for (ccx, ccy, ccz), (nx, ny, nz), (dx, dy, dz), offset in clusters:
            idx_local = 0
            for ix in range(nx):
                for iy in range(ny):
                    for iz in range(nz):
                        px = ccx + (ix - (nx - 1) * 0.5) * dx
                        py = ccy + (iy - (ny - 1) * 0.5) * dy
                        pz = ccz + (iz - (nz - 1) * 0.5) * dz
                        uc, vc, zc = project_3d(np.array([[px, py, pz]]), cam_pos, pitch, yaw, 0.0, W, H, fov)
                        if 1.0 < zc[0] < 18.0:
                            rec = all_c[(offset + idx_local * 5) % len(all_c)]
                            card_entries.append((float(zc[0]), float(uc[0]), float(vc[0]), rec))
                        idx_local += 1

        card_entries.sort(key=lambda x: x[0], reverse=True)
        for zc, uc, vc, rec in card_entries:
            sz = max(18.0 * sc, min(64.0 * sc, (380.0 * sc) / max(2.2, zc))) * (0.45 + 0.55 * reveal_p)
            border = (96, 178, 240) if not rec["is_ghost"] else (84, 92, 232)
            blit_card_upright(
                frame, rec["img"], uc, vc,
                max_w=sz * 1.18, max_h=sz,
                tilt_deg=0.0, border_bgr=border,
                brightness=0.82 + 0.18 * reveal_p,
                alpha=min(1.0, reveal_p * 1.25),
                vermilion_seal=rec["is_ghost"] and sz > 28 * sc,
                audit=audit,
            )

    frame = np.clip(frame.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    # Architectural callout leader lines (LOD 0, LOD 4, LOD 8, CELL[seed, z_key, lod])
    lod_stage = "LOD 0: MACRO_LONGMAI" if t_norm < 0.25 else ("LOD 4: CUNFA_STRATA // PEELING 448 TOMBSTONES" if t_norm < 0.62 else "LOD 8: 458 ARCHIVE PLATES EXCAVATED")
    morton_hex = f"0x{int(t_norm * 0xFFFF):04X}"
    tomb_rem = int(round(448 * (1.0 - peel_ease)))

    anchors_3d = [
        ((2.95, 1.70, 2.35), (int(W * 0.78), int(H * 0.17)), "LOD 0: MACRO_LONGMAI", "lb"),
        ((2.20, 1.25, -1.15), (int(W * 0.78), int(H * 0.34)), "LOD 4: CUNFA_STRATA", "lb"),
        ((1.75, -0.85, -0.95), (int(W * 0.74), int(H * 0.85)), "LOD 8: 458 ARCHIVE PLATES", "lb"),
        ((-2.20, 1.35, -1.15), (int(W * 0.04), int(H * 0.25)), f"448 TOMBSTONE OCTANTS (-{448 - tomb_rem})", "lb"),
    ]
    texts = [
        {"text": "SCION-OP-09 // MORTON OCTREE EXCAVATION · 莫頓八叉樹剖解", "pos": (int(28 * sc), int(22 * sc)),
         "size": int(20 * sc), "color": (240, 236, 226, 250), "bold": True},
        {"text": f"CELL[z_key={morton_hex}]  //  {lod_stage}  //  Σ CHILD == 906 CONSERVED",
         "pos": (int(28 * sc), int(50 * sc)), "size": int(13 * sc), "color": (228, 186, 114, 235), "mono": True},
        {"text": "MORTON_GRID: L0..L16  ·  458 SURVIVING + 448 TOMBSTONES = 906 SLOTS",
         "pos": (int(W - 28 * sc), int(H - 26 * sc)), "size": int(12 * sc), "color": (196, 192, 182, 225),
         "mono": True, "anchor": "rt"},
    ]
    for p3, (lx, ly), lbl, anc in anchors_3d:
        ua, va, za = project_3d(np.array([p3], dtype=np.float64), cam_pos, pitch, yaw, 0.0, W, H, fov)
        x0, y0 = int(ua[0]), int(va[0])
        if 30 < x0 < W - 30 and 60 < y0 < H - 30:
            cv2.circle(frame, (x0, y0), max(2, int(3 * sc)), (110, 186, 242), -1, cv2.LINE_AA)
            cv2.line(frame, (x0, y0), (lx, ly), (186, 182, 174), 1, cv2.LINE_AA)
            texts.append({
                "text": lbl, "pos": (lx, ly - int(4 * sc)), "size": int(12 * sc),
                "color": (236, 232, 220, 240), "mono": True,
                "anchor": anc,
                "bg": (10, 12, 16, 185), "pad": 3,
            })

    frame = draw_pil_texts(frame, texts)
    return frame


# ===========================================================================
# FILM 4: ASIAN HATE REVERSE-TWIN (2021 <-> 2026 BROOKLYN BRIDGE)
# ===========================================================================

def _select_twin_pairs(corpus: dict) -> List[Tuple[dict, dict, str, str]]:
    """Curates 4 authentic forensic pairings contrasting 2021 pandemic defense vs 2026 legal accountability."""
    c21 = {c["card_id"]: c for c in corpus["by_run"]["2021_04"]}
    c26 = {c["card_id"]: c for c in corpus["by_run"]["2026_12"]}
    fallback21 = corpus["by_run"]["2021_04"]
    fallback26 = corpus["by_run"]["2026_12"]

    desired = [
        ("SC21_0003", "SC_0018",
         "2021: 停止歧視仇恨暴力 · 我們不是病毒",
         "2026: ASIAN LIVES MATTER — JUSTICE NOW · AGE IS NO EXCUSE"),
        ("SC21_0006", "SC_0010",
         "2021: WE ARE NOT A VIRUS! WE ARE HUMAN!",
         "2026: SAFE SUBWAYS · SAFE STREETS"),
        ("SC21_0015", "SC_0011",
         "2021: NEW YORK DEFENSE LEAGUE · 紐約守護聯盟",
         "2026: JUSTICE FOR LIANG · LEGAL ACCOUNTABILITY"),
        ("SC21_0103", "SC_0163",
         "2021: 亚裔团结反种族歧视 · ASIANS UNITE",
         "2026: JUSTICE NEEDS TO BE SERVED · NO MORE SILENCE"),
    ]
    pairs = []
    for i, (id21, id26, cap21, cap26) in enumerate(desired):
        a = c21.get(id21, fallback21[i % len(fallback21)])
        b = c26.get(id26, fallback26[i % len(fallback26)])
        pairs.append((a, b, cap21, cap26))
    return pairs


def render_twin_frame(
    W: int, H: int, t_norm: float, corpus: dict,
    pairs: List[Tuple[dict, dict, str, str]],
    vignette: np.ndarray, audit: Dict[str, int]
) -> np.ndarray:
    frame = np.full((H, W, 3), (6, 7, 9), dtype=np.uint8)
    sc = W / 1280.0
    mid_x = W // 2

    # Split atmospheric background wash: Left = 2021 cool celadon-slate; Right = 2026 warm ochre-amber
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    left_mask = np.clip((mid_x - xx) / (W * 0.45), 0.0, 1.0)
    right_mask = np.clip((xx - mid_x) / (W * 0.45), 0.0, 1.0)
    vert_glow = np.exp(-0.5 * ((yy - H * 0.52) / (H * 0.36)) ** 2)
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :, 0] = 6.0 + 20.0 * left_mask * vert_glow + 8.0 * right_mask * vert_glow
    bg[:, :, 1] = 7.0 + 18.0 * left_mask * vert_glow + 15.0 * right_mask * vert_glow
    bg[:, :, 2] = 9.0 + 13.0 * left_mask * vert_glow + 24.0 * right_mask * vert_glow
    frame = np.clip(bg, 0, 255).astype(np.uint8)

    # Central Brooklyn Bridge Promenade Wireframe Spine (Gothic tower + diagonal stay cables + wooden planks)
    vp_x, vp_y = mid_x, int(H * 0.25)
    deck_y0, deck_y1 = int(H * 0.30), int(H * 0.90)
    deck_hw0, deck_hw1 = int(22 * sc), int(128 * sc)

    # Wooden promenade planks scrolling smoothly
    for k in range(18):
        f = ((k / 18.0) + t_norm * 0.9) % 1.0
        f_persp = f * f
        py = int(deck_y0 + (deck_y1 - deck_y0) * f_persp)
        hw = int(deck_hw0 + (deck_hw1 - deck_hw0) * f_persp)
        c_pl = int(38 + 52 * f_persp)
        cv2.line(frame, (mid_x - hw, py), (mid_x + hw, py), (c_pl, int(c_pl * 0.96), int(c_pl * 0.88)), 1, cv2.LINE_AA)

    # Bridge promenade side rails
    cv2.line(frame, (mid_x - deck_hw0, deck_y0), (mid_x - deck_hw1, deck_y1), (138, 152, 166), 1, cv2.LINE_AA)
    cv2.line(frame, (mid_x + deck_hw0, deck_y0), (mid_x + deck_hw1, deck_y1), (112, 146, 206), 1, cv2.LINE_AA)

    # Gothic Stone Bridge Tower silhouette at center horizon
    tw_w, tw_h = int(42 * sc), int(102 * sc)
    tw_top = int(H * 0.14)
    cv2.rectangle(frame, (mid_x - tw_w, tw_top), (mid_x + tw_w, tw_top + tw_h), (145, 142, 134), 1, cv2.LINE_AA)
    # Twin pointed Gothic arches
    for side in (-1, 1):
        ax = mid_x + side * int(18 * sc)
        cv2.ellipse(frame, (ax, tw_top + int(48 * sc)), (int(11 * sc), int(26 * sc)), 0, 180, 360, (175, 170, 160), 1, cv2.LINE_AA)
        cv2.line(frame, (ax - int(11 * sc), tw_top + int(48 * sc)), (ax - int(11 * sc), tw_top + tw_h), (130, 126, 118), 1)
        cv2.line(frame, (ax + int(11 * sc), tw_top + int(48 * sc)), (ax + int(11 * sc), tw_top + tw_h), (130, 126, 118), 1)

    # Diagonal suspension stay cables fanning out from Gothic tower
    for k in range(1, 9):
        f = k / 8.0
        cy_end = int(deck_y0 + (deck_y1 - deck_y0) * (f ** 1.15))
        hw = int(deck_hw0 + (deck_hw1 - deck_hw0) * (f ** 1.15))
        cv2.line(frame, (mid_x - int(22 * sc), tw_top + int(12 * sc)), (mid_x - hw, cy_end), (92, 108, 124), 1, cv2.LINE_AA)
        cv2.line(frame, (mid_x + int(22 * sc), tw_top + int(12 * sc)), (mid_x + hw, cy_end), (92, 112, 152), 1, cv2.LINE_AA)

    # Animated Reverse-Twin directional flow chevrons on bridge promenade
    # Left lane (2021): Foley Sq -> Cadman Plaza (moving UP into horizon)
    # Right lane (2026): Cadman Plaza -> Foley Sq (moving DOWN toward foreground)
    for k in range(5):
        f21 = (1.0 - ((k / 5.0 + t_norm * 1.4) % 1.0))
        y21 = int(deck_y0 + (deck_y1 - deck_y0) * (f21 ** 1.3))
        x21 = mid_x - int((10 + 38 * (f21 ** 1.3)) * sc)
        s21 = max(4, int((4 + 9 * f21) * sc))
        cv2.polylines(frame, [np.array([[x21 - s21, y21 + s21], [x21, y21], [x21 + s21, y21 + s21]], np.int32)],
                      False, (195, 185, 130), max(1, int(round(1.5 * sc))), cv2.LINE_AA)

        f26 = (k / 5.0 + t_norm * 1.4) % 1.0
        y26 = int(deck_y0 + (deck_y1 - deck_y0) * (f26 ** 1.3))
        x26 = mid_x + int((10 + 38 * (f26 ** 1.3)) * sc)
        s26 = max(4, int((4 + 9 * f26) * sc))
        cv2.polylines(frame, [np.array([[x26 - s26, y26 - s26], [x26, y26], [x26 + s26, y26 - s26]], np.int32)],
                      False, (96, 128, 236), max(1, int(round(1.5 * sc))), cv2.LINE_AA)

    # Scrolling archival SignCard wall columns on Left (2021) and Right (2026)
    cards21 = corpus["by_run"]["2021_04"]
    cards26 = corpus["by_run"]["2026_12"]
    erasure_wave = float(np.clip((t_norm - 0.68) / 0.24, 0.0, 1.0))

    # 2 columns on left (2021) and 2 columns on right (2026)
    col_xs_21 = [int(W * 0.085), int(W * 0.215)]
    col_xs_26 = [int(W * 0.785), int(W * 0.915)]
    row_h = int(102 * sc)
    top_y = int(156 * sc)
    bot_y = int(H - 102 * sc)

    for col_i, cx in enumerate(col_xs_21):
        for r_i in range(6):
            # 2021 scrolls upward (Foley Sq -> Cadman Plaza)
            y_pos = top_y + ((r_i * row_h - int(t_norm * 260 * sc) + col_i * 44 * sc) % (6 * row_h))
            if top_y + 10 * sc <= y_pos <= bot_y:
                rec = cards21[(col_i * 11 + r_i * 3) % len(cards21)]
                # In Act III erasure wave, ghost signs shift to vermilion-stamped rubbings/dimmed ink slips
                is_erased = rec["is_ghost"] and erasure_wave > 0.25
                img_u = rec["rubbing"] if (is_erased and rec["rubbing"] is not None) else rec["img"]
                alpha_c = 0.78 if not is_erased else (0.78 - 0.25 * erasure_wave)
                border = (78, 86, 224) if rec["is_ghost"] else (196, 212, 220)
                blit_card_upright(
                    frame, img_u, cx, y_pos,
                    max_w=118 * sc, max_h=86 * sc,
                    tilt_deg=0.0, border_bgr=border,
                    brightness=0.88 if not is_erased else 0.72,
                    alpha=alpha_c, vermilion_seal=rec["is_ghost"], audit=audit,
                )

    for col_i, cx in enumerate(col_xs_26):
        for r_i in range(6):
            # 2026 scrolls downward (Cadman Plaza -> Foley Sq)
            y_pos = top_y + ((r_i * row_h + int(t_norm * 260 * sc) + col_i * 44 * sc) % (6 * row_h))
            if top_y + 10 * sc <= y_pos <= bot_y:
                rec = cards26[(col_i * 11 + r_i * 3) % len(cards26)]
                is_erased = rec["is_ghost"] and erasure_wave > 0.25
                img_u = rec["rubbing"] if (is_erased and rec["rubbing"] is not None) else rec["img"]
                alpha_c = 0.78 if not is_erased else (0.78 - 0.20 * erasure_wave)
                border = (78, 86, 224) if rec["is_ghost"] else (128, 178, 232)
                blit_card_upright(
                    frame, img_u, cx, y_pos,
                    max_w=118 * sc, max_h=86 * sc,
                    tilt_deg=0.0, border_bgr=border,
                    brightness=0.88 if not is_erased else 0.74,
                    alpha=alpha_c, vermilion_seal=rec["is_ghost"], audit=audit,
                )

    # Act II & Hero Spotlight: Forensic Pairing Cards hovering crisply on either side of the bridge spine
    pair_phase = t_norm * len(pairs)
    pair_idx = min(len(pairs) - 1, int(pair_phase))
    local_p = pair_phase - pair_idx
    spot_alpha = float(np.clip(min(local_p * 5.0, (1.0 - local_p) * 5.0, 1.0), 0.35, 1.0))
    # Keep spotlight fully crisp near t_norm = 0.52 (hero frame) and during Act III finale
    if t_norm > 0.72:
        pair_idx = 0
        spot_alpha = 1.0

    rec21, rec26, cap21, cap26 = pairs[pair_idx]
    sp_y = int(H * 0.54)
    sp_x21 = int(W * 0.355)
    sp_x26 = int(W * 0.645)

    # Luminous crimson comparative arc bridging the 2021 and 2026 spotlight placards
    arc_pts = []
    for k in range(25):
        u = k / 24.0
        ax = int(sp_x21 + (sp_x26 - sp_x21) * u)
        ay = int(sp_y - math.sin(math.pi * u) * 54 * sc)
        arc_pts.append([ax, ay])
    cv2.polylines(frame, [np.array(arc_pts, np.int32)], False, (76, 86, 232), max(1, int(round(1.6 * sc))), cv2.LINE_AA)

    # Spotlight backing matte plates
    for sx, bcol in [(sp_x21, (165, 178, 152)), (sp_x26, (98, 146, 230))]:
        rw, rh = int(112 * sc), int(92 * sc)
        cv2.rectangle(frame, (sx - rw, sp_y - rh), (sx + rw, sp_y + rh), (12, 14, 18), -1)
        cv2.rectangle(frame, (sx - rw, sp_y - rh), (sx + rw, sp_y + rh), bcol, max(1, int(round(1.5 * sc))), cv2.LINE_AA)

    blit_card_upright(
        frame, rec21["img"], sp_x21, sp_y,
        max_w=206 * sc, max_h=168 * sc,
        tilt_deg=0.0, border_bgr=(212, 220, 224),
        brightness=1.0, alpha=spot_alpha,
        vermilion_seal=rec21["is_ghost"], audit=audit,
    )
    blit_card_upright(
        frame, rec26["img"], sp_x26, sp_y,
        max_w=206 * sc, max_h=168 * sc,
        tilt_deg=0.0, border_bgr=(136, 184, 238),
        brightness=1.0, alpha=spot_alpha,
        vermilion_seal=rec26["is_ghost"], audit=audit,
    )

    frame = np.clip(frame.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    # Bottom Conservation & Ghost-Erasure Bar
    bar_y = int(H - 64 * sc)
    bar_h = int(10 * sc)
    # Left bar: 2021 (101 surviving + 45 tombstones = 146; 98.1% ghost erasure)
    bx1, bx2 = int(32 * sc), int(W * 0.44)
    bw = bx2 - bx1
    cv2.rectangle(frame, (bx1, bar_y), (bx2, bar_y + bar_h), (28, 30, 36), -1)
    cv2.rectangle(frame, (bx1, bar_y), (bx1 + int(bw * (101 / 146.0)), bar_y + bar_h), (168, 178, 138), -1)
    cv2.rectangle(frame, (bx1 + int(bw * (101 / 146.0)), bar_y), (bx2, bar_y + bar_h), (66, 72, 210), -1)

    # Right bar: 2026 (100 surviving + 74 tombstones = 174; 89.4% ghost erasure)
    rx1, rx2 = int(W * 0.56), int(W - 32 * sc)
    rw_b = rx2 - rx1
    cv2.rectangle(frame, (rx1, bar_y), (rx2, bar_y + bar_h), (28, 30, 36), -1)
    cv2.rectangle(frame, (rx1, bar_y), (rx1 + int(rw_b * (100 / 174.0)), bar_y + bar_h), (104, 152, 232), -1)
    cv2.rectangle(frame, (rx1 + int(rw_b * (100 / 174.0)), bar_y), (rx2, bar_y + bar_h), (66, 72, 210), -1)

    texts = [
        {"text": "ASIAN HATE REVERSE-TWIN // 2021 vs. 2026 BROOKLYN BRIDGE PROMENADE · 布魯克林橋雙生遊行",
         "pos": (mid_x, int(20 * sc)), "size": int(19 * sc), "color": (242, 238, 228, 252), "bold": True, "anchor": "mt"},
        {"text": "201 SURVIVING + 119 TOMBSTONES = 320 CONSERVED SLOTS ON THE EXACT SAME WOODEN PROMENADE",
         "pos": (mid_x, int(48 * sc)), "size": int(12 * sc), "color": (212, 198, 174, 232), "mono": True, "anchor": "mt"},

        # Left 2021 Header
        {"text": "APRIL 4, 2021  ·  FOLEY SQ → CADMAN PLAZA", "pos": (int(32 * sc), int(76 * sc)),
         "size": int(14 * sc), "color": (190, 212, 224, 248), "bold": True},
        {"text": "101 SURVIVING + 45 TOMBSTONES = 146  |  98.1% GHOST ERASURE", "pos": (int(32 * sc), int(98 * sc)),
         "size": int(11 * sc), "color": (232, 118, 108, 235), "mono": True},

        # Right 2026 Header
        {"text": "DEC 5, 2026  ·  CADMAN PLAZA → FOLEY SQ", "pos": (int(W - 32 * sc), int(76 * sc)),
         "size": int(14 * sc), "color": (238, 192, 126, 248), "bold": True, "anchor": "rt"},
        {"text": "100 SURVIVING + 74 TOMBSTONES = 174  |  89.4% GHOST ERASURE", "pos": (int(W - 32 * sc), int(98 * sc)),
         "size": int(11 * sc), "color": (232, 118, 108, 235), "mono": True, "anchor": "rt"},

        # Spotlight captions
        {"text": cap21, "pos": (sp_x21, sp_y + int(106 * sc)), "size": int(12 * sc),
         "color": (222, 234, 240, 245), "anchor": "mt", "bg": (10, 12, 16, 200), "pad": 4},
        {"text": cap26, "pos": (sp_x26, sp_y + int(106 * sc)), "size": int(12 * sc),
         "color": (244, 218, 178, 245), "anchor": "mt", "bg": (10, 12, 16, 200), "pad": 4},

        # Bottom bar labels
        {"text": "2021 PANDEMIC DEFENSE PLACARDS  //  146 SLOTS (98.1% ERASED)",
         "pos": (bx1, bar_y + int(16 * sc)), "size": int(11 * sc), "color": (196, 206, 212, 230), "mono": True},
        {"text": "2026 WORKING-CLASS & LEGAL ACCOUNTABILITY  //  174 SLOTS (89.4% ERASED)",
         "pos": (rx2, bar_y + int(16 * sc)), "size": int(11 * sc), "color": (228, 206, 172, 230), "mono": True, "anchor": "rt"},
    ]

    frame = draw_pil_texts(frame, texts)
    return frame


# ---------------------------------------------------------------------------
# Film Runners
# ---------------------------------------------------------------------------

def _make_op04_bg(W: int, H: int) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.52) / (min(W, H) * 0.46)
    dy = (yy - H * 0.50) / (min(W, H) * 0.46)
    g = np.exp(-0.5 * (dx * dx + dy * dy))
    bg = np.empty((H, W, 3), dtype=np.uint8)
    bg[:, :, 0] = np.clip(6.0 + 18.0 * g, 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(7.0 + 22.0 * g, 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(9.0 + 26.0 * g, 0, 255).astype(np.uint8)
    return bg


def run_op04(corpus: dict):
    W, H, fps, dur = 1280, 720, 30, 16.0
    n_frames = int(dur * fps)
    mp4_path = OUT_DIR / "op04_helical_scroll_torsion.mp4"
    hero_path = OUT_DIR / "op04_hero.png"
    wav_path = OUT_DIR / "_tmp_op04.wav"

    l, r = synth_audio_op04(dur)
    write_stereo_wav(wav_path, l, r)
    silk = make_shan_shui_strip(1600, 220, seed=404)
    bg_base = _make_op04_bg(W, H)
    vig = make_vignette(W, H, 0.34)
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}

    writer = FFmpegPipeWriter(mp4_path, wav_path, W, H, fps, crf=23)
    for f in range(n_frames):
        frame = render_op04_frame(W, H, f / float(n_frames), corpus, silk, bg_base, vig, audit)
        writer.write(frame)
    writer.close()
    wav_path.unlink(missing_ok=True)

    # Native 1920x1080 hero plate
    bg_h = _make_op04_bg(1920, 1080)
    vig_h = make_vignette(1920, 1080, 0.34)
    hero = render_op04_frame(1920, 1080, 0.42, corpus, silk, bg_h, vig_h, audit)
    cv2.imwrite(str(hero_path), hero)
    assert audit["mirrored"] == 0 and audit["inverted"] == 0, f"OP-04 UV audit failed: {audit}"
    print(f"[OP-04] DONE: {mp4_path.name} ({mp4_path.stat().st_size / 1e6:.2f} MB) + {hero_path.name} | UV audit={audit}", flush=True)


def run_op08(corpus: dict):
    W, H, fps, dur = 1280, 720, 30, 16.0
    n_frames = int(dur * fps)
    mp4_path = OUT_DIR / "op08_pingyuan_estuary_dispersal.mp4"
    hero_path = OUT_DIR / "op08_hero.png"
    wav_path = OUT_DIR / "_tmp_op08.wav"

    l, r = synth_audio_op08(dur)
    write_stereo_wav(wav_path, l, r)
    vig = make_vignette(W, H, 0.32)
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}

    writer = FFmpegPipeWriter(mp4_path, wav_path, W, H, fps, crf=23)
    for f in range(n_frames):
        frame = render_op08_frame(W, H, f / float(n_frames), corpus, vig, audit)
        writer.write(frame)
    writer.close()
    wav_path.unlink(missing_ok=True)

    vig_h = make_vignette(1920, 1080, 0.32)
    hero = render_op08_frame(1920, 1080, 0.48, corpus, vig_h, audit)
    cv2.imwrite(str(hero_path), hero)
    assert audit["mirrored"] == 0 and audit["inverted"] == 0, f"OP-08 UV audit failed: {audit}"
    print(f"[OP-08] DONE: {mp4_path.name} ({mp4_path.stat().st_size / 1e6:.2f} MB) + {hero_path.name} | UV audit={audit}", flush=True)


def run_op09(corpus: dict):
    W, H, fps, dur = 1280, 720, 30, 16.0
    n_frames = int(dur * fps)
    mp4_path = OUT_DIR / "op09_morton_octree_excavation.mp4"
    hero_path = OUT_DIR / "op09_hero.png"
    wav_path = OUT_DIR / "_tmp_op09.wav"

    l, r = synth_audio_op09(dur)
    write_stereo_wav(wav_path, l, r)
    vig = make_vignette(W, H, 0.30)
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}

    writer = FFmpegPipeWriter(mp4_path, wav_path, W, H, fps, crf=23)
    for f in range(n_frames):
        frame = render_op09_frame(W, H, f / float(n_frames), corpus, vig, audit)
        writer.write(frame)
    writer.close()
    wav_path.unlink(missing_ok=True)

    vig_h = make_vignette(1920, 1080, 0.30)
    hero = render_op09_frame(1920, 1080, 0.78, corpus, vig_h, audit)
    cv2.imwrite(str(hero_path), hero)
    assert audit["mirrored"] == 0 and audit["inverted"] == 0, f"OP-09 UV audit failed: {audit}"
    print(f"[OP-09] DONE: {mp4_path.name} ({mp4_path.stat().st_size / 1e6:.2f} MB) + {hero_path.name} | UV audit={audit}", flush=True)


def run_twin(corpus: dict):
    W, H, fps, dur = 1280, 720, 30, 18.0
    n_frames = int(dur * fps)
    mp4_path = OUT_DIR / "asian_hate_2021_2026_twin_film.mp4"
    hero_path = OUT_DIR / "asian_hate_twin_hero.png"
    wav_path = OUT_DIR / "_tmp_twin.wav"

    l, r = synth_audio_twin(dur)
    write_stereo_wav(wav_path, l, r)
    pairs = _select_twin_pairs(corpus)
    vig = make_vignette(W, H, 0.28)
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}

    writer = FFmpegPipeWriter(mp4_path, wav_path, W, H, fps, crf=23)
    for f in range(n_frames):
        frame = render_twin_frame(W, H, f / float(n_frames), corpus, pairs, vig, audit)
        writer.write(frame)
    writer.close()
    wav_path.unlink(missing_ok=True)

    vig_h = make_vignette(1920, 1080, 0.28)
    hero = render_twin_frame(1920, 1080, 0.14, corpus, pairs, vig_h, audit)
    cv2.imwrite(str(hero_path), hero)
    assert audit["mirrored"] == 0 and audit["inverted"] == 0, f"TWIN UV audit failed: {audit}"
    print(f"[TWIN ] DONE: {mp4_path.name} ({mp4_path.stat().st_size / 1e6:.2f} MB) + {hero_path.name} | UV audit={audit}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Render SCION OP-04, OP-08, OP-09 & Asian Hate Reverse-Twin films")
    parser.add_argument("--only", choices=["op04", "op08", "op09", "twin", "all"], default="all")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    corpus = load_all_runs()
    print(f"Loaded 6 runs: {corpus['total_slots']} slots ({corpus['total_surviving']} surviving + {corpus['total_tombstones']} tombstones), {len(corpus['all_cards'])} cards loaded.", flush=True)

    if args.only in ("op04", "all"):
        run_op04(corpus)
    if args.only in ("op08", "all"):
        run_op08(corpus)
    if args.only in ("op09", "all"):
        run_op09(corpus)
    if args.only in ("twin", "all"):
        run_twin(corpus)


if __name__ == "__main__":
    main()
