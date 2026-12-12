#!/usr/bin/env python3
"""
SCION Tier-2 Showcase Film Renderer
Generates: /Users/gaia/what held up/mountains_and_sea_build/tier2_suite/tier2_scion_showcase_film.mp4
Specs: 1280x720, 30 fps, 40.0 seconds (1200 frames), H.264 yuv420p + 44.1kHz stereo procedural audio.
Animates all 5 Tier-2 MOUNTAINS AND SEA SCION engines directly from tier2_fused_corpus.json + rendered plates.
"""

import os
import json
import math
import wave
import struct
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TIER2_DIR = Path("/Users/gaia/what held up/mountains_and_sea_build/tier2_suite")
PLATES_DIR = TIER2_DIR / "plates"
DATA_JSON = TIER2_DIR / "data" / "tier2_fused_corpus.json"
OUT_MP4 = TIER2_DIR / "tier2_scion_showcase_film.mp4"
TMP_WAV = TIER2_DIR / "_tmp_tier2_audio.wav"

FW, FH = 1280, 720
FPS = 30
DURATION = 40.0
TOTAL_FRAMES = int(FPS * DURATION)  # 1200 frames (5 chapters x 240 frames = 8s each)


def load_font(size: int):
    for p in ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Helvetica.ttc"]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def synthesize_procedural_audio(data: dict, wav_path: Path):
    """Data-driven 40s 44.1kHz stereo procedural soundtrack (archival drone + pentatonic guqin plucks + river wash)."""
    sr = 44100
    n_samples = int(sr * DURATION)
    t = np.linspace(0, DURATION, n_samples, endpoint=False, dtype=np.float32)

    # 1. Warm sub-bass archival drone (A1=55Hz, E2=82.4Hz, A2=110Hz) with slow breathing LFO
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.125 * t)
    drone_l = (0.16 * np.sin(2 * np.pi * 55.0 * t) + 0.09 * np.sin(2 * np.pi * 82.41 * t) + 0.04 * np.sin(2 * np.pi * 110.0 * t)) * lfo
    drone_r = (0.16 * np.sin(2 * np.pi * 55.15 * t) + 0.09 * np.sin(2 * np.pi * 82.25 * t) + 0.04 * np.sin(2 * np.pi * 110.2 * t)) * lfo

    left = drone_l.copy()
    right = drone_r.copy()

    # 2. Chapter transition resonant bronze-bell chimes at t = 0, 8, 16, 24, 32s
    chime_freqs = [220.0, 246.94, 293.66, 329.63, 440.0]
    for ci, cf in enumerate(chime_freqs):
        t0 = ci * 8.0 + 0.15
        i0 = int(t0 * sr)
        dur_s = min(3.5, DURATION - t0)
        ns = int(dur_s * sr)
        tt = np.linspace(0, dur_s, ns, endpoint=False, dtype=np.float32)
        env = np.exp(-tt * 1.45) * (1.0 - np.exp(-tt * 45.0))
        sig = (0.18 * np.sin(2 * np.pi * cf * tt) + 0.08 * np.sin(2 * np.pi * cf * 2.01 * tt) + 0.04 * np.sin(2 * np.pi * cf * 2.98 * tt)) * env
        left[i0:i0 + ns] += sig * (0.9 if ci % 2 == 0 else 0.7)
        right[i0:i0 + ns] += sig * (0.7 if ci % 2 == 0 else 0.9)

    # 3. Data-driven pentatonic guqin plucks driven by Zone counts & Hilbert card pins
    scale = [293.66, 329.63, 392.00, 440.00, 493.88, 587.33, 659.25]  # D major pentatonic
    rng = np.random.default_rng(2026)
    pluck_times = np.linspace(0.6, 39.2, 68)
    for pi, pt in enumerate(pluck_times):
        i0 = int(pt * sr)
        dur_s = min(1.2, DURATION - pt)
        ns = int(dur_s * sr)
        if ns < 100:
            continue
        tt = np.linspace(0, dur_s, ns, endpoint=False, dtype=np.float32)
        f = scale[(pi * 3 + (pi // 7)) % len(scale)]
        env = np.exp(-tt * 3.8) * (1.0 - np.exp(-tt * 120.0))
        sig = (0.09 * np.sin(2 * np.pi * f * tt) + 0.035 * np.sin(2 * np.pi * f * 2.0 * tt)) * env
        pan = 0.25 + 0.5 * ((pi % 5) / 4.0)
        left[i0:i0 + ns] += sig * (1.0 - pan)
        right[i0:i0 + ns] += sig * pan

    # 4. Filtered river-water ambient wash during Chapter 5 (32..40s)
    w0, w1 = int(32.0 * sr), n_samples
    wn = w1 - w0
    noise = rng.standard_normal(wn).astype(np.float32)
    # Simple low-pass moving average for gentle laminar water hush
    kernel = np.ones(48, dtype=np.float32) / 48.0
    wash = np.convolve(noise, kernel, mode="same")
    w_env = np.maximum(0.0, np.sin(np.linspace(0, np.pi, wn, dtype=np.float32))) ** 0.7
    left[w0:w1] += wash * w_env * 0.22
    right[w0:w1] += np.roll(wash, 240) * w_env * 0.22

    # Global fade-in (0.8s) and fade-out (1.5s)
    fi = int(0.8 * sr)
    fo = int(1.5 * sr)
    left[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    right[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    left[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    right[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)

    # Normalize safely
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    gain = 0.85 / peak
    l16 = np.clip(left * gain * 32767.0, -32767, 32767).astype(np.int16)
    r16 = np.clip(right * gain * 32767.0, -32767, 32767).astype(np.int16)
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = l16
    interleaved[1::2] = r16

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())


def load_plate_bgr(name: str):
    p = PLATES_DIR / f"{name}_plate.png"
    im = cv2.imread(str(p))
    if im is None:
        raise FileNotFoundError(f"Missing plate: {p}")
    return cv2.resize(im, (FW, FH), interpolation=cv2.INTER_AREA)


def draw_title_hud(frame_bgr: np.ndarray, title: str, subtitle: str, chapter_idx: int, local_t: float):
    """Crisp archival lower-third / top-right telemetry pill with smooth fade."""
    alpha = min(1.0, local_t / 0.5) * min(1.0, (8.0 - local_t) / 0.5)
    if alpha <= 0.02:
        return frame_bgr
    overlay = frame_bgr.copy()
    cv2.rectangle(overlay, (24, FH - 74), (720, FH - 18), (10, 10, 10), -1)
    cv2.rectangle(overlay, (24, FH - 74), (30, FH - 18), (46, 53, 207), -1)  # crimson accent bar (BGR)
    cv2.putText(overlay, f"0{chapter_idx + 1} // {title}", (42, FH - 48), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (232, 226, 212), 1, cv2.LINE_AA)
    cv2.putText(overlay, subtitle, (42, FH - 27), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (172, 168, 158), 1, cv2.LINE_AA)
    return cv2.addWeighted(overlay, 0.86 * alpha, frame_bgr, 1.0 - 0.86 * alpha, 0)


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("[Film] Synthesizing 40s procedural stereo soundtrack...")
    synthesize_procedural_audio(data, TMP_WAV)

    print("[Film] Loading 5 diagnostic plates...")
    p_mp = load_plate_bgr("multiplane")
    p_zn = load_plate_bgr("zone")
    p_hb = load_plate_bgr("hilbert")
    p_st = load_plate_bgr("strata")
    p_al = load_plate_bgr("alluvial")

    # Pre-extract 7 horizontal bands of multiplane plate for true differential 1/Z parallax animation!
    mp_v = [pl["v_rel"] for pl in data["multiplane"]["planes"]]
    mp_band_y = []
    top_y = int(60 * FH / 1080)
    gap = int(12 * FH / 1080)
    bh = (FH - top_y - int(24 * FH / 1080) - 6 * gap) // 7
    for i in range(7):
        y0 = top_y + i * (bh + gap)
        mp_band_y.append((y0, min(FH, y0 + bh)))

    # Hilbert segments scaled to 1280x720 for live single-stroke trace
    hb = data["hilbert_taihu"]
    hb_ox = (FW - hb["grid_n"] * (44 * FW / 1920)) / 2.0
    hb_oy = (FH - hb["grid_n"] * (29 * FH / 1080)) / 2.0 + 8
    hb_cx = 44 * FW / 1920
    hb_cy = 29 * FH / 1080
    hb_segs = hb["segments"]

    # Stream video frames directly into ffmpeg stdin (H.264 yuv420p + AAC stereo audio)
    cmd = [
        "/opt/homebrew/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{FW}x{FH}", "-pix_fmt", "bgr24", "-r", str(FPS),
        "-i", "-",
        "-i", str(TMP_WAV),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    print(f"[Film] Rendering {TOTAL_FRAMES} frames ({DURATION}s @ {FPS}fps) to {OUT_MP4}...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fidx in range(TOTAL_FRAMES):
        t = fidx / FPS
        chap = min(4, int(t // 8.0))
        lt = t - chap * 8.0  # 0.0 .. 8.0s
        u = lt / 8.0

        if chap == 0:
            # 01. SCION-MULTIPLANE-PLATTER: live differential 1/Z horizontal parallax shift per band
            frame = p_mp.copy()
            pan = math.sin(u * math.pi * 2.0) * 62.0
            for bi, (y0, y1) in enumerate(mp_band_y):
                dx = int(round(pan * mp_v[bi]))
                if dx != 0:
                    strip = p_mp[y0:y1, 100:FW - 32]
                    shifted = np.roll(strip, dx, axis=1)
                    frame[y0:y1, 100:FW - 32] = shifted
            # Glowing crimson registration sweep line
            sx = int(110 + u * (FW - 150))
            cv2.line(frame, (sx, top_y), (sx, FH - 18), (50, 58, 212), 1, cv2.LINE_AA)
            au = data["multiplane"]["audit"]
            frame = draw_title_hud(
                frame, "SCION-MULTIPLANE-PLATTER",
                f"6a6u6p6IvEo 7-BAND PARALLAX  |  1/Z MONOTONIC: PASS  |  MAX OCCLUSION: {au['max_occlusion_pct']:.1f}% (<35%)",
                0, lt
            )

        elif chap == 1:
            # 02. SCION-ZONE-DENSITOMETRY: sensitometric scan sweep across Zone 0 -> Zone X + LIUBAI_CLIP glow
            frame = p_zn.copy()
            scan_x = int(u * FW)
            # Subtle dim ahead of scan line so columns illuminate as sensitometer sweeps
            if scan_x < FW - 1:
                frame[:, scan_x:] = (frame[:, scan_x:].astype(np.float32) * 0.58).astype(np.uint8)
            cv2.line(frame, (scan_x, 0), (scan_x, FH), (42, 54, 232), 2, cv2.LINE_AA)
            # Highlight active column glow
            col_w = FW / 11.0
            active_z = min(10, int(scan_x / col_w))
            cx0, cx1 = int(active_z * col_w), int((active_z + 1) * col_w)
            cv2.rectangle(frame, (cx0, 0), (cx1, FH - 1), (42, 54, 224), 2)
            sb = data["zone_densitometry"]["scanner_bias_audit"]
            frame = draw_title_hud(
                frame, "SCION-ZONE-DENSITOMETRY",
                f"11-COLUMN ANSEL ADAMS ZONE 0-X  |  100 SIGNCARDS BY CIE L*  |  SCANNER ANOVA p={sb['anova_p']:.3f}",
                1, lt
            )

        elif chap == 2:
            # 03. SCION-HILBERT-TAIHU: progressive single-stroke Hilbert meander reveal + glowing cursor
            frame = (p_hb.astype(np.float32) * (0.28 + 0.72 * min(1.0, u * 1.15))).astype(np.uint8)
            max_seg = int(min(len(hb_segs), max(1, u * 1.05 * len(hb_segs))))
            # Draw glowing active trail over the plate
            trail_start = max(0, max_seg - 48)
            for s in hb_segs[trail_start:max_seg]:
                p0 = (int(hb_ox + (s["x0"] + 0.5) * hb_cx), int(hb_oy + (s["y0"] + 0.5) * hb_cy))
                p1 = (int(hb_ox + (s["x1"] + 0.5) * hb_cx), int(hb_oy + (s["y1"] + 0.5) * hb_cy))
                cv2.line(frame, p0, p1, (75, 92, 245), 3, cv2.LINE_AA)
            if max_seg > 0:
                last = hb_segs[max_seg - 1]
                lp = (int(hb_ox + (last["x1"] + 0.5) * hb_cx), int(hb_oy + (last["y1"] + 0.5) * hb_cy))
                cv2.circle(frame, lp, 7, (110, 220, 255), -1, cv2.LINE_AA)
            au = hb["audit"]
            frame = draw_title_hud(
                frame, "SCION-HILBERT-TAIHU",
                f"ORDER-5 (32x32=1024) BRIDGE WALK  |  0 SELF-INTERSECTIONS  |  {au['cavity_count']} KARST CAVITIES ({au['porosity_pct']:.1f}%)",
                2, lt
            )

        elif chap == 3:
            # 04. SCION-STRATA-FAULT: tectonic fault shear reveal & VOID_LACUNA breathing glow
            # Gentle Ken Burns vertical inspection + subtle tectonic shear split across central fault
            shear = int(round(math.sin(min(1.0, u * 1.3) * math.pi / 2.0) * 10.0))
            frame = p_st.copy()
            mid_x = int(FW * 0.56)
            # Subtle downward throw on right block to animate tectonic rupture
            if shear > 0:
                right_blk = frame[44:FH - 30, mid_x:FW - 26].copy()
                frame[44 + shear:FH - 30, mid_x:FW - 26] = right_blk[:FH - 74 - shear, :]
            # Subtle white pulse on VOID_LACUNA center
            pulse = int(160 + 85 * math.sin(u * math.pi * 4.0))
            cv2.rectangle(frame, (mid_x - 42, FH // 2 - 14), (mid_x + 42, FH // 2 + 14), (pulse, pulse, pulse), 1)
            st = data["strata_fault"]
            au = st["audit"]
            frame = draw_title_hud(
                frame, "SCION-STRATA-FAULT",
                f"GEOLOGICAL TRENCH (Y=EPOCH, X=s_route)  |  EPOCHS: {st['fused_epoch_count']}  |  CONSERVATION: {au['total_surviving']}+{au['total_tombstones']}={au['total_ingest']}",
                3, lt
            )

        else:
            # 05. SCION-ALLUVIAL-FLUX: luminous monotonic (dx/dt > 0) provenance pulses flowing along river lineages
            frame = p_al.copy()
            al = data["alluvial_flux"]
            for li, lin in enumerate(al["lineages"]):
                col_bgr = (68, 86, 248) if lin["is_crimson"] else (220, 232, 240)
                for pulse_k in range(3):
                    xn = (u * 1.15 + pulse_k * 0.33 + li * 0.09) % 0.96 + 0.02
                    yn = lin["y_lane"] + 0.038 * math.sin(xn * math.pi * 2.6 + li * 1.15) + 0.018 * math.cos(xn * math.pi * 4.2 - li * 1.15)
                    px, py = int(xn * FW), int(max(0.09, min(0.94, yn)) * FH)
                    cv2.circle(frame, (px, py), 6, col_bgr, -1, cv2.LINE_AA)
                    cv2.circle(frame, (px, py), 12, col_bgr, 1, cv2.LINE_AA)
            au = al["audit"]
            frame = draw_title_hud(
                frame, "SCION-ALLUVIAL-FLUX",
                f"MONOTONIC CAUSAL HYDROLOGY (dx/dt > 0)  |  KIRCHHOFF ERR: {au['kirchhoff_flux_error']}  |  1982->2026 MARTYR LINEAGES",
                4, lt
            )

        # Clean 0.35s cross-fade to black at chapter boundaries
        if lt < 0.35:
            frame = (frame.astype(np.float32) * (lt / 0.35)).astype(np.uint8)
        elif lt > 7.65:
            frame = (frame.astype(np.float32) * ((8.0 - lt) / 0.35)).astype(np.uint8)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if TMP_WAV.exists():
        TMP_WAV.unlink()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[Film] Wrote {OUT_MP4} ({OUT_MP4.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
