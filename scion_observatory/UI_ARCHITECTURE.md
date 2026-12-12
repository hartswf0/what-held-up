# Interactive SCION Observatory — UI & Visual Systems Architecture

**Owner:** `@ui-ux-architect`  
**Implementer:** `@ui-builder` (`/Users/gaia/what held up/scion_observatory/`)  
**Verifier:** `@ui-verifier`  
**Status:** Implementation-Ready Specification (v1.0)

---

## 1. Critique of Current Fragmented UIs

Our workspace currently scatters the *What Held Up* counter-archive across three disconnected HTML applications. Each solves a narrow slice while creating severe analytical friction:

| Existing App | Rendering Engine & Data Coupling | Concrete Friction Points |
| :--- | :--- | :--- |
| `archive/index.html` (Chapter 01 Counter-Archive) | HTML/Tailwind card grid + embedded single-run `DATA` blob (Dec 2026 Jacky Cai only). | Isolated to one corridor (`100` signs); no tombstones or conservation accounting (`74` lacunae invisible); no SCION analytical lenses; no *tuopian* rubbing view; single-video player only. |
| `mountains_and_sea_build/index.html` (Tier-1 4-Engine Suite) | Single `<canvas id="stageCanvas">` + embedded `STATE` blob (Dec 2026 only). | Renders to bitmap `<canvas>` (blurry on zoom, requires separate SVG generator); no search or faceted filtering; inspector is a floating bottom-right overlay with no rubbing toggle, no frosted locator, and no YouTube timestamp jump; external link to Shan Shui scroll breaks context. |
| `mountains_and_sea_build/tier2_suite/index.html` (Tier-2 5-Engine Suite) | Native `<svg id="stage-svg">` + `tier2_fused_corpus.js` + manual `+ FUSE` file picker. | Disconnected from Tier-1 lenses (cannot jump from a Strata Fault sign into Stele Matrix or Mnemosyne Homography); no global Farocki Broadcast Filter; no cross-epoch search/filter; no shared Brooklyn Bridge `s_route_0_1` spine scrubber; no Cinema Screening Room. |

**Six Structural Deficits Solved by the Unified Observatory:**
1. **Isolated Corridors:** Users cannot compare the 2020 Floyd, 2021 #StopAsianHate, 2023 Gaza, 2023 Anti-Hate, Jan 2026 Anti-ICE, and Dec 2026 Jacky Cai marches in one unified corpus or toggle between single-epoch and `ALL CORRIDORS FUSED`.
2. **No Cross-Lens Linked Brushing:** Filtering by `Handmade Punctum`, `Bilingual / ZH`, or `s_route_0_1` in one engine resets when switching views.
3. **Inconsistent Rendering & Export:** Tier-1 uses `<canvas>` while Tier-2 uses `<svg>`. The unified Observatory standardizes **all 9 SCION lenses on native `<svg>` DOM** with direct lossless `XMLSerializer` export.
4. **No Shared Spatial Spine:** Multiple marches traverse the exact same Brooklyn Bridge corridor (`s_route_0_1`: `0.0 Cadman Plaza ↔ 1.0 Foley Square / City Hall`), yet there is no global spatial scrubber to highlight co-located signs across six years.
5. **Fragmented Forensic Inspection:** SignCard WebP, Han/Song *tuopian* rubbing, Gaussian-frosted crowd locator, SIFT cross-camera twin, and YouTube timestamp link are never unified in one inspector drawer.
6. **Scattered Cinema Works:** Eight rendered SCION and essay films (`OP-05`, `OP-06`, `OP-07`, `Shenyuan`, `Tier-2 Showcase`, and per-corridor essay cuts) have no synchronized Screening Room.

---

## 2. Visual System & Dual Aesthetic Rules

The Observatory pairs **Obsidian Archival Chrome** (framing the workspace like a darkroom light-table) with a **Dual-Surface Canvas** honoring `MOUNTAINS AND SEA` epigraphy: warm **Xuan Paper** (`#F4F1EA`) for cartographic/typographic/comparative plates and **Lithic Rubbing Stone** (`#0A0B0D` / `#000000`) for high-contrast *tuopian* rubbings and densitometry.

### 2.1 Color Tokens (`styles.css` `:root`)
```css
:root {
  /* Obsidian Archival Chrome */
  --chrome-bg: #121417;
  --chrome-panel: #181B20;
  --chrome-elevated: #20242B;
  --chrome-border: #2C313A;
  --chrome-ink: #E8E2D4;
  --chrome-muted: #8B95A5;

  /* Dual SVG Canvas Surfaces */
  --xuan-paper: #F4F1EA;
  --xuan-ink: #1C1917;
  --xuan-grid: #D8D1C2;
  --stone-black: #000000;
  --stone-surface: #0A0B0D;
  --stone-ink: #EFECE6;
  --stone-grid: #262930;

  /* Semantic Epigraphic Accents */
  --cinnabar: #B22222;          /* Primary vermilion erasure seal & Farocki seam */
  --cinnabar-bright: #DC382C;   /* Active hover, SIFT keypoint rays, seal strokes */
  --ochre: #C9A66B;             /* Handmade cardboard / punctum highlight */
  --jade: #3E8E68;              /* Conservation PASS & verified survivor badge */
  --cobalt: #4A7C9B;            /* Bilingual / Chinese script accent */
}
```

### 2.2 Surface Assignment & Canvas Toggle
- **Default Surface per Lens:**
  - **Xuan Paper (`#F4F1EA`) default:** `Luopan 64-Hexagram`, `Bisheng Galley Proof`, `Strata Fault`, `Alluvial Flux`, `Mnemosyne Homography`.
  - **Lithic Stone (`#000000` / `#0A0B0D`) default:** `Stele Erasure Matrix` (strictly `#000000` per `SCION-STELE-MATRIX.md`), `Multiplane Platter`, `Zone Densitometry`, `Hilbert Taihu`.
- **User Override:** Top bar includes a `Xuan / Stone` canvas toggle (`T`) allowing instant dark/light inspection on non-Stele lenses; `Stele Erasure Matrix` locks `#000000` stone ground to preserve 1-bit *tuopian* rubbing contrast.
- **Cinnabar Discipline:** `#B22222` / `#DC382C` is reserved strictly for (a) Farocki Broadcast-Filter erasure seals, (b) Tombstone lacuna geometries, (c) verified SIFT homography rays, and (d) active selection frames. Never use red for decorative chrome.

### 2.3 Typography
- **Display & Bilingual EN/ZH:** `"Songti SC", "PingFang SC", "Noto Serif SC", Georgia, serif`
- **Telemetry, Coordinates & Conservation Counters:** `ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace`
- **Legibility Floor:** Minimum `11px` UI telemetry, minimum `10px` SVG axis labels, WCAG AA contrast (`>= 4.5:1`) on both Obsidian chrome and Xuan paper.

---

## 3. Unified Observatory Information Architecture

Target viewport: `1440×900` desktop (zero page scroll; internal scroll only in Left Rail, Right Inspector Drawer, and Cinema playlist).

```text
+---------------------------------------------------------------------------------------------------+
| TOP BAR (52px)                                                                                    |
| [山海] SCION OBSERVATORY | [ALL CORRIDORS FUSED] [2020] [2021] [2023G] [2023A] [2026I] [2026J]     |
|                          | CONSERVATION: 327 + 161 == 488 (100% PASS) | [FILTER F] [T] [EXPORT SVG]|
+------------------+------------------------------------------------------------+-------------------+
| LEFT RAIL (224px)| GLOBAL FAROCKI SEAM BAR (44px)                             | RIGHT INSPECTOR   |
|                  | [/ Search EN/ZH...] [Handmade] [ZH/Bi] [Pairs] [Survivor]  | DRAWER (360px)    |
| TIER 1           | [Ghost] [Tombstone v] | Bridge Spine s:[0.00 ==== 1.00]    | (Collapsible;     |
| 1. Mnemosyne     +------------------------------------------------------------+  opens on click)  |
| 2. Luopan 64     |                                                            |                   |
| 3. Stele Matrix  |                                                            | [Card | Rubbing | |
| 4. Bisheng Galley|               NATIVE VECTOR <svg id="stage-svg">           |  Locator]         |
|                  |                 (or Cinema <video> Stage)                  |                   |
| TIER 2           |                                                            | Verbatim EN/ZH    |
| 5. Strata Fault  |   Pan/Zoom HUD [- 100% + Reset]   Lens Sub-Controls        | Paleography       |
| 6. Alluvial Flux |                                                            | Zone L* + Hexagram|
| 7. Multiplane    |                                                            | SIFT Twin [Jump]  |
| 8. Zone Densit.  |                                                            | Farocki Ratio     |
| 9. Hilbert Taihu |                                                            | YouTube Link ->   |
|                  |                                                            |                   |
| CINEMA           |                                                            |                   |
| 0. Screening Rm  |                                                            |                   |
+------------------+------------------------------------------------------------+-------------------+
| STATUS FOOTER (28px): Active Lens Telemetry · Filtered Count · Sealed+Surviving==Total · Keys HUD |
+---------------------------------------------------------------------------------------------------+
```

### 3.1 Top Bar — Corridor & Epoch Selector + Conservation Heartbeat
- **Corridor Pills:** Dynamically generated from `OBSERVATORY_DATA.runs`:
  - `ALL CORRIDORS FUSED` (default on comparative lenses `Strata Fault` & `Alluvial Flux`, selectable everywhere).
  - Individual run pills with short epoch label + sign count (e.g., `2020 Floyd`, `2021 #StopAsianHate`, `2023 Gaza`, `2023 Anti-Hate`, `Jan 2026 ICE`, `Dec 2026 Jacky`). Runs not yet present on disk are omitted cleanly (zero dead buttons).
- **Live Conservation Counter Badge:**
  - Always visible: `CONSERVATION: {S} + {T} == {N} (100%)` with green jade dot (`#3E8E68`) if `S + T === N`, or flashing cinnabar `CONSERVATION_ERROR` if ever broken.
  - When **Broadcast Filter (`F`)** is ON, displays secondary readout: `SEALED GHOSTS: {G} ({pct}%) · SURVIVORS: {B}`.
- **Action Buttons:**
  - `BROADCAST FILTER [F]` (toggles global Farocki erasure overlay).
  - `XUAN / STONE [T]` (toggles canvas surface on compatible lenses).
  - `EXPORT <SVG>` (downloads lossless `<svg>` of current lens via `XMLSerializer`).

### 3.2 Left Rail — 9 Native `<svg>` SCION Lenses + Cinema Screening Room
Each item shows keyboard shortcut badge (`1`–`9`, `0`), lens title, and micro-descriptor.

| Key | Lens ID | Tier | Visual & Interactive Contract (Native `<svg>` Primitives Only) |
| :-: | :--- | :--- | :--- |
| `1` | `mnemosyne` | Tier 1 | **Mnemosyne Homography:** Cross-camera island layout grouping signs by `source_modality` (Citizen Walk, Stringer, Broadcast/Thumbnail). Draws crimson cubic Bézier SIFT/RANSAC keypoint rays between `pairs` (solid `#DC382C` for `CONFIRMED_PHYSICAL_INSTANCE`, dashed `#C9A66B` for `CONFIRMED_PRINTED_TEMPLATE`). Clicking a ray or plate inspects the pair. |
| `2` | `luopan` | Tier 1 | **Luopan 64-Hexagram:** Radial geomagnetic compass dial with 64 angular sectors (`hex_index_0_63`), 24 vernier rings, and 6 concentric bit rings (`b0..b5`). Places SignCards radially with strict non-overlapping bounding boxes (zero OBB overlap); empty/forbidden hexagrams render as hollow dashed sectors. |
| `3` | `stele` | Tier 1 | **Stele Erasure Matrix:** Pure `#000000` rubbing plane with bijective 1:1 grid (`row * cols + col == slot_index`). Surviving cells show crisp *tuopian* rubbing thumbnails (`rubbing_path`); tombstones render 5 distinct vermilion (`#B22222`) epigraphic seal geometries (Section 3.5). Clicking ANY cell (surviving or tombstone) opens the Inspector. |
| `4` | `bisheng` | Tier 1 | **Bisheng Galley Proof:** Locked movable-type wooden/iron chase. Each sign is a lead-type slug scaled by `verbatim_text` length, displaying verbatim EN/ZH text and hollow `[?]` redacted-character boxes (`bisheng_slug.occluded_span_count`). Includes a lens sub-control: `Mirror Typechase` (`scaleX(-1)`). |
| `5` | `strata` | Tier 2 | **Strata Fault (Multi-Epoch):** Horizontal geological trench stacking active epochs vertically (2020 → 2026) along the shared `x = s_route_0_1` Brooklyn Bridge spine (`0.0 Cadman` → `1.0 Foley Sq`). Fault lines connect recurring slogans/citations across years; toggles for *cunfa* rock-stroke contours and fault vectors. |
| `6` | `alluvial` | Tier 2 | **Alluvial Flux (Citation Rivers):** Monotonic left-to-right Sankey/alluvial ribbons tracing recurring slogan families (`Justice`, `Stop Asian Hate`, `Solidarity / Lives Matter`, `Safety / Policy`, `Historical Citations`) across epochs and into Broadcast vs Ghost sinks. |
| `7` | `multiplane` | Tier 2 | **Multiplane Platter:** Live scrubbable composite preview bar + 7 exploded orthographic `1/Z` depth platters (`PLANE_0` foreground occlusion through `PLANE_6` distant ridge) with `u` parallax pan slider (`-14% .. +14%`) and per-plane Mute/Solo toggles. |
| `8` | `zone` | Tier 2 | **Zone Densitometry:** Ansel Adams Zone `0–X` vertical CIE `L*` columns (`zone_0_10`) stacked with SignCard plates, overlaid with Five-Ink class bands (`JIAO / NONG / ZHONG / DAN / QING`) and shadow/highlight clip telemetry. |
| `9` | `hilbert` | Tier 2 | **Hilbert Taihu:** Space-filling Hilbert curve folding walk time (`peak_sec`) into a Taihu scholar-rock silhouette; interactive time scrubber highlights active window and spatial density cavities. |
| `0` | `cinema` | Cinema | **Cinema Screening Room:** Dedicated `<video controls>` theater + synchronized film switcher listing all available rendered MP4s (`OP-05 Liubai`, `OP-06 San Yuan`, `OP-07 Gaoyuan`, `Shenyuan Film`, `Tier-2 Showcase`, and all per-corridor essay cuts) with metadata cards (duration, corridor, SCION operator thesis). |

### 3.3 Global Farocki Seam Controls (Cross-Lens Linked State)
Mounted directly above the SVG stage (`44px` height), synchronized across all 9 lenses:
1. **Farocki Broadcast-Filter Toggle (`F`):**
   - When **OFF**: All matching signs render at full legibility; tombstones show their class seals.
   - When **ON**: Every Ghost Sign (`is_ghost_sign === true`) receives a live **cinnabar vermilion erasure seal overlay** (`#B22222` translucent stamp + diagonal slash/seal frame, opacity dimmed to `0.28`), while Broadcast/Thumbnail Survivors remain unsealed and illuminated. This visually exposes the `89%–98%` algorithmic erasure gap in *every* lens.
2. **Faceted Search & Instant Filter Pills (`/`):**
   - Free-text search box filtering live across `verbatim_text`, `english_translation`, `card_id`, `source_channel`, `peircean_symbol`, and `substrate_material`.
   - Instant toggle pills (combinable with AND logic within facets):
     - `Handmade Punctum` (`paleography.is_handmade === true`)
     - `Bilingual / ZH` (`language_mode in ["zh", "bilingual"]`)
     - `Cross-Camera Pair` (`paired_card_ids.length > 0`)
     - `Broadcast Survivor` (`survived_to_broadcast_or_thumbnail === true`)
     - `Ghost Sign` (`is_ghost_sign === true`)
   - `Tombstone Class` dropdown (`ALL`, `CIVIL_CONTRACT_BIOMETRIC_QUARANTINE`, `BROADCAST_CHYRON_FRAMING_OVERLAY`, `CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN`, `PURE_FLAG_WITHOUT_TEXT`, `OCCLUDED_OR_MOTION_BLUR_TOMBSTONE`).
   - Clear-all `Reset Filters` button when any filter is active.
3. **Same-Place Bridge Spine Scrubber (`s_route_0_1`):**
   - Dual-bound or center+width slider spanning `0.00` (`Cadman Plaza / Brooklyn`) → `0.50` (`Mid-Span`) → `1.00` (`Foley Sq / City Hall`) with landmark ticks (`0.00 Cadman`, `0.25 BK Tower`, `0.50 Mid-Span`, `0.75 MH Tower`, `1.00 Foley Sq`) and an `Active` toggle.
   - When enabled, highlights all signs within `[s_min, s_max]` across all selected epochs (dimming out-of-range signs to `0.15` opacity), enabling direct 6-year same-place comparison.

### 3.4 Right Drawer — Forensic SignCard Inspector (`360px`)
Opens automatically when clicking any SVG node (SignCard, hexagram plate, stele cell, galley slug, strata block, alluvial node, or tombstone). Dismissible via `×` button or `Esc`.

**A. Surviving SignCard View:**
1. **Header:** `card_id` + Run Badge (`2021 #StopAsianHate`) + Status Pill (`GHOST SIGN` in cinnabar vs `BROADCAST SURVIVOR` in jade) + Close (`×`).
2. **Tri-Mode Visual Plate Viewer:**
   - Segmented switcher: `[Rectified Card]` | `[Tuopian Rubbing (R)]` | `[Frosted Locator]`
   - Renders `card_path`, `rubbing_path` (with fallback notice if missing), or `locator_path` (Gaussian-frosted crowd context with zero bystander face leaks).
   - Micro-caption below image: `{card_w}×{card_h}px · tilt {tilt_deg}° · SAM IoU {sam_iou} · excised faces: {excised_bystander_faces} · residual faces: 0`.
3. **Verbatim Transcription & Paleography:**
   - Monospace/Serif verbatim block (`verbatim_text`) with cinnabar left rule.
   - English translation (`english_translation`, shown when distinct from verbatim).
   - Metadata key-value grid: `Substrate`, `Language Mode`, `Barthes Register`, `Artifact Kind`, `Peircean Symbol`.
4. **Sensitometry, Luopan & Spatial Coordinates:**
   - Zone `0–X` pill + `L*` median + Five-Ink class (`DAN / ZHONG / NONG / JIAO / QING`).
   - 6-bit Luopan Hexagram: inline SVG 6-bar hexagram + `trigram_pair` + `binary_str` (`#hex_index`).
   - Bridge Spine `s_route_0_1` value + `multiplane_z_layer`.
5. **Cross-Camera SIFT Homography Twin (if paired):**
   - Card showing `pair_id`, classification badge (`PHYSICAL INSTANCE` vs `PRINTED TEMPLATE`), `subimage_inliers` SIFT+RANSAC count, twin thumbnail, concise `forensic_evidence`, and **`Jump to Twin →`** button (selects twin card and highlights pair).
6. **Farocki View-Asymmetry & Source Provenance:**
   - `source_channel` (`source_modality`), `source_views`, `view_asymmetry_ratio` (e.g., `232.9×` vs peak broadcast feed in run), `peak_sec` (`MM:SS`).
   - Direct external link button: **`Open YouTube @ MM:SS ↗`** (`https://www.youtube.com/watch?v=${video_id}&t=${Math.floor(peak_sec)}s`).

**B. Tombstone Lacuna View:**
- Inline SVG preview of its exact vermilion epigraphic seal geometry (Section 3.5).
- `card_id`, `slot_index`, `run_id`, `tombstone_class`, `video_id`, `peak_sec`, and epigraphic conservation note explaining why this slot is sealed rather than silently deleted.

### 3.5 Five Epigraphic Tombstone Seal Geometries (Stele Matrix & Inspector)
Every tombstone class uses a distinct, recognizable vector primitive in `#B22222` / `#DC382C` on `#000000` stone:
1. `CIVIL_CONTRACT_BIOMETRIC_QUARANTINE`: **Solid cinnabar square + inner white cross-hair hollow** (ethical biometric shield).
2. `BROADCAST_CHYRON_FRAMING_OVERLAY`: **Hollow cinnabar rectangle + horizontal lower-third bar** (TV chyron frame).
3. `CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN`: **Cinnabar octagon / diamond outline** (street/bridge signage).
4. `PURE_FLAG_WITHOUT_TEXT`: **Diagonal split triangle-fill square** (pennant/flag).
5. `OCCLUDED_OR_MOTION_BLUR_TOMBSTONE`: **Hollow dashed cinnabar square + diagonal slash** (optical lacuna).

### 3.6 Direct Lossless `<svg>` Export & Keyboard Accessibility
- **Lossless `<svg>` Export:**
  - Serializes `#stage-svg` directly with `new XMLSerializer().serializeToString(svgEl)` (injecting `xmlns="http://www.w3.org/2000/svg"` and `xmlns:xlink="http://www.w3.org/1999/xlink"`), downloading as `scion_${activeLens}_${activeRunId}.svg`.
  - **Hard Invariant:** Output MUST contain genuine vector primitives (`<path>`, `<rect>`, `<line>`, `<circle>`, `<polygon>`, `<text>`) and ZERO `<canvas>` or rasterized full-stage `<image>` wrapper.
- **Keyboard Shortcuts (suppressed when typing inside `<input>`/`<select>`):**
  - `1`–`9`: Switch SCION lenses 1–9; `0`: Cinema Screening Room.
  - `F`: Toggle Farocki Broadcast Filter.
  - `T`: Toggle Xuan Paper / Obsidian Stone canvas.
  - `/`: Focus global search input.
  - `R`: Toggle Rectified Card ↔ *Tuopian* Rubbing when Inspector is open.
  - `Esc`: Close Inspector (first press) or clear active search/filters (second press).
  - `+` / `-` / `H`: Zoom in / Zoom out / Reset pan-zoom on SVG stage.
- **Accessibility:** All toolbar controls use native `<button>`/`<input>` with `aria-pressed`, `aria-label`, visible focus rings (`2px solid var(--cinnabar-bright)`), and `role="tabpanel"` for the SVG viewport.

---

## 4. Exact JSON Schema Contract (`scion_observatory/data/observatory_bundle.js`)

To guarantee zero-CORS execution over both `file://` and `http://localhost`, `build_observatory_bundle.py` outputs a single JS bundle assigning `window.OBSERVATORY_DATA`.

### 4.1 Auto-Discovery & Path Resolution Rules
`build_observatory_bundle.py` scans these canonical locations (ingesting every file that exists, gracefully skipping runs not yet generated):

| Run ID | Source JSON Path (relative to repo root) | Asset Base Prefix (from `scion_observatory/index.html`) |
| :--- | :--- | :--- |
| `dec_2026_jacky_cai` | `mountains_and_sea_build/data/scion_mountains_sea_v2.json` | Cards/Locators: `../` (paths already start with `archive/`); Rubbings: `../mountains_and_sea_build/` |
| `apr_2021_stop_asian_hate` | `runs/2021_0404_brooklyn_bridge/scion_v2.json` | `../runs/2021_0404_brooklyn_bridge/` |
| `jan_2026_foley_ice` | `runs/2026_01_foley_square_ice/scion_v2.json` | `../runs/2026_01_foley_square_ice/` |
| `jun_2020_floyd_bb` | `runs/2020_06_brooklyn_bridge_floyd/scion_v2.json` | `../runs/2020_06_brooklyn_bridge_floyd/` |
| `oct_2023_gaza_bb` | `runs/2023_brooklyn_bridge_gaza/scion_v2.json` | `../runs/2023_brooklyn_bridge_gaza/` |
| `oct_2023_antihate_bb` | `runs/2023_brooklyn_bridge_antihate/scion_v2.json` | `../runs/2023_brooklyn_bridge_antihate/` |

**Normalization & Hard Conservation Assertions (enforced in `build_observatory_bundle.py`):**
1. **Matrix Key Normalization:** Read `data.get("conservation_matrix") or data.get("conservation_matrix_174")`.
2. **Global Unique ID (`uid`):** `${run_id}::${card_id}` so card IDs never collide across corridors.
3. **Path Verification:** Every resolved `card_path`, `locator_path`, `rubbing_path`, and `film.src` MUST be checked with `os.path.exists()`. If an optional `rubbing_path` is absent, set `null` (never emit a broken path).
4. **Hard Conservation Assertion:** For every run, assert:
   ```python
   assert len(surviving) + len(tombstones) == contract["canonical_ingest_total"]
   assert len(surviving) == contract["surviving_verified_signs"]
   assert len(tombstones) == contract["tombstone_lacunae_total"]
   ```
   And globally: `sum(run.surviving) + sum(run.tombstones) == global_conservation.total_slots`.
5. **PII / Civil Contract Guard:** Never copy raw `frame_path` (unfrosted source frames) into `observatory_bundle.js`. Assert every surviving card has `residual_face_detections_on_card == 0`.

### 4.2 Exact `window.OBSERVATORY_DATA` Schema
```json
{
  "schema_version": "SCION-OBSERVATORY-BUNDLE-1.0",
  "generated_at": "2026-12-12T00:00:00Z",
  "global_conservation": {
    "runs_loaded": 3,
    "canonical_ingest_total": 488,
    "surviving_verified_signs": 327,
    "tombstone_lacunae_total": 161,
    "conservation_identity_holds": true,
    "ghost_signs_total": 266,
    "broadcast_survivors_total": 61,
    "overall_ghost_ratio_pct": 81.3
  },
  "route_landmarks": [
    { "s": 0.0,  "label": "Cadman Plaza (Brooklyn)" },
    { "s": 0.25, "label": "Brooklyn Tower" },
    { "s": 0.50, "label": "Brooklyn Bridge Mid-Span" },
    { "s": 0.75, "label": "Manhattan Tower" },
    { "s": 1.0,  "label": "Foley Square / City Hall" }
  ],
  "tombstone_legend": [
    { "id": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE", "short": "Biometric Quarantine", "glyph": "solid_crosshair" },
    { "id": "BROADCAST_CHYRON_FRAMING_OVERLAY",    "short": "Broadcast Chyron",     "glyph": "hollow_chyron" },
    { "id": "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN","short": "Civic Infrastructure","glyph": "diamond_outline" },
    { "id": "PURE_FLAG_WITHOUT_TEXT",              "short": "Pure Flag (No Text)",  "glyph": "split_pennant" },
    { "id": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",   "short": "Occluded / Blur",      "glyph": "dashed_slash" }
  ],
  "runs": [
    {
      "run_id": "dec_2026_jacky_cai",
      "short_label": "Dec 2026 Jacky",
      "title": "Dec 5, 2026 Brooklyn Bridge March for Jacky Liang",
      "exact_date": "2026-12-05",
      "epoch_year": 2026,
      "route": "Cadman Plaza (s=0.0) -> Brooklyn Bridge -> Foley Sq (s=1.0)",
      "is_bridge_corridor": true,
      "anchor_video_id": "6a6u6p6IvEo",
      "anchor_duration_sec": 1502,
      "peak_broadcast_views": 5931901,
      "conservation": {
        "canonical_ingest_total": 174,
        "surviving_verified_signs": 100,
        "tombstone_lacunae_total": 74,
        "conservation_identity_holds": true,
        "tombstone_breakdown": { "...": 0 }
      },
      "farocki_seam": {
        "ghost_signs": 69,
        "broadcast_survivors": 31,
        "ghost_ratio_pct": 89.4,
        "confirmed_pairs": 10
      }
    }
  ],
  "cards": [
    {
      "uid": "dec_2026_jacky_cai::SC_0090",
      "run_id": "dec_2026_jacky_cai",
      "epoch_year": 2026,
      "card_id": "SC_0090",
      "slot_index": 89,
      "video_id": "6a6u6p6IvEo",
      "is_thumbnail": false,
      "peak_sec": 1317.5,
      "duration_sec": 40.0,
      "card_path": "../archive/cards/SC_0090.webp",
      "locator_path": "../archive/locators/SC_0090_loc.webp",
      "rubbing_path": "../mountains_and_sea_build/rubbings/SC_0090_stele.webp",
      "card_w": 640,
      "card_h": 228,
      "tilt_deg": 0.65,
      "sam_iou": 0.98,
      "excised_bystander_faces": 0,
      "residual_face_detections_on_card": 0,
      "source_views": 25472,
      "source_modality": "citizen_walk_continuous",
      "source_channel": "树新风 (@nyflushing)",
      "view_asymmetry_ratio": 232.88,
      "survived_to_broadcast_or_thumbnail": true,
      "is_ghost_sign": false,
      "paired_card_uids": ["dec_2026_jacky_cai::SC_0009"],
      "slogan_family": "stop_asian_hate",
      "paleography": {
        "verbatim_text": "STOP ASIAN HATE",
        "english_translation": "STOP ASIAN HATE",
        "is_handmade": true,
        "language_mode": "en",
        "barthes_register": "punctum_handmade_grief",
        "artifact_kind": "protest_placard",
        "substrate_material": "foamcore_posterboard",
        "peircean_symbol": "..."
      },
      "sensitometry": {
        "l_star_median": 63.14,
        "dynamic_range_l": 52.16,
        "zone_0_10": 6,
        "five_ink_class": "DAN (淡墨 Pale)",
        "shadow_clip_ratio": 0.0004,
        "highlight_clip_ratio": 0.0
      },
      "luopan_hexagram": {
        "bits_b0_to_b5": [1, 0, 0, 0, 1, 1],
        "hex_index_0_63": 49,
        "binary_str": "110001",
        "trigram_pair": "☴☳ (Xùn over Zhèn)"
      },
      "bisheng_slug": {
        "occluded_span_count": 0,
        "estimated_redacted_chars": 0,
        "erased_from_feed_slug_void": false
      },
      "spatial_manifold": {
        "s_route_0_1": 0.877,
        "multiplane_z_layer": 2,
        "parallax_velocity_coeff": 0.4444
      },
      "historical_citations": []
    }
  ],
  "tombstones": [
    {
      "uid": "dec_2026_jacky_cai::SC_0001",
      "run_id": "dec_2026_jacky_cai",
      "card_id": "SC_0001",
      "slot_index": 0,
      "tombstone_class": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
      "video_id": "5NJQF91PVeI",
      "is_thumbnail": true,
      "peak_sec": 0.0,
      "verbatim_text": "[TOMBSTONE // OCCLUDED_OR_MOTION_BLUR_TOMBSTONE]"
    }
  ],
  "pairs": [
    {
      "pair_uid": "dec_2026_jacky_cai::PAIR_028",
      "run_id": "dec_2026_jacky_cai",
      "pair_id": "PAIR_028",
      "card_a_uid": "dec_2026_jacky_cai::SC_0090",
      "card_b_uid": "dec_2026_jacky_cai::SC_0009",
      "classification": "CONFIRMED_PHYSICAL_INSTANCE",
      "subimage_inliers": 6,
      "forensic_evidence": "..."
    }
  ],
  "films": [
    {
      "id": "op05_liubai",
      "title": "SCION OP-05 · Liubai Lacuna Sanctuary",
      "category": "SCION Operator Film",
      "run_id": "dec_2026_jacky_cai",
      "src": "../mountains_and_sea_build/films/tier1/op05_liubai_lacuna_sanctuary.mp4",
      "description": "Counter-archival tombstone geometry and negative-space dramaturgy."
    },
    {
      "id": "op06_sanyuan",
      "title": "SCION OP-06 · San Yuan Epoch Cadence",
      "category": "SCION Operator Film",
      "run_id": "ALL",
      "src": "../mountains_and_sea_build/films/tier1/op06_san_yuan_epoch_cadence.mp4",
      "description": "Continuous oblique handscroll cadence across Three Distances."
    },
    {
      "id": "op07_gaoyuan",
      "title": "SCION OP-07 · Gaoyuan Escarpment Mass",
      "category": "SCION Operator Film",
      "run_id": "dec_2026_jacky_cai",
      "src": "../mountains_and_sea_build/films/tier1/op07_gaoyuan_escarpment_mass.mp4",
      "description": "Northern Song vertical monolith escarpment and human-scale traversal."
    },
    {
      "id": "shenyuan_film",
      "title": "Mountains & Sea · Shenyuan Film",
      "category": "SCION Operator Film",
      "run_id": "dec_2026_jacky_cai",
      "src": "../archive/cuts/mountains_and_sea_shenyuan_film.mp4",
      "description": "Deep-distance counter-forensic montage."
    },
    {
      "id": "tier2_showcase",
      "title": "SCION Tier-2 Showcase (5 Vector Engines)",
      "category": "SCION Operator Film",
      "run_id": "ALL",
      "src": "../mountains_and_sea_build/tier2_suite/tier2_scion_showcase_film.mp4",
      "description": "Multiplane, Zone, Hilbert, Strata, and Alluvial vector reel."
    },
    {
      "id": "essay_dec_2026",
      "title": "What Held Up · Dec 2026 Jacky Liang Essay Cut",
      "category": "Protest Essay Film",
      "run_id": "dec_2026_jacky_cai",
      "src": "../archive/cuts/what_held_up_essay_film.mp4",
      "description": "Synchronized street-walk audio + operational SignCard masks."
    },
    {
      "id": "essay_apr_2021",
      "title": "Apr 4, 2021 #StopAsianHate Reverse Bridge Essay Cut",
      "category": "Protest Essay Film",
      "run_id": "apr_2021_stop_asian_hate",
      "src": "../runs/2021_0404_brooklyn_bridge/essay_cut_2021.mp4",
      "description": "Reverse-direction Brooklyn Bridge corridor essay assembly."
    },
    {
      "id": "essay_jan_2026_ice",
      "title": "Jan 2026 Foley Square Anti-ICE Essay Cut",
      "category": "Protest Essay Film",
      "run_id": "jan_2026_foley_ice",
      "src": "../runs/2026_01_foley_square_ice/essay_cut_ice_2026.mp4",
      "description": "Foley Square anti-ICE demonstration counter-archive cut."
    }
  ]
}
```
*(Auto-discover any additional `runs/*/essay_cut*.mp4` files and append them to `films` dynamically when Swarm A delivers new corridors.)*

---

## 5. Cross-Lens Linked State Contract (`app.js`)

All 9 SVG lenses and the Right Inspector read from a single reactive state object so switching lenses preserves full investigative context:

```js
const ObservatoryState = {
  activeRunId: "ALL",          // "ALL" or specific run.run_id
  activeLens: "stele",         // mnemosyne|luopan|stele|bisheng|strata|alluvial|multiplane|zone|hilbert|cinema
  canvasTone: "auto",          // "auto" | "xuan" | "stone"
  broadcastFilter: false,      // Global Farocki vermilion erasure seal toggle [F]
  searchQuery: "",             // Live EN/ZH substring query [/]
  facets: {
    handmade: false,
    bilingual: false,
    paired: false,
    survivor: false,
    ghost: false,
    tombstoneClass: "ALL"      // "ALL" or exact tombstone_class string
  },
  spineScrubber: {
    enabled: false,
    center: 0.5,               // 0.00 .. 1.00 along Brooklyn Bridge s_route_0_1
    window: 0.15               // +/- highlight band
  },
  viewport: { zoom: 1.0, panX: 0, panY: 0 },
  selectedItem: null,          // { kind: "card"|"tombstone", uid: string }
  inspectorMedia: "card",      // "card" | "rubbing" | "locator"
  lensOpts: {
    bishengMirror: false,
    multiplanePan: 0.0,
    multiplaneMuted: new Set(),
    multiplaneSolo: null,
    strataCunfa: true,
    strataFaults: true,
    hilbertTimeFrac: 0.5,
    activeFilmId: null
  }
};
```

**Filtering Semantics:**
- `getActiveCorpus()` returns `{ runs, cards, tombstones, pairs, conservation }` scoped to `activeRunId` (never mutating conservation totals).
- `matchesFilters(card)` evaluates `searchQuery`, `facets`, and `spineScrubber`. Non-matching cards are **dimmed (`opacity: 0.14`, pointer-events intact)** rather than deleted from spatial/matrix layouts so 1:1 epigraphic conservation never collapses.
- Calling `selectItem(kind, uid)` highlights the active node in the current SVG lens, opens the Right Inspector Drawer, and preserves selection when switching lenses.
