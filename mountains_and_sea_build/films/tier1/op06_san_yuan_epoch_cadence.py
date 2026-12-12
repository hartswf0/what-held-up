#!/usr/bin/env python3
"""
SCION-OP-06: SAN_YUAN_EPOCH_CADENCE
Unbroken isometric horizontal handscroll glide across 05:28 -> 25:02 where flat pingyuan
carpets buckle upward into gaoyuan spires over crimson datum grids while detached Ghost Sign
sheets lift off the ridge like glowing paper cranes into the dark foreground margin.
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
    load_corpus_data,
    load_font,
    mux_video_and_audio,
    warp_card_onto_quad,
    write_stereo_wav,
)


def build_sanyuan_field(anchor_signs: List[dict], nx: int = 128, nz: int = 24):
    """
    Compiles a non-periodic San Yuan terrain ribbon directly from the real 05:28 -> 25:02
    (328s .. 1502s) temporal density of 6a6u6p6IvEo anchor signs.
    Returns world X [0..48], Z [-6..+6], Y elevation, and crimson valley mask.
    """
    xs = np.linspace(0.0, 48.0, nx, dtype=np.float32)
    zs = np.linspace(-6.0, 6.0, nz, dtype=np.float32)
    GX, GZ = np.meshgrid(xs, zs)

    # Real temporal kernel density across 328s..1502s (distinct regime chapters, non-periodic!)
    dens = np.zeros(nx, dtype=np.float32)
    for s in anchor_signs:
        t_u = (float(s["peak_sec"]) - 328.0) / (1502.0 - 328.0)
        x_pos = max(0.0, min(1.0, t_u)) * 48.0
        w = 1.45 if s.get("is_ghost_sign") else 1.0
        dens += w * np.exp(-((xs - x_pos) ** 2) / 1.35)
    dens = dens / (dens.max() + 1e-6)

    # Winding crimson river valley centerline across the ribbon
    river_z = 1.65 * np.sin(xs * 0.21 + 0.5) + 0.85 * np.cos(xs * 0.43 - 1.1)
    dist_river = np.abs(GZ - river_z[None, :])
    valley_mask = np.exp(-(dist_river ** 2) / 1.85)

    # Pingyuan plains stay low/flat; high-density clusters buckle sharply into stacked Gaoyuan spires!
    spire_env = np.power(np.clip(dens[None, :] - 0.16, 0.0, 1.0), 1.45) * 6.8
    cross_ridge = np.exp(-((GZ + 0.8 * np.sin(xs * 0.18)[None, :]) ** 2) / 11.5)
    # Stepped craggy spire quantization
    raw_h = spire_env * cross_ridge * (1.0 - 0.88 * valley_mask)
    crag = 0.22 * np.abs(np.sin(GX * 0.85 + GZ * 0.65)) * (dens[None, :] > 0.28)
    GY = np.maximum(0.0, raw_h + crag - 0.32 * valley_mask)

    return GX, GY, GZ, dens, river_z, valley_mask


def iso_project(x: np.ndarray, y: np.ndarray, z: np.ndarray, cam_x: float, W: int, H: int):
    """Oblique isometric projection matching SAN_YUAN_EPOCH_CADENCE.jpeg."""
    sx = W / 1920.0
    sy = H / 1080.0
    dx = x - cam_x
    # Rightward oblique axis tilted gently upward-right, depth Z receding upper-left
    u = W * 0.48 + dx * (62.0 * sx) - z * (36.0 * sx)
    v = H * 0.64 - dx * (10.5 * sy) - z * (23.0 * sy) - y * (56.0 * sy)
    return u, v


def draw_paper_crane(frame: np.ndarray, cx: float, cy: float, size: float, flap_phase: float, col_bgr=(155, 224, 255)):
    """Draws a glowing golden-white origami paper crane silhouette."""
    flap = math.sin(flap_phase) * size * 0.55
    body = np.array([
        [cx - size * 0.9, cy + size * 0.15],
        [cx, cy - size * 0.10],
        [cx + size * 0.95, cy - size * 0.30],
        [cx + size * 0.15, cy + size * 0.28],
    ], dtype=np.int32)
    wing_l = np.array([
        [cx - size * 0.2, cy],
        [cx - size * 0.65, cy - size * 0.75 + flap],
        [cx + size * 0.25, cy - size * 0.12],
    ], dtype=np.int32)
    wing_r = np.array([
        [cx - size * 0.05, cy + size * 0.05],
        [cx + size * 0.55, cy - size * 0.88 - flap * 0.7],
        [cx + size * 0.35, cy - size * 0.08],
    ], dtype=np.int32)
    cv2.fillPoly(frame, [body, wing_l, wing_r], col_bgr)
    cv2.polylines(frame, [body], True, (235, 248, 255), 1, cv2.LINE_AA)


def render_op06_frame(W: int, H: int, t_norm: float, data: dict, field, audit: Dict[str, int] = None) -> np.ndarray:
    frame = np.full((H, W, 3), (6, 6, 8), dtype=np.uint8)
    sx, sy = W / 1920.0, H / 1080.0
    GX, GY, GZ, dens, river_z, valley_mask = field
    nz, nx = GX.shape

    # Unbroken horizontal handscroll glide across X [9.0 .. 39.0]
    cam_x = 9.5 + t_norm * 29.0
    breath_y = math.sin(t_norm * math.pi * 4.0) * 0.12

    # 1. Precision Red-and-White Coordinate Datum Grid Underneath the Table-Scroll
    datum_y = -0.95 + breath_y
    xs_grid = np.linspace(max(0.0, cam_x - 22.0), min(48.0, cam_x + 22.0), 23)
    zs_grid = np.linspace(-7.5, 7.5, 11)
    for xv in xs_grid:
        u0, v0 = iso_project(xv, datum_y, -7.5, cam_x, W, H)
        u1, v1 = iso_project(xv, datum_y, 7.5, cam_x, W, H)
        is_major = int(round(xv)) % 4 == 0
        col = (48, 52, 165) if is_major else (34, 36, 44)
        cv2.line(frame, (int(u0), int(v0)), (int(u1), int(v1)), col, 1, cv2.LINE_AA)
    for zv in zs_grid:
        u0, v0 = iso_project(max(0.0, cam_x - 22.0), datum_y, zv, cam_x, W, H)
        u1, v1 = iso_project(min(48.0, cam_x + 22.0), datum_y, zv, cam_x, W, H)
        is_red = abs(zv) < 0.8 or abs(abs(zv) - 6.0) < 0.8
        col = (52, 58, 195) if is_red else (38, 40, 48)
        cv2.line(frame, (int(u0), int(v0)), (int(u1), int(v1)), col, 1, cv2.LINE_AA)

    # Vertical datum drop-pins & red/gold origin nodes along the foreground margin
    for xv in xs_grid[::3]:
        ut, vt = iso_project(xv, 0.0 + breath_y, -6.0, cam_x, W, H)
        ub, vb = iso_project(xv, datum_y - 0.85, -6.6, cam_x, W, H)
        cv2.line(frame, (int(ut), int(vt)), (int(ub), int(vb)), (135, 142, 155), 1, cv2.LINE_AA)
        cv2.circle(frame, (int(ub), int(vb)), max(2, int(3.5 * sx)), (70, 90, 235), -1, cv2.LINE_AA)

    # 2. Project Terrain Ribbon & Painter's Sort Back-to-Front (high Z -> low Z)
    U, V = iso_project(GX, GY + breath_y, GZ, cam_x, W, H)
    all_cards = data["all_imgs"]
    ghost_cards = data["ghost_imgs"]

    # Determine visible column window for speed
    c_min = max(0, int((cam_x - 20.0) / 48.0 * (nx - 1)))
    c_max = min(nx - 2, int((cam_x + 20.0) / 48.0 * (nx - 1)))

    for r in range(nz - 2, -1, -1):
        for c in range(c_min, c_max + 1):
            q = np.array([
                [U[r, c], V[r, c]],
                [U[r, c + 1], V[r, c + 1]],
                [U[r + 1, c + 1], V[r + 1, c + 1]],
                [U[r + 1, c], V[r + 1, c]],
            ], dtype=np.float32)
            if q[:, 0].max() < -40 or q[:, 0].min() > W + 40 or q[:, 1].max() < -40 or q[:, 1].min() > H + 40:
                continue
            qi = q.astype(np.int32)
            elev = float(GY[r, c])
            vm = float(valley_mask[r, c])

            if vm > 0.46 and elev < 0.85:
                # Crimson River Valley contour trough
                pulse = 0.85 + 0.15 * math.sin(t_norm * 10.0 + c * 0.25)
                fill_c = (14, 12, int(28 + 26 * vm))
                wire_c = (46, 52, int(min(255, (150 + 95 * vm) * pulse)))
                cv2.fillConvexPoly(frame, qi, fill_c)
                cv2.polylines(frame, [qi], True, wire_c, 1, cv2.LINE_AA)
            else:
                # Archival terrain quad: Pingyuan carpet or Gaoyuan spire slope!
                shade_v = min(52, int(18 + elev * 5.2))
                cv2.fillConvexPoly(frame, qi, (shade_v, shade_v + 2, shade_v + 6))
                wire_c = (54, 62, 160) if elev > 1.8 else (68, 74, 84)
                cv2.polylines(frame, [qi], True, wire_c, 1, cv2.LINE_AA)

                # Tile 100% upright, unmirrored, aspect-preserved SignCards onto terrain quads
                im = all_cards[(c * 5 + r * 11) % len(all_cards)]
                bright = min(1.08, 0.72 + elev * 0.08)
                warp_card_onto_quad(
                    frame,
                    im,
                    q,
                    border_bgr=(132, 145, 162) if elev > 1.2 else (90, 96, 108),
                    brightness=bright,
                    pad=0.04,
                    min_dim=7.5,
                    audit=audit,
                )

    # 3. Glowing Golden Trajectory River Trail Along the Crimson Valley
    trail_pts = []
    for c in range(c_min, c_max + 1):
        xv = float(GX[0, c])
        zv = float(river_z[c])
        ut, vt = iso_project(xv, 0.12 + breath_y, zv, cam_x, W, H)
        trail_pts.append([int(ut), int(vt)])
    if len(trail_pts) >= 2:
        glow_l = np.zeros_like(frame)
        cv2.polylines(glow_l, [np.array(trail_pts, dtype=np.int32)], False, (95, 175, 250), 2, cv2.LINE_AA)
        blur = cv2.GaussianBlur(glow_l, (11, 11), 3.0)
        frame[:] = np.clip(frame.astype(np.int16) + glow_l.astype(np.int16) + (blur.astype(np.int16) * 0.6).astype(np.int16), 0, 255).astype(np.uint8)

    # 4. Detached Ghost Sign Sheets & Glowing Paper Cranes Lifting Off Spires into Dark Foreground Margin!
    for f_k in range(18):
        # Deterministic origin anchored to high-density spire peaks
        origin_x = 6.0 + (f_k * 2.35) % 38.0
        if abs(origin_x - cam_x) > 19.0:
            continue
        ph = (t_norm * 1.15 + f_k * 0.13) % 1.0
        c_idx = min(nx - 1, max(0, int(origin_x / 48.0 * (nx - 1))))
        peak_h = float(GY[:, c_idx].max())
        # Flight arc lifting off the ridge and drifting toward the dark foreground margin (negative Z)
        arc_x = origin_x + ph * 3.8
        arc_z = -0.5 - ph * 7.8 + math.sin(ph * math.pi * 2.0 + f_k) * 0.65
        arc_y = peak_h + 0.5 + math.sin(ph * math.pi) * 2.8 - ph * 1.6 + breath_y

        u_orig, v_orig = iso_project(origin_x, peak_h + breath_y, -0.5, cam_x, W, H)
        u_cur, v_cur = iso_project(arc_x, arc_y, arc_z, cam_x, W, H)

        # Delicate golden tether trajectory arc
        mid_u = 0.5 * (u_orig + u_cur)
        mid_v = 0.5 * (v_orig + v_cur) - 24.0 * sy
        arc_pts = []
        for s_i in range(12):
            tt = s_i / 11.0
            bu = (1 - tt) ** 2 * u_orig + 2 * (1 - tt) * tt * mid_u + tt ** 2 * u_cur
            bv = (1 - tt) ** 2 * v_orig + 2 * (1 - tt) * tt * mid_v + tt ** 2 * v_cur
            arc_pts.append([int(bu), int(bv)])
        cv2.polylines(frame, [np.array(arc_pts, dtype=np.int32)], False, (75, 118, 165), 1, cv2.LINE_AA)

        if f_k % 2 == 0:
            # Detached glowing Ghost Sign sheet (100% upright & readable!)
            g_im = ghost_cards[f_k % len(ghost_cards)]
            tilt = math.sin(t_norm * 8.0 + f_k * 1.7) * 14.0
            blit_card_upright(
                frame,
                g_im,
                u_cur,
                v_cur,
                max_w=54.0 * sx,
                max_h=42.0 * sy,
                tilt_deg=tilt,
                border_bgr=(165, 220, 255),
                brightness=1.08,
                audit=audit,
            )
        else:
            # Glowing golden paper crane glyph
            draw_paper_crane(frame, u_cur, v_cur, 14.0 * sx, t_norm * 18.0 + f_k * 2.1)

    # Extra miniature paper-crane flock rising near upper-left and upper-right margins
    for b_k in range(14):
        bx = cam_x - 13.5 + (b_k * 2.1 + t_norm * 5.0) % 27.0
        bz = 2.5 + math.sin(b_k * 1.3) * 3.0
        by = 3.2 + (b_k % 4) * 0.65 + math.sin(t_norm * 6.0 + b_k) * 0.35
        bu, bv = iso_project(bx, by, bz, cam_x, W, H)
        if 80 * sy < bv < H - 40 * sy:
            draw_paper_crane(frame, bu, bv, (8.0 + (b_k % 3) * 2.2) * sx, t_norm * 20.0 + b_k * 1.4)

    # 5. Top Precision Cartographic Timeline Ruler (05:28 -> 25:02)
    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    dr = ImageDraw.Draw(pil)
    f_hdr = load_font(max(12, int(17 * sy)))
    f_tk = load_font(max(11, int(15 * sy)))

    dr.text((int(34 * sx), int(24 * sy)), "CONTINUOUS SHAN SHUI ATLAS // SAN YUAN EPOCH CADENCE // SEAM: 0x6A6U", font=f_hdr, fill=(228, 232, 240))
    cur_sec = int(round(328 + t_norm * (1502 - 328)))
    mm, ss = divmod(cur_sec, 60)
    right_lbl = f"T[{mm:02d}:{ss:02d}] · 05:28..25:02 · 42 GHOST FLOCKS"
    dr.text((W - int(495 * sx), int(24 * sy)), right_lbl, font=f_hdr, fill=(225, 192, 138))

    rule_y = int(58 * sy)
    x_l, x_r = int(34 * sx), W - int(34 * sx)
    dr.line([(x_l, rule_y), (x_r, rule_y)], fill=(140, 146, 160), width=1)
    n_ticks = 72
    for ti in range(n_ticks + 1):
        tx = x_l + int((ti / n_ticks) * (x_r - x_l))
        is_maj = ti % 12 == 0
        th = int(16 * sy) if is_maj else int(8 * sy)
        dr.line([(tx, rule_y), (tx, rule_y + th)], fill=(210, 214, 222) if is_maj else (105, 110, 122), width=1)
        if is_maj:
            sec_m = int(round(328 + (ti / n_ticks) * (1502 - 328)))
            m_m, s_m = divmod(sec_m, 60)
            dr.text((tx - int(18 * sx), rule_y + int(22 * sy)), f"{m_m:02d}:{s_m:02d}", font=f_tk, fill=(216, 220, 228))

    # Glowing playhead diamond on ruler
    ph_x = x_l + int(t_norm * (x_r - x_l))
    dr.polygon([(ph_x, rule_y - 6), (ph_x + 6, rule_y), (ph_x, rule_y + 6), (ph_x - 6, rule_y)], fill=(235, 78, 72))

    # Bottom minimal status
    dr.text((int(34 * sx), H - int(34 * sy)), "SCION-OP-06 // PINGYUAN CARPETS -> GAOYUAN SPIRES · 0% UV MIRROR · 100 VERIFIED SIGNCARDS", font=f_tk, fill=(165, 172, 186))
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def synthesize_op06_audio(wav_path: Path, duration_sec: float, dens: np.ndarray):
    """Guqin pentatonic harmonics over Pingyuan plains -> paper-storm polyrhythms over Gaoyuan spires."""
    sr = 44100
    N = int(round(duration_sec * sr))
    t = np.arange(N, dtype=np.float32) / sr
    left = np.zeros(N, dtype=np.float32)
    right = np.zeros(N, dtype=np.float32)

    # Interpolate spire density envelope across film duration
    d_env = np.interp(t / duration_sec, np.linspace(0.0, 1.0, len(dens)), dens).astype(np.float32)

    # Low meditative silk-scroll bed
    bed = 0.08 * np.sin(2 * np.pi * 73.42 * t) + 0.05 * np.sin(2 * np.pi * 110.0 * t)
    left += bed
    right += bed

    # Plucked Guqin pentatonic harmonics (D3, E3, G3, A3, B3, D4, E4, A4)
    penta = [146.83, 164.81, 196.00, 220.00, 246.94, 293.66, 329.63, 440.00]
    for k in range(int(duration_sec * 1.8)):
        ts_0 = 0.25 + k * 0.54
        i0 = int(ts_0 * sr)
        dur = int(1.35 * sr)
        if i0 + dur < N:
            tp = np.arange(dur, dtype=np.float32) / sr
            f = penta[(k * 3) % len(penta)]
            # Subtle pitch glide (guqin yin-nao)
            f_glide = f * (1.0 + 0.012 * np.exp(-tp * 6.0))
            pluck = 0.13 * np.exp(-tp * 2.6) * (np.sin(2 * np.pi * f_glide * tp) + 0.35 * np.sin(4 * np.pi * f_glide * tp))
            pan = 0.25 + 0.5 * ((k % 4) / 3.0)
            left[i0:i0 + dur] += pluck * (1.0 - pan * 0.45)
            right[i0:i0 + dur] += pluck * (0.55 + pan * 0.45)

    # Paper-storm percussive polyrhythms gated by Gaoyuan spire height!
    rng = np.random.RandomState(606)
    noise = np.convolve(rng.randn(N).astype(np.float32), np.ones(18, dtype=np.float32) / 18.0, mode="same")
    pulse_grid = np.maximum(0.0, np.sin(2 * np.pi * 6.0 * t)) ** 4 + 0.6 * np.maximum(0.0, np.sin(2 * np.pi * 9.0 * t)) ** 4
    storm = 0.14 * noise * (0.15 + 0.85 * np.clip(d_env * 1.4, 0.0, 1.0)) * (0.35 + 0.65 * pulse_grid)
    left += storm * 0.9
    right += np.roll(storm, 220) * 0.9

    write_stereo_wav(wav_path, left, right, sr)


_G_DATA = None
_G_FIELD = None


def _init_worker():
    global _G_DATA, _G_FIELD
    _G_DATA = load_corpus_data()
    _G_FIELD = build_sanyuan_field(_G_DATA["anchor_signs"])


def _render_worker(args):
    idx, total, W, H = args
    t_norm = idx / max(1.0, float(total - 1))
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    fr = render_op06_frame(W, H, t_norm, _G_DATA, _G_FIELD, audit=audit)
    return idx, fr, audit


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_corpus_data()
    field = build_sanyuan_field(data["anchor_signs"])

    # 1. 1920x1080 Hero Diagnostic Plate
    hero_audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    hero = render_op06_frame(1920, 1080, 0.48, data, field, audit=hero_audit)
    hero_path = OUT_DIR / "op06_hero.png"
    cv2.imwrite(str(hero_path), hero)
    cv2.imwrite(str(ARTIFACT_DIR / "op06_hero.png"), hero)
    print(f"[OP-06] Saved hero plate {hero_path} | audit={hero_audit}")

    # 2. 1280x720 30fps Unbroken Scroll Film (18.0s = 540 frames)
    W, H, FPS, N_FRAMES = 1280, 720, 30, 540
    temp_vid = OUT_DIR / "_op06_silent.mp4"
    temp_wav = OUT_DIR / "_op06_proc.wav"
    final_mp4 = OUT_DIR / "op06_san_yuan_epoch_cadence.mp4"

    writer = cv2.VideoWriter(str(temp_vid), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    tot_mounted = tot_mirrored = tot_inverted = 0
    tasks = [(i, N_FRAMES, W, H) for i in range(N_FRAMES)]
    with ProcessPoolExecutor(max_workers=8, initializer=_init_worker) as ex:
        for idx, fr, aud in ex.map(_render_worker, tasks, chunksize=8):
            writer.write(fr)
            tot_mounted += aud["mounted"]
            tot_mirrored += aud["mirrored"]
            tot_inverted += aud["inverted"]
    writer.release()

    dur_sec = N_FRAMES / float(FPS)
    synthesize_op06_audio(temp_wav, dur_sec, field[3])
    mux_video_and_audio(temp_vid, temp_wav, final_mp4, dur_sec, street_offset_sec=680.0, proc_vol=0.84, street_vol=0.28)
    print(f"[OP-06] Delivered {final_mp4} ({dur_sec:.1f}s) | total_mounted={tot_mounted} mirrored={tot_mirrored} inverted={tot_inverted}")


if __name__ == "__main__":
    main()
