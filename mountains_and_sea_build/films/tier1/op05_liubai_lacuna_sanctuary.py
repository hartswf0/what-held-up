#!/usr/bin/env python3
"""
SCION-OP-05: LIUBAI_LACUNA_SANCTUARY
7-plane lateral multiplane track across warm golden-ochre Song jiehua timber halls
holding witnessed street signs vs. colossal glowing white-wireframe empty museum portals
for the 42 Ghost Signs & 74 Tombstones connected by taut white provenance chords (0% fog masking).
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
    draw_cliff_pine,
    load_corpus_data,
    load_font,
    mux_video_and_audio,
    warp_card_onto_quad,
    write_stereo_wav,
)


def draw_crag_mass(
    frame: np.ndarray,
    poly_pts: List[Tuple[float, float]],
    grid_rows: int,
    grid_cols: int,
    fill_bgr: Tuple[int, int, int],
    crimson_bgr: Tuple[int, int, int],
    gold_rim_bgr: Tuple[int, int, int],
    cards: List[np.ndarray],
    card_seed: int,
    mount_stride: int = 2,
    audit: Dict[str, int] = None,
    anchor_out: List[Tuple[int, int]] = None,
):
    """Draws a dark crimson-wired rocky crag with Song cunfa facets and upright SignCards."""
    pts = np.array(poly_pts, dtype=np.float32)
    cv2.fillPoly(frame, [pts.astype(np.int32)], fill_bgr)

    xs = pts[:, 0]
    ys = pts[:, 1]
    x0, x1 = float(xs.min()), float(xs.max())
    y0, y1 = float(ys.min()), float(ys.max())
    poly_cnt = pts.astype(np.int32)

    # Build a slightly irregular topographic mesh inside the crag polygon
    rng = np.random.RandomState(card_seed)
    gx = np.linspace(x0, x1, grid_cols)
    gy = np.linspace(y0, y1, grid_rows)
    GX, GY = np.meshgrid(gx, gy)
    jitter_x = rng.uniform(-0.18, 0.18, GX.shape) * (x1 - x0) / max(1, grid_cols - 1)
    jitter_y = rng.uniform(-0.16, 0.16, GY.shape) * (y1 - y0) / max(1, grid_rows - 1)
    GX = GX + jitter_x
    GY = GY + jitter_y

    # Draw crimson topographic wireframe & golden upper rim highlights
    for r in range(grid_rows - 1):
        for c in range(grid_cols - 1):
            cx = float(0.25 * (GX[r, c] + GX[r, c + 1] + GX[r + 1, c + 1] + GX[r + 1, c]))
            cy = float(0.25 * (GY[r, c] + GY[r, c + 1] + GY[r + 1, c + 1] + GY[r + 1, c]))
            if cv2.pointPolygonTest(poly_cnt, (cx, cy), False) < 0.0:
                continue
            q = np.array([
                [GX[r, c], GY[r, c]],
                [GX[r, c + 1], GY[r, c + 1]],
                [GX[r + 1, c + 1], GY[r + 1, c + 1]],
                [GX[r + 1, c], GY[r + 1, c]],
            ], dtype=np.float32)
            qi = q.astype(np.int32)
            # Subtle warm ochre shading near top of crag, deeper obsidian-crimson below
            t_v = (cy - y0) / max(1.0, y1 - y0)
            wire = gold_rim_bgr if t_v < 0.24 else crimson_bgr
            shade = (
                int(fill_bgr[0] + (1.0 - t_v) * 14),
                int(fill_bgr[1] + (1.0 - t_v) * 18),
                int(fill_bgr[2] + (1.0 - t_v) * 28),
            )
            cv2.fillConvexPoly(frame, qi, shade)
            # Subtle Northern Song axe-cut cunfa rock cleavage strokes
            p_top = 0.5 * (q[0] + q[1])
            p_bot = 0.5 * (q[3] + q[2])
            cv2.line(frame, (int(p_top[0]), int(p_top[1])), (int(p_bot[0]), int(p_bot[1])),
                     (min(255, shade[0] + 18), min(255, shade[1] + 18), min(255, shade[2] + 24)), 1, cv2.LINE_AA)
            cv2.polylines(frame, [qi], True, wire, 1, cv2.LINE_AA)

            # Mount upright, unmirrored witnessed SignCards on crag facets
            if (r + c * 2 + card_seed) % mount_stride == 0 and t_v > 0.15 and t_v < 0.88:
                im = cards[(r * 7 + c * 3 + card_seed) % len(cards)]
                ok = warp_card_onto_quad(
                    frame,
                    im,
                    q,
                    border_bgr=(120, 145, 175) if t_v < 0.3 else (95, 108, 130),
                    brightness=0.84 - 0.14 * t_v,
                    pad=0.06,
                    min_dim=11.0,
                    audit=audit,
                )
                if ok and anchor_out is not None:
                    anchor_out.append((int(cx), int(cy)))

    # Crisp outer ridge contour
    cv2.polylines(frame, [poly_cnt], True, crimson_bgr, 2, cv2.LINE_AA)


def draw_jiehua_pavilion(
    frame: np.ndarray,
    cx: float,
    base_y: float,
    w: float,
    h: float,
    stories: int,
    primary_bgr: Tuple[int, int, int],
    secondary_bgr: Tuple[int, int, int],
    fill_bgr: Tuple[int, int, int],
    glow: bool = False,
):
    """Song jiehua ruled-line timber hall / pavilion (warm ochre or white-wireframe ghost)."""
    canvas = np.zeros_like(frame) if glow else frame

    # Stone / timber terrace podium + balustrade
    pod_h = h * 0.14
    pod_w = w * 1.18
    p_pts = np.array([
        [cx - pod_w * 0.5, base_y - pod_h],
        [cx + pod_w * 0.5, base_y - pod_h],
        [cx + pod_w * 0.56, base_y],
        [cx - pod_w * 0.56, base_y],
    ], dtype=np.int32)
    cv2.fillConvexPoly(canvas, p_pts, fill_bgr)
    cv2.polylines(canvas, [p_pts], True, primary_bgr, 2, cv2.LINE_AA)
    # Balustrade posts
    n_posts = max(6, int(pod_w / 18))
    for i in range(n_posts + 1):
        px = cx - pod_w * 0.5 + (i / n_posts) * pod_w
        cv2.line(canvas, (int(px), int(base_y - pod_h)), (int(px), int(base_y - pod_h - h * 0.06)), secondary_bgr, 1, cv2.LINE_AA)
    cv2.line(canvas, (int(cx - pod_w * 0.5), int(base_y - pod_h - h * 0.06)), (int(cx + pod_w * 0.5), int(base_y - pod_h - h * 0.06)), primary_bgr, 1, cv2.LINE_AA)

    cur_y = base_y - pod_h
    story_h = (h * 0.86) / max(1, stories)
    for st in range(stories):
        shrink = 1.0 - st * 0.16
        sw = w * shrink
        col_h = story_h * 0.54
        roof_h = story_h * 0.46

        # Columns & lattice bays
        rect = np.array([
            [cx - sw * 0.42, cur_y - col_h],
            [cx + sw * 0.42, cur_y - col_h],
            [cx + sw * 0.42, cur_y],
            [cx - sw * 0.42, cur_y],
        ], dtype=np.int32)
        if not glow:
            cv2.fillConvexPoly(canvas, rect, fill_bgr)
        cv2.polylines(canvas, [rect], True, primary_bgr, 1, cv2.LINE_AA)
        n_cols = 5 if stories <= 2 else 4
        for ci in range(n_cols + 1):
            col_x = cx - sw * 0.42 + (ci / n_cols) * (sw * 0.84)
            cv2.line(canvas, (int(col_x), int(cur_y)), (int(col_x), int(cur_y - col_h)), primary_bgr, 1, cv2.LINE_AA)
        # Horizontal tie beam & dougong brackets
        beam_y = cur_y - col_h * 0.78
        cv2.line(canvas, (int(cx - sw * 0.45), int(beam_y)), (int(cx + sw * 0.45), int(beam_y)), secondary_bgr, 1, cv2.LINE_AA)

        # Sweeping upturned Song roof eaves
        eave_y = cur_y - col_h
        ridge_y = eave_y - roof_h
        eave_w = sw * 0.72
        ridge_w = sw * 0.34 if st < stories - 1 else sw * 0.22
        roof_poly = np.array([
            [cx - eave_w, eave_y - roof_h * 0.18],
            [cx - eave_w * 0.78, eave_y + roof_h * 0.08],
            [cx + eave_w * 0.78, eave_y + roof_h * 0.08],
            [cx + eave_w, eave_y - roof_h * 0.18],
            [cx + ridge_w, ridge_y],
            [cx - ridge_w, ridge_y],
        ], dtype=np.int32)
        if not glow:
            cv2.fillPoly(canvas, [roof_poly], fill_bgr)
        cv2.polylines(canvas, [roof_poly], True, primary_bgr, 2, cv2.LINE_AA)
        # Roof tile rib lines
        n_ribs = max(7, int(eave_w / 10))
        for ri in range(1, n_ribs):
            t_r = ri / n_ribs
            rx_top = (cx - ridge_w) + t_r * (2 * ridge_w)
            rx_bot = (cx - eave_w * 0.88) + t_r * (2 * eave_w * 0.88)
            cv2.line(canvas, (int(rx_top), int(ridge_y)), (int(rx_bot), int(eave_y + roof_h * 0.05)), secondary_bgr, 1, cv2.LINE_AA)

        # Finial spire on top story
        if st == stories - 1:
            cv2.line(canvas, (int(cx), int(ridge_y)), (int(cx), int(ridge_y - roof_h * 0.55)), primary_bgr, 2, cv2.LINE_AA)
            cv2.circle(canvas, (int(cx), int(ridge_y - roof_h * 0.32)), max(2, int(w * 0.025)), primary_bgr, 1, cv2.LINE_AA)

        cur_y = ridge_y + roof_h * 0.12

    if glow:
        blur = cv2.GaussianBlur(canvas, (11, 11), 3.2)
        frame[:] = np.clip(frame.astype(np.int16) + canvas.astype(np.int16) + (blur.astype(np.int16) * 0.55).astype(np.int16), 0, 255).astype(np.uint8)


def draw_jiehua_bridge(
    frame: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    arch_h: float,
    primary_bgr: Tuple[int, int, int],
    secondary_bgr: Tuple[int, int, int],
    fill_bgr: Tuple[int, int, int],
):
    """Grounded arched Song timber bridge with deck, railings, posts, and underside arch ribs."""
    n = 28
    ts = np.linspace(0.0, 1.0, n)
    xs = x0 + ts * (x1 - x0)
    ys_top = y0 + ts * (y1 - y0) - arch_h * np.sin(ts * math.pi)
    ys_bot = ys_top + max(10.0, abs(x1 - x0) * 0.085)
    ys_rail = ys_top - max(9.0, abs(x1 - x0) * 0.065)

    deck_poly = np.vstack([
        np.stack([xs, ys_top], axis=-1),
        np.stack([xs[::-1], ys_bot[::-1]], axis=-1),
    ]).astype(np.int32)
    cv2.fillPoly(frame, [deck_poly], fill_bgr)
    cv2.polylines(frame, [np.stack([xs, ys_top], axis=-1).astype(np.int32)], False, primary_bgr, 2, cv2.LINE_AA)
    cv2.polylines(frame, [np.stack([xs, ys_bot], axis=-1).astype(np.int32)], False, primary_bgr, 2, cv2.LINE_AA)
    cv2.polylines(frame, [np.stack([xs, ys_rail], axis=-1).astype(np.int32)], False, primary_bgr, 1, cv2.LINE_AA)

    for i in range(0, n, 2):
        cv2.line(frame, (int(xs[i]), int(ys_rail[i])), (int(xs[i]), int(ys_bot[i])), secondary_bgr, 1, cv2.LINE_AA)
        if i + 2 < n:
            cv2.line(frame, (int(xs[i]), int(ys_top[i])), (int(xs[i + 2]), int(ys_bot[i + 2])), secondary_bgr, 1, cv2.LINE_AA)


def draw_ornate_lacuna_portal(
    frame: np.ndarray,
    cx: float,
    cy: float,
    pw: float,
    ph: float,
    tilt_y: float = 0.0,
    pulse: float = 1.0,
) -> List[Tuple[int, int]]:
    """
    Colossal glowing hollow white-wireframe ornate museum portal representing erased Ghost Signs & Tombstones.
    Returns anchor vertices for taut white provenance chords.
    """
    canvas = np.zeros_like(frame)
    hw, hh = pw * 0.5, ph * 0.5
    outer = np.array([
        [cx - hw, cy - hh - tilt_y],
        [cx + hw, cy - hh + tilt_y],
        [cx + hw, cy + hh + tilt_y],
        [cx - hw, cy + hh - tilt_y],
    ], dtype=np.float32)

    # Darkened recessed void interior (transparent to background cards/tombstones, 0% fog!)
    inset_scales = [1.0, 0.92, 0.84]
    col_bright = (int(242 * pulse), int(246 * pulse), int(255 * pulse))
    col_mid = (int(196 * pulse), int(204 * pulse), int(218 * pulse))

    for idx, sc in enumerate(inset_scales):
        q = cx_scale(outer, cx, cy, sc)
        cv2.polylines(canvas, [q.astype(np.int32)], True, col_bright if idx != 1 else col_mid, 2 if idx == 0 else 1, cv2.LINE_AA)

    # Ornate baroque corner volutes & miter filigree
    for corner_i in range(4):
        p_out = outer[corner_i]
        p_in = cx_scale(outer, cx, cy, 0.84)[corner_i]
        cv2.line(canvas, (int(p_out[0]), int(p_out[1])), (int(p_in[0]), int(p_in[1])), col_bright, 1, cv2.LINE_AA)
        # Corner scroll rings
        mid = 0.5 * (p_out + p_in)
        rad = max(3, int(min(pw, ph) * 0.045))
        cv2.circle(canvas, (int(mid[0]), int(mid[1])), rad, col_bright, 1, cv2.LINE_AA)
        cv2.circle(canvas, (int(p_out[0]), int(p_out[1])), max(2, rad // 2), col_bright, 1, cv2.LINE_AA)

    # Subtle radial miter ticks along frame edges
    q_in = cx_scale(outer, cx, cy, 0.84)
    for edge in range(4):
        a0, a1 = outer[edge], outer[(edge + 1) % 4]
        b0, b1 = q_in[edge], q_in[(edge + 1) % 4]
        for k in range(1, 7):
            t_e = k / 7.0
            pa = (1 - t_e) * a0 + t_e * a1
            pb = (1 - t_e) * b0 + t_e * b1
            cv2.line(canvas, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), col_mid, 1, cv2.LINE_AA)

    blur = cv2.GaussianBlur(canvas, (15, 15), 4.2)
    frame[:] = np.clip(frame.astype(np.int16) + canvas.astype(np.int16) + (blur.astype(np.int16) * 0.72).astype(np.int16), 0, 255).astype(np.uint8)
    return [(int(p[0]), int(p[1])) for p in outer]


def cx_scale(pts: np.ndarray, cx: float, cy: float, sc: float) -> np.ndarray:
    c = np.array([[cx, cy]], dtype=np.float32)
    return c + (pts - c) * sc


def draw_vibrating_chord(
    frame: np.ndarray,
    p0: Tuple[int, int],
    p1: Tuple[int, int],
    t_norm: float,
    chord_idx: int,
    col_bgr: Tuple[int, int, int] = (232, 238, 248),
):
    """Taut white provenance chord with subtle acoustic standing-wave harmonic vibration."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 8.0:
        return
    nx, ny = -dy / dist, dx / dist
    # Acoustic pluck impulse envelope
    pluck_t = (t_norm * 4.0 + chord_idx * 0.23) % 1.0
    amp = 2.6 * math.exp(-pluck_t * 5.5) * math.sin(pluck_t * 42.0 + chord_idx)
    ts = np.linspace(0.0, 1.0, 22)
    xs = x0 + ts * dx + nx * amp * np.sin(ts * math.pi)
    ys = y0 + ts * dy + ny * amp * np.sin(ts * math.pi)
    cv2.polylines(frame, [np.stack([xs, ys], axis=-1).astype(np.int32)], False, col_bgr, 1, cv2.LINE_AA)
    cv2.circle(frame, (int(x0), int(y0)), 2, (250, 252, 255), -1, cv2.LINE_AA)
    cv2.circle(frame, (int(x1), int(y1)), 2, (250, 252, 255), -1, cv2.LINE_AA)


def render_op05_frame(W: int, H: int, t_norm: float, data: dict, audit: Dict[str, int] = None) -> np.ndarray:
    """Renders 1 frame of OP-05 LIUBAI_LACUNA_SANCTUARY with 7 lateral multiplane depth layers."""
    frame = np.full((H, W, 3), (6, 6, 8), dtype=np.uint8)
    sx = W / 1920.0
    sy = H / 1080.0

    # Lateral multiplane camera track (-1 .. +1) with true 1/Z parallax velocity!
    cam_pan = (t_norm - 0.5) * 240.0 * sx
    def px(x_ref: float, z_plane: float) -> float:
        return x_ref * sx - cam_pan / z_plane

    def py(y_ref: float, z_plane: float) -> float:
        return y_ref * sy + math.sin(t_norm * math.pi) * (14.0 * sy) / z_plane

    cards = data["witnessed_imgs"] + data["all_imgs"]
    ochre_hi = (145, 208, 245)   # BGR warm golden-ochre highlight
    ochre_mid = (96, 152, 198)
    ochre_fill = (16, 22, 32)
    crimson = (44, 52, 208)
    gold_rim = (95, 165, 225)
    white_hi = (248, 250, 255)
    white_mid = (195, 202, 218)

    card_anchors: List[Tuple[int, int]] = []

    # --- PLANE 0 (Z = 6.0): Far dark crimson-wired summit massif ---
    z0 = 6.0
    far_poly = [
        (px(940, z0), py(0, z0)), (px(1640, z0), py(0, z0)), (px(1740, z0), py(420, z0)),
        (px(1420, z0), py(540, z0)), (px(1040, z0), py(460, z0)), (px(820, z0), py(240, z0)),
    ]
    draw_crag_mass(frame, far_poly, 9, 9, (11, 10, 14), (36, 40, 140), (75, 115, 165), cards, 11, mount_stride=3, audit=audit)

    # --- PLANE 1 (Z = 4.5): Upper chasm crag + 5-story glowing white-wireframe ghost pagoda ---
    z1 = 4.5
    mid_back_poly = [
        (px(740, z1), py(140, z1)), (px(1080, z1), py(180, z1)), (px(1160, z1), py(660, z1)),
        (px(880, z1), py(760, z1)), (px(660, z1), py(520, z1)),
    ]
    draw_crag_mass(frame, mid_back_poly, 8, 7, (13, 12, 16), (42, 48, 175), gold_rim, cards, 23, mount_stride=2, audit=audit, anchor_out=card_anchors)

    # 5-story glowing white-wireframe ghost pagoda (upper right)
    draw_jiehua_pavilion(
        frame,
        cx=px(1385, z1),
        base_y=py(345, z1),
        w=145 * sx,
        h=295 * sy,
        stories=5,
        primary_bgr=white_hi,
        secondary_bgr=white_mid,
        fill_bgr=(12, 14, 18),
        glow=True,
    )

    # --- PLANE 2 (Z = 3.5): High arched timber bridge + upper ochre pavilions + right crag ---
    z2 = 3.5
    draw_jiehua_bridge(frame, px(990, z2), py(392, z2), px(1245, z2), py(415, z2), 34 * sy, ochre_hi, ochre_mid, ochre_fill)

    right_crag = [
        (px(1180, z2), py(360, z2)), (px(1700, z2), py(320, z2)), (px(1780, z2), py(1080, z2)),
        (px(1190, z2), py(1080, z2)), (px(1150, z2), py(640, z2)),
    ]
    draw_crag_mass(frame, right_crag, 11, 8, (14, 13, 18), crimson, gold_rim, cards, 37, mount_stride=2, audit=audit, anchor_out=card_anchors)

    # Upper-right golden timber hall & lookout pavilion
    draw_jiehua_pavilion(frame, px(1285, z2), py(420, z2), 148 * sx, 132 * sy, 1, ochre_hi, ochre_mid, ochre_fill, glow=False)
    draw_jiehua_pavilion(frame, px(1575, z2), py(360, z2), 152 * sx, 140 * sy, 1, ochre_hi, ochre_mid, ochre_fill, glow=False)
    # Gallery corridor connecting them
    cv2.rectangle(frame, (int(px(1360, z2)), int(py(365, z2))), (int(px(1500, z2)), int(py(408, z2))), ochre_fill, -1)
    cv2.rectangle(frame, (int(px(1360, z2)), int(py(365, z2))), (int(px(1500, z2)), int(py(408, z2))), ochre_hi, 1, cv2.LINE_AA)

    # --- PLANE 3 (Z = 2.6): COLOSSAL GLOWING WHITE-WIREFRAME EMPTY MUSEUM PORTALS + GHOST PAVILION (0% FOG!) ---
    z3 = 2.6
    # Center-left towering ornate empty portal (42 Ghost Signs) — clear separation from ghost pavilion!
    pulse = 0.94 + 0.06 * math.sin(t_norm * math.pi * 6.0)
    portal1_verts = draw_ornate_lacuna_portal(frame, px(830, z3), py(318, z3), 144 * sx, 192 * sy, tilt_y=6 * sy, pulse=pulse)
    # Center-right towering ornate empty portal (74 Tombstones)
    portal2_verts = draw_ornate_lacuna_portal(frame, px(1395, z3), py(555, z3), 174 * sx, 234 * sy, tilt_y=12 * sy, pulse=pulse)

    # Central glowing white-wireframe ghost pavilion aligned in the dark gorge
    ghost_pav_x, ghost_pav_y = px(980, z3), py(618, z3)
    draw_jiehua_pavilion(frame, ghost_pav_x, ghost_pav_y, 178 * sx, 195 * sy, 2, white_hi, white_mid, (10, 12, 16), glow=True)

    # Countable 74 Tombstone hollow node markers arrayed cleanly across the central canyon chasm (0% fog masking!)
    tomb_pts: List[Tuple[int, int]] = []
    for ti in range(74):
        col_i = ti % 6
        row_i = ti // 6
        tx = px(1015 + col_i * 34 + (row_i % 2) * 14, z3)
        ty = py(455 + row_i * 42, z3)
        if 40 * sy < ty < H - 40 * sy:
            sz = max(3, int(4.5 * sx))
            cv2.rectangle(frame, (int(tx - sz), int(ty - sz)), (int(tx + sz), int(ty + sz)), (225, 234, 248), 1, cv2.LINE_AA)
            tomb_pts.append((int(tx), int(ty)))

    # --- PLANE 4 (Z = 1.9): Warm golden-ochre Jiehua timber halls + foreground crags + grounded arched bridge ---
    z4 = 1.9
    left_crag = [
        (px(475, z4), py(590, z4)), (px(945, z4), py(615, z4)), (px(1015, z4), py(1080, z4)),
        (px(540, z4), py(1080, z4)), (px(445, z4), py(780, z4)),
    ]
    draw_crag_mass(frame, left_crag, 10, 8, (15, 13, 18), crimson, gold_rim, cards, 51, mount_stride=2, audit=audit, anchor_out=card_anchors)

    front_right_crag = [
        (px(1030, z4), py(825, z4)), (px(1510, z4), py(805, z4)), (px(1555, z4), py(1080, z4)),
        (px(995, z4), py(1080, z4)),
    ]
    draw_crag_mass(frame, front_right_crag, 6, 7, (15, 13, 18), crimson, gold_rim, cards, 67, mount_stride=2, audit=audit, anchor_out=card_anchors)

    # Grand left golden-ochre two-story jiehua hall + courtyard gate
    draw_jiehua_pavilion(frame, px(690, z4), py(620, z4), 265 * sx, 225 * sy, 2, ochre_hi, ochre_mid, ochre_fill, glow=False)
    draw_jiehua_pavilion(frame, px(865, z4), py(715, z4), 145 * sx, 118 * sy, 1, ochre_hi, ochre_mid, ochre_fill, glow=False)

    # Foreground-right golden-ochre two-story pavilion
    draw_jiehua_pavilion(frame, px(1275, z4), py(850, z4), 228 * sx, 220 * sy, 2, ochre_hi, ochre_mid, ochre_fill, glow=False)

    # Grounded arched timber bridge spanning the gorge from left courtyard gate to right pavilion
    draw_jiehua_bridge(frame, px(895, z4), py(755, z4), px(1140, z4), py(820, z4), 48 * sy, ochre_hi, ochre_mid, ochre_fill)

    # --- PLANE 5 (Z = 1.5): Taut white provenance chords linking hollow portals & ghost pavilion to witnessed cards & tombstones ---
    chord_pairs = [
        (portal1_verts[1], (int(px(1240, z2)), int(py(390, z2)))),
        (portal1_verts[2], (int(px(1295, z3)), int(py(520, z3)))),
        ((int(ghost_pav_x + 48 * sx), int(ghost_pav_y - 95 * sy)), portal2_verts[0]),
        ((int(ghost_pav_x + 52 * sx), int(ghost_pav_y - 38 * sy)), portal2_verts[3]),
        ((int(ghost_pav_x - 32 * sx), int(ghost_pav_y - 24 * sy)), (int(px(820, z4)), int(py(650, z4)))),
        ((int(ghost_pav_x + 15 * sx), int(ghost_pav_y + 10 * sy)), (int(px(1180, z4)), int(py(720, z4)))),
        (portal2_verts[3], (int(px(905, z4)), int(py(745, z4)))),
    ]
    # Also wire portals straight into real embedded witnessed SignCards and tombstone ledger nodes!
    if card_anchors:
        for k in range(6):
            ca = card_anchors[(k * max(1, len(card_anchors) // 6)) % len(card_anchors)]
            src_pt = portal1_verts[k % 4] if k % 2 == 0 else portal2_verts[k % 4]
            chord_pairs.append((src_pt, ca))
    if tomb_pts:
        for k in range(5):
            tp = tomb_pts[(k * max(1, len(tomb_pts) // 5)) % len(tomb_pts)]
            chord_pairs.append(((int(ghost_pav_x), int(ghost_pav_y - 60 * sy)), tp))

    for ci, (p0, p1) in enumerate(chord_pairs):
        draw_vibrating_chord(frame, p0, p1, t_norm, ci)

    # --- PLANE 6 (Z = 1.0): Gnarled foreground cliff pines with maximum 1/Z parallax ---
    z6 = 1.0
    pine_trunk = (95, 132, 165)
    pine_needle = (140, 194, 228)
    draw_cliff_pine(frame, px(510, z6), py(680, z6), 1.35 * sx, -1, pine_trunk, pine_needle, seed=101)
    draw_cliff_pine(frame, px(1490, z6), py(960, z6), 1.50 * sx, 1, pine_trunk, pine_needle, seed=202)
    draw_cliff_pine(frame, px(1675, z2), py(335, z2), 0.95 * sx, 1, pine_trunk, pine_needle, seed=303)

    # Subtle obsidian vignette on far left margin for clean editorial HUD legibility (never touches tombstones!)
    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    dr = ImageDraw.Draw(pil)
    f_lg = load_font(max(13, int(20 * sy)))
    f_sm = load_font(max(11, int(15 * sy)))
    top_x, top_y = int(38 * sx), int(38 * sy)
    dr.text((top_x, top_y), "ARCHIVAL VOID SANCTUARY // LIUBAI LACUNA STRATA", font=f_lg, fill=(235, 238, 244))
    dr.text((top_x, top_y + int(28 * sy)), "SEAM: 0x6A6U // 7-PLANE JIEHUA MULTIPLANE TRACK", font=f_sm, fill=(200, 175, 138))
    dr.text((top_x, top_y + int(50 * sy)), "42 GHOST SIGNS · 74 TOMBSTONES · 100 VERIFIED PLATES (0% FOG MASKING)", font=f_sm, fill=(224, 230, 240))
    dr.text((top_x, top_y + int(72 * sy)), "2026-12-05 BROOKLYN BRIDGE MARCH · 0% UV MIRROR", font=f_sm, fill=(170, 178, 192))

    bot_y = H - int(96 * sy)
    dr.text((top_x, bot_y), "SCION-OP-05 // LIUBAI_LACUNA_SANCTUARY", font=f_sm, fill=(225, 230, 238))
    dr.text((top_x, bot_y + int(22 * sy)), f"PARALLAX TRACK: {t_norm * 100:05.1f}% · Z[1.0..6.0] · 1/Z MONOTONIC", font=f_sm, fill=(185, 162, 128))
    dr.text((top_x, bot_y + int(44 * sy)), "174 CONSERVED SLOTS: 100 SURVIVING + 74 HOLLOW TOMBSTONES", font=f_sm, fill=(175, 184, 198))

    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def synthesize_op05_audio(wav_path: Path, duration_sec: float):
    sr = 44100
    N = int(round(duration_sec * sr))
    t = np.arange(N, dtype=np.float32) / sr
    left = np.zeros(N, dtype=np.float32)
    right = np.zeros(N, dtype=np.float32)

    # Warm room-tone drone near ochre halls (fades down sharply at center when passing hollow lacuna portals!)
    lacuna_dip = 1.0 - 0.88 * np.exp(-((t - duration_sec * 0.50) ** 2) / (2.0 * (duration_sec * 0.14) ** 2))
    warm_tone = (
        0.11 * np.sin(2 * np.pi * 65.41 * t)
        + 0.06 * np.sin(2 * np.pi * 130.81 * t + 0.2 * np.sin(2 * np.pi * 0.4 * t))
        + 0.03 * np.sin(2 * np.pi * 196.00 * t)
    ) * lacuna_dip
    left += warm_tone
    right += warm_tone

    # Wooden temple-block (muyu) taps during warm ochre hall segments
    for k in range(int(duration_sec * 1.1)):
        ts_0 = 0.6 + k * 0.88
        if abs(ts_0 - duration_sec * 0.50) < duration_sec * 0.16:
            continue
        i0 = int(ts_0 * sr)
        dur = int(0.18 * sr)
        if i0 + dur < N:
            tp = np.arange(dur, dtype=np.float32) / sr
            muyu = 0.16 * np.exp(-tp * 26.0) * (np.sin(2 * np.pi * 420.0 * tp) + 0.45 * np.sin(2 * np.pi * 890.0 * tp))
            pan = 0.28 if ts_0 < duration_sec * 0.5 else 0.72
            left[i0:i0 + dur] += muyu * (1.0 - pan * 0.5)
            right[i0:i0 + dur] += muyu * (0.5 + pan * 0.5)

    # Plucked high-tension provenance wire harmonics inside the anechoic lacuna center!
    wire_freqs = [587.33, 783.99, 880.0, 1174.66, 1318.51, 1567.98]
    for k in range(12):
        ts_0 = duration_sec * 0.30 + k * (duration_sec * 0.035)
        i0 = int(ts_0 * sr)
        dur = int(1.6 * sr)
        if i0 + dur < N:
            tp = np.arange(dur, dtype=np.float32) / sr
            f = wire_freqs[k % len(wire_freqs)]
            pluck = 0.12 * np.exp(-tp * 2.8) * (np.sin(2 * np.pi * f * tp) + 0.30 * np.sin(2 * np.pi * f * 2.002 * tp))
            pan = 0.25 + 0.5 * ((k % 3) / 2.0)
            left[i0:i0 + dur] += pluck * (1.0 - pan * 0.4)
            right[i0:i0 + dur] += pluck * (0.6 + pan * 0.4)

    write_stereo_wav(wav_path, left, right, sr)


_G_DATA = None


def _init_worker():
    global _G_DATA
    _G_DATA = load_corpus_data()


def _render_worker(args):
    idx, total, W, H = args
    t_norm = idx / max(1.0, float(total - 1))
    audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    fr = render_op05_frame(W, H, t_norm, _G_DATA, audit=audit)
    return idx, fr, audit


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_corpus_data()

    # 1. 1920x1080 Hero Diagnostic Plate
    hero_audit = {"mounted": 0, "mirrored": 0, "inverted": 0}
    hero = render_op05_frame(1920, 1080, 0.50, data, audit=hero_audit)
    hero_path = OUT_DIR / "op05_hero.png"
    cv2.imwrite(str(hero_path), hero)
    cv2.imwrite(str(ARTIFACT_DIR / "op05_hero.png"), hero)
    print(f"[OP-05] Saved hero plate {hero_path} | audit={hero_audit}")

    # 2. 1280x720 30fps Cinema Short (16.0s = 480 frames)
    W, H, FPS, N_FRAMES = 1280, 720, 30, 480
    temp_vid = OUT_DIR / "_op05_silent.mp4"
    temp_wav = OUT_DIR / "_op05_proc.wav"
    final_mp4 = OUT_DIR / "op05_liubai_lacuna_sanctuary.mp4"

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
    synthesize_op05_audio(temp_wav, dur_sec)
    mux_video_and_audio(temp_vid, temp_wav, final_mp4, dur_sec, street_offset_sec=410.0, proc_vol=0.86, street_vol=0.26)
    print(f"[OP-05] Delivered {final_mp4} ({dur_sec:.1f}s) | total_mounted={tot_mounted} mirrored={tot_mirrored} inverted={tot_inverted}")


if __name__ == "__main__":
    main()
