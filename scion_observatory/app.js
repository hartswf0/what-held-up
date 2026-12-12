/* ==========================================================================
   SCION OBSERVATORY — Unified Interactive Engine (app.js)
   9 Native <svg> SCION Lenses + Cinema Screening Room + Forensic Inspector
   Zero-CORS (reads window.OBSERVATORY_DATA from ./data/observatory_bundle.js)
   ========================================================================== */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const XLINK_NS = "http://www.w3.org/1999/xlink";

  const DATA = window.OBSERVATORY_DATA;
  if (!DATA) {
    document.body.innerHTML =
      '<div style="padding:40px;font-family:monospace;color:#DC382C;">ERROR: window.OBSERVATORY_DATA missing. Run python3 build_observatory_bundle.py first.</div>';
    return;
  }

  // Fast lookup indexes
  const RUN_BY_ID = new Map(DATA.runs.map((r) => [r.run_id, r]));
  const CARD_BY_UID = new Map(DATA.cards.map((c) => [c.uid, c]));
  const TOMB_BY_UID = new Map(DATA.tombstones.map((t) => [t.uid, t]));
  const TOMB_LEGEND_BY_ID = new Map(DATA.tombstone_legend.map((t) => [t.id, t]));
  const ASIAN_HATE_RUN_IDS = new Set(DATA.asian_hate_run_ids || ["apr_2021_stop_asian_hate", "dec_2026_jacky_cai"]);

  const LENS_META = {
    mnemosyne: { title: "Mnemosyne Homography", defaultSurface: "stone", viewBox: [1200, 760] },
    luopan: { title: "Luopan 64-Hexagram", defaultSurface: "stone", viewBox: [1200, 760] },
    stele: { title: "Stele Erasure Matrix", defaultSurface: "stele-black", viewBox: [1200, 760], lockStone: true },
    bisheng: { title: "Bisheng Galley Proof", defaultSurface: "xuan", viewBox: [1200, 760] },
    strata: { title: "Strata Fault", defaultSurface: "xuan", viewBox: [1200, 760] },
    alluvial: { title: "Alluvial Flux", defaultSurface: "xuan", viewBox: [1200, 760] },
    multiplane: { title: "Multiplane Platter", defaultSurface: "stone", viewBox: [1200, 760] },
    zone: { title: "Zone Densitometry", defaultSurface: "xuan", viewBox: [1200, 760] },
    hilbert: { title: "Hilbert Taihu", defaultSurface: "stone", viewBox: [1200, 760] },
    polar_chord: { title: "Polar Chord Astrolabe", defaultSurface: "xuan", viewBox: [1200, 760] },
    adjacency_mirror: { title: "Adjacency Mirror", defaultSurface: "stone", viewBox: [1200, 760] },
    jingluo_meridian: { title: "Jingluo Meridian", defaultSurface: "stone", viewBox: [1200, 760] },
    ortho_contour: { title: "Ortho Contour Map", defaultSurface: "xuan", viewBox: [1200, 760] },
    shanmian_fan: { title: "Shanmian Folding Fan", defaultSurface: "xuan", viewBox: [1200, 760] },
    weiqi_liberty: { title: "Weiqi Liberty Board", defaultSurface: "stone", viewBox: [1200, 760] },
    cinema: { title: "Cinema Screening Room", defaultSurface: "stone", viewBox: [1200, 760] },
  };

  function isMobileViewport() {
    return window.innerWidth <= 768;
  }

  function getStageDims() {
    const mobile = isMobileViewport();
    return mobile ? { W: 600, H: 760, mobile: true } : { W: 1200, H: 760, mobile: false };
  }

  const FAMILY_LABELS = {
    stop_asian_hate: "Stop Asian Hate",
    justice_memorial: "Justice & Memorial",
    abolish_ice_rights: "Anti-ICE & Sanctuary",
    solidarity_lives: "Solidarity & Unity",
    ceasefire_solidarity: "Ceasefire & Gaza",
    safety_policy: "Safety & Policy",
    historical_citation: "Historical Citations",
    civic_dissent: "Civic Dissent",
  };

  const FAMILY_COLORS = {
    stop_asian_hate: "#B22222",
    justice_memorial: "#C9A66B",
    abolish_ice_rights: "#4A7C9B",
    solidarity_lives: "#3E8E68",
    ceasefire_solidarity: "#5E7B52",
    safety_policy: "#7B618C",
    historical_citation: "#A46B39",
    civic_dissent: "#6E7684",
  };

  // Single reactive state (Section 5 of UI_ARCHITECTURE.md)
  const State = {
    scope: "all", // "all" | "asian_hate"
    activeRunId: "ALL",
    activeLens: "stele",
    stageMode: "diagram", // "diagram" | "cardwall"
    canvasTone: "auto", // "auto" | "xuan" | "stone"
    broadcastFilter: false,
    searchQuery: "",
    facets: {
      handmade: false,
      bilingual: false,
      paired: false,
      survivor: false,
      ghost: false,
      tombstoneClass: "ALL",
    },
    spineScrubber: {
      enabled: false,
      center: 0.5,
      window: 0.15,
    },
    viewport: { zoom: 1.0, panX: 0, panY: 0 },
    selectedItem: null, // { kind: "card"|"tombstone", uid: string }
    inspectorMedia: "card", // "card" | "rubbing" | "locator"
    lensOpts: {
      bishengMirror: false,
      multiplanePan: 0.0,
      multiplaneMuted: new Set(),
      multiplaneSolo: null,
      strataCunfa: true,
      strataFaults: true,
      hilbertTimeFrac: 0.5,
      hilbertWindow: 0.25,
      shanmianSpread: 140,
      weiqiMoveFrac: 1.0,
      activeFilmId: DATA.films.length ? DATA.films[0].id : null,
    },
  };

  // DOM references
  const dom = {
    btnScopeAll: document.getElementById("btn-scope-all"),
    btnScopeAsianHate: document.getElementById("btn-scope-asian-hate"),
    scopeCountAll: document.getElementById("scope-count-all"),
    scopeCountAh: document.getElementById("scope-count-ah"),
    corridorPills: document.getElementById("corridor-pills"),
    conservationBadge: document.getElementById("conservation-badge"),
    conservationText: document.getElementById("conservation-text"),
    mobileConsPill: document.getElementById("mobile-cons-pill"),
    farockiPill: document.getElementById("farocki-telemetry-pill"),
    btnBroadcastFilter: document.getElementById("btn-broadcast-filter"),
    btnCanvasTone: document.getElementById("btn-canvas-tone"),
    canvasToneLabel: document.getElementById("canvas-tone-label"),
    btnExportSvg: document.getElementById("btn-export-svg"),
    btnMobileFilters: document.getElementById("btn-mobile-filters"),
    mobileStageHeader: document.getElementById("mobile-stage-header"),
    btnModeDiagram: document.getElementById("btn-mode-diagram"),
    btnModeCardwall: document.getElementById("btn-mode-cardwall"),
    cardWallStage: document.getElementById("card-wall-stage"),
    cardWallMeta: document.getElementById("card-wall-meta"),
    cardWallGrid: document.getElementById("card-wall-grid"),
    mobileLensPills: Array.from(document.querySelectorAll(".m-lens-pill")),
    onboardingHint: document.getElementById("onboarding-hint"),
    btnDismissHint: document.getElementById("btn-dismiss-hint"),
    lensButtons: Array.from(document.querySelectorAll(".lens-btn")),
    railFilmCount: document.getElementById("rail-film-count"),
    seamBar: document.getElementById("seam-bar"),
    searchInput: document.getElementById("global-search"),
    facetPills: Array.from(document.querySelectorAll(".facet-pill[data-facet]")),
    tombstoneSelect: document.getElementById("tombstone-select"),
    btnResetFilters: document.getElementById("btn-reset-filters"),
    btnSpineToggle: document.getElementById("btn-spine-toggle"),
    spineSlider: document.getElementById("spine-slider"),
    spineReadout: document.getElementById("spine-readout"),
    svgStageWrap: document.getElementById("svg-stage-wrap"),
    stageSvg: document.getElementById("stage-svg"),
    lensSubcontrols: document.getElementById("lens-subcontrols"),
    zoomReadout: document.getElementById("zoom-readout"),
    btnZoomIn: document.getElementById("btn-zoom-in"),
    btnZoomOut: document.getElementById("btn-zoom-out"),
    btnZoomReset: document.getElementById("btn-zoom-reset"),
    tooltip: document.getElementById("stage-tooltip"),
    cinemaStage: document.getElementById("cinema-stage"),
    cinemaVideo: document.getElementById("cinema-video"),
    cinemaCategory: document.getElementById("cinema-category"),
    cinemaTitle: document.getElementById("cinema-title"),
    cinemaDesc: document.getElementById("cinema-desc"),
    cinemaStats: document.getElementById("cinema-stats"),
    cinemaList: document.getElementById("cinema-list"),
    cinemaPlaylistHeader: document.getElementById("cinema-playlist-header"),
    inspectorDrawer: document.getElementById("inspector-drawer"),
    inspectorEmpty: document.getElementById("inspector-empty"),
    inspectorContent: document.getElementById("inspector-content"),
    obsSteleBarcode: document.getElementById("obs-stele-barcode"),
    footerTelemetry: document.getElementById("footer-telemetry"),
  };

  // =========================================================================
  // SVG & FORMATTING UTILITIES
  // =========================================================================

  function svgEl(tag, attrs = {}, parent = null) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined) continue;
      if (k === "href") {
        el.setAttribute("href", String(v));
        el.setAttributeNS(XLINK_NS, "xlink:href", String(v));
      } else {
        el.setAttribute(k, String(v));
      }
    }
    if (parent) parent.appendChild(el);
    return el;
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function truncate(str, n = 36) {
    const s = String(str ?? "").replace(/\s+/g, " ").trim();
    return s.length > n ? s.slice(0, n - 1) + "…" : s;
  }

  function formatSec(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  function formatViews(v) {
    const n = Number(v) || 0;
    if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
    return String(n);
  }

  function getResolvedSurface() {
    const meta = LENS_META[State.activeLens];
    if (meta.lockStone) return "stele-black";
    if (State.canvasTone === "xuan") return "xuan";
    if (State.canvasTone === "stone") return "stone";
    return meta.defaultSurface;
  }

  function getPalette() {
    const surf = getResolvedSurface();
    const isLight = surf === "xuan";
    return {
      isLight,
      bg: surf === "stele-black" ? "#000000" : isLight ? "#F4F1EA" : "#080808",
      panel: isLight ? "#EAE4D7" : "#121417",
      ink: isLight ? "#1C1917" : "#E8E2D4",
      muted: isLight ? "#5C564E" : "#8B929E",
      grid: isLight ? "#D8D1C2" : "#242830",
      cinnabar: "#B22222",
      cinnabarBright: "#DC382C",
      ochre: "#C9A66B",
      jade: "#3E8E68",
      cobalt: "#4A7C9B",
    };
  }

  // =========================================================================
  // CORPUS SCOPING & LINKED FILTERING
  // =========================================================================

  function getActiveCorpus() {
    if (State.activeRunId === "ALL") {
      if (State.scope === "asian_hate") {
        const runs = DATA.runs.filter((r) => ASIAN_HATE_RUN_IDS.has(r.run_id));
        const cards = DATA.cards.filter((c) => ASIAN_HATE_RUN_IDS.has(c.run_id));
        const tombstones = DATA.tombstones.filter((t) => ASIAN_HATE_RUN_IDS.has(t.run_id));
        const pairs = DATA.pairs.filter((p) => ASIAN_HATE_RUN_IDS.has(p.run_id));
        const ahCons = DATA.asian_hate_conservation || {
          canonical_ingest_total: cards.length + tombstones.length,
          surviving_verified_signs: cards.length,
          tombstone_lacunae_total: tombstones.length,
          conservation_identity_holds: true,
          ghost_signs_total: cards.filter((c) => c.is_ghost_sign).length,
          broadcast_survivors_total: cards.filter((c) => c.survived_to_broadcast_or_thumbnail).length,
        };
        return { runs, cards, tombstones, pairs, conservation: ahCons };
      }
      return {
        runs: DATA.runs,
        cards: DATA.cards,
        tombstones: DATA.tombstones,
        pairs: DATA.pairs,
        conservation: DATA.global_conservation,
      };
    }
    const run = RUN_BY_ID.get(State.activeRunId);
    const cards = DATA.cards.filter((c) => c.run_id === State.activeRunId);
    const tombstones = DATA.tombstones.filter((t) => t.run_id === State.activeRunId);
    const pairs = DATA.pairs.filter((p) => p.run_id === State.activeRunId);
    return {
      runs: run ? [run] : [],
      cards,
      tombstones,
      pairs,
      conservation: run
        ? {
            canonical_ingest_total: run.conservation.canonical_ingest_total,
            surviving_verified_signs: run.conservation.surviving_verified_signs,
            tombstone_lacunae_total: run.conservation.tombstone_lacunae_total,
            conservation_identity_holds: run.conservation.conservation_identity_holds,
            ghost_signs_total: run.farocki_seam.ghost_signs,
            broadcast_survivors_total: run.farocki_seam.broadcast_survivors,
          }
        : DATA.global_conservation,
    };
  }

  function getScopedFilms() {
    if (State.scope === "asian_hate") {
      const ah = DATA.films.filter((f) => f.scope === "asian_hate" || ASIAN_HATE_RUN_IDS.has(f.run_id));
      return ah.length ? ah : DATA.films;
    }
    return DATA.films;
  }

  function hasAnyFilterActive() {
    const f = State.facets;
    return Boolean(
      State.searchQuery.trim() ||
        f.handmade ||
        f.bilingual ||
        f.paired ||
        f.survivor ||
        f.ghost ||
        f.tombstoneClass !== "ALL" ||
        State.spineScrubber.enabled
    );
  }

  function matchesCardFilters(card) {
    const q = State.searchQuery.trim().toLowerCase();
    if (q) {
      const hay = [
        card.card_id,
        card.source_channel,
        card.paleography.verbatim_text,
        card.paleography.english_translation,
        card.paleography.substrate_material,
        card.paleography.peircean_symbol,
        card.slogan_family,
      ]
        .join(" ")
        .toLowerCase();
      if (!hay.includes(q)) return false;
    }

    const f = State.facets;
    if (f.handmade && !card.paleography.is_handmade) return false;
    if (f.bilingual && !["zh", "bilingual", "es", "zh_en"].includes(String(card.paleography.language_mode).toLowerCase())) {
      return false;
    }
    if (f.paired && (!card.paired_card_uids || card.paired_card_uids.length === 0)) return false;
    if (f.survivor && !card.survived_to_broadcast_or_thumbnail) return false;
    if (f.ghost && !card.is_ghost_sign) return false;

    if (State.spineScrubber.enabled) {
      const s = Number(card.spatial_manifold.s_route_0_1 ?? 0.5);
      if (Math.abs(s - State.spineScrubber.center) > State.spineScrubber.window) return false;
    }
    return true;
  }

  function matchesTombstoneFilters(tomb) {
    if (State.facets.tombstoneClass !== "ALL" && tomb.tombstone_class !== State.facets.tombstoneClass) {
      return false;
    }
    const q = State.searchQuery.trim().toLowerCase();
    if (q) {
      const hay = `${tomb.card_id} ${tomb.tombstone_class} ${tomb.verbatim_text}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  }

  // =========================================================================
  // FIVE EPIGRAPHIC TOMBSTONE SEAL GEOMETRIES (Section 3.5)
  // =========================================================================

  function renderTombstoneSeal(parent, x, y, w, h, tombstoneClass, strokeColor = "#DC382C", fillColor = "#B22222") {
    const g = svgEl("g", { class: "tombstone-seal-glyph" }, parent);
    const pad = Math.max(1.5, Math.min(w, h) * 0.14);
    const ix = x + pad;
    const iy = y + pad;
    const iw = Math.max(4, w - pad * 2);
    const ih = Math.max(4, h - pad * 2);
    const cx = x + w / 2;
    const cy = y + h / 2;

    switch (tombstoneClass) {
      case "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE": {
        // 1. Solid cinnabar square + inner white cross-hair hollow
        svgEl("rect", { x: ix, y: iy, width: iw, height: ih, fill: fillColor, stroke: strokeColor, "stroke-width": 1.2 }, g);
        const r = Math.min(iw, ih) * 0.22;
        svgEl("circle", { cx, cy, r, fill: "none", stroke: "#F4F1EA", "stroke-width": 1.3 }, g);
        svgEl("line", { x1: cx - r * 1.5, y1: cy, x2: cx + r * 1.5, y2: cy, stroke: "#F4F1EA", "stroke-width": 1.1 }, g);
        svgEl("line", { x1: cx, y1: cy - r * 1.5, x2: cx, y2: cy + r * 1.5, stroke: "#F4F1EA", "stroke-width": 1.1 }, g);
        break;
      }
      case "BROADCAST_CHYRON_FRAMING_OVERLAY": {
        // 2. Hollow cinnabar rectangle + horizontal lower-third bar
        svgEl("rect", { x: ix, y: iy, width: iw, height: ih, fill: "none", stroke: strokeColor, "stroke-width": 1.3 }, g);
        svgEl("rect", { x: ix + 1, y: iy + ih * 0.65, width: Math.max(2, iw - 2), height: Math.max(2, ih * 0.28), fill: fillColor }, g);
        break;
      }
      case "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN": {
        // 3. Cinnabar diamond/octagon outline
        const pts = `${cx},${iy} ${ix + iw},${cy} ${cx},${iy + ih} ${ix},${cy}`;
        svgEl("polygon", { points: pts, fill: "rgba(178,34,34,0.16)", stroke: strokeColor, "stroke-width": 1.4 }, g);
        svgEl("circle", { cx, cy, r: Math.max(1.5, Math.min(iw, ih) * 0.12), fill: strokeColor }, g);
        break;
      }
      case "PURE_FLAG_WITHOUT_TEXT": {
        // 4. Diagonal split triangle-fill square (pennant/flag)
        svgEl("rect", { x: ix, y: iy, width: iw, height: ih, fill: "none", stroke: strokeColor, "stroke-width": 1.2 }, g);
        const tri = `${ix},${iy} ${ix + iw},${iy} ${ix},${iy + ih}`;
        svgEl("polygon", { points: tri, fill: fillColor }, g);
        break;
      }
      case "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE":
      default: {
        // 5. Hollow dashed cinnabar square + diagonal slash
        svgEl(
          "rect",
          {
            x: ix,
            y: iy,
            width: iw,
            height: ih,
            fill: "none",
            stroke: strokeColor,
            "stroke-width": 1.2,
            "stroke-dasharray": "3,2",
          },
          g
        );
        svgEl("line", { x1: ix, y1: iy + ih, x2: ix + iw, y2: iy, stroke: strokeColor, "stroke-width": 1.3 }, g);
        break;
      }
    }
    return g;
  }

  // Farocki Broadcast-Filter Vermilion Erasure Overlay for Ghost Signs
  function renderFarockiSealOverlay(parent, x, y, w, h) {
    const g = svgEl("g", { class: "farocki-seal-overlay", "pointer-events": "none" }, parent);
    svgEl("rect", { x, y, width: w, height: h, fill: "rgba(178, 34, 34, 0.42)", stroke: "#DC382C", "stroke-width": 1.2 }, g);
    svgEl("line", { x1: x + 2, y1: y + h - 2, x2: x + w - 2, y2: y + 2, stroke: "#DC382C", "stroke-width": 1.5 }, g);
    if (w >= 26 && h >= 18) {
      svgEl(
        "text",
        {
          x: x + w / 2,
          y: y + h / 2 + 3,
          "text-anchor": "middle",
          fill: "#FFF4F2",
          "font-family": "ui-monospace, monospace",
          "font-size": Math.min(9, Math.max(7, w * 0.16)),
          "font-weight": "700",
        },
        g
      ).textContent = "SEAL";
    }
    return g;
  }

  // =========================================================================
  // TOOLTIP & NODE BINDING
  // =========================================================================

  function showTooltip(evt, idLabel, text, sub = "") {
    const rect = dom.svgStageWrap.getBoundingClientRect();
    const lx = evt.clientX - rect.left + 14;
    const ly = evt.clientY - rect.top + 14;
    dom.tooltip.innerHTML = `<div class="tt-id">${escapeHtml(idLabel)}</div><div class="tt-text">${escapeHtml(
      truncate(text || "[No transcription]", 72)
    )}</div>${sub ? `<div class="tt-id" style="margin-top:3px;color:#8B95A5;">${escapeHtml(sub)}</div>` : ""}`;
    dom.tooltip.classList.remove("hidden");
    const tw = dom.tooltip.offsetWidth || 200;
    const th = dom.tooltip.offsetHeight || 60;
    dom.tooltip.style.left = `${Math.min(rect.width - tw - 10, Math.max(10, lx))}px`;
    dom.tooltip.style.top = `${Math.min(rect.height - th - 10, Math.max(10, ly))}px`;
  }

  function hideTooltip() {
    dom.tooltip.classList.add("hidden");
  }

  function bindCardInteraction(groupEl, card) {
    groupEl.classList.add("svg-node");
    if (State.selectedItem && State.selectedItem.kind === "card" && State.selectedItem.uid === card.uid) {
      groupEl.classList.add("selected");
    }
    groupEl.addEventListener("click", (e) => {
      e.stopPropagation();
      selectItem("card", card.uid);
    });
    groupEl.addEventListener("mousemove", (e) => {
      const run = RUN_BY_ID.get(card.run_id);
      const status = card.is_ghost_sign ? "GHOST (ERASED)" : "BROADCAST SURVIVOR";
      showTooltip(
        e,
        `${card.card_id} · ${run ? run.short_label : card.run_id}`,
        card.paleography.verbatim_text || card.paleography.english_translation,
        `${status} · Zone ${card.sensitometry.zone_0_10} · s=${card.spatial_manifold.s_route_0_1.toFixed(2)}`
      );
    });
    groupEl.addEventListener("mouseleave", hideTooltip);
  }

  function bindTombstoneInteraction(groupEl, tomb) {
    groupEl.classList.add("svg-node");
    if (State.selectedItem && State.selectedItem.kind === "tombstone" && State.selectedItem.uid === tomb.uid) {
      groupEl.classList.add("selected");
    }
    groupEl.addEventListener("click", (e) => {
      e.stopPropagation();
      selectItem("tombstone", tomb.uid);
    });
    groupEl.addEventListener("mousemove", (e) => {
      const leg = TOMB_LEGEND_BY_ID.get(tomb.tombstone_class);
      showTooltip(
        e,
        `${tomb.card_id} · SLOT #${tomb.slot_index}`,
        leg ? leg.short : tomb.tombstone_class,
        `TOMBSTONE LACUNA · t=${formatSec(tomb.peak_sec)}`
      );
    });
    groupEl.addEventListener("mouseleave", hideTooltip);
  }

  // =========================================================================
  // PAN / ZOOM ENGINE ON #stage-svg
  // =========================================================================

  function applyViewportTransform(rootG) {
    const { zoom, panX, panY } = State.viewport;
    rootG.setAttribute("transform", `translate(${panX.toFixed(1)}, ${panY.toFixed(1)}) scale(${zoom.toFixed(3)})`);
    dom.zoomReadout.textContent = `${Math.round(zoom * 100)}%`;
  }

  function resetViewport() {
    State.viewport.zoom = 1.0;
    State.viewport.panX = 0;
    State.viewport.panY = 0;
    const rootG = dom.stageSvg.querySelector("#viewport-root");
    if (rootG) applyViewportTransform(rootG);
  }

  function zoomBy(factor, anchorX = null, anchorY = null) {
    const { W, H } = getStageDims();
    const next = Math.min(4.5, Math.max(0.45, State.viewport.zoom * factor));
    const cx = anchorX !== null ? anchorX : W / 2;
    const cy = anchorY !== null ? anchorY : H / 2;
    const ratio = next / State.viewport.zoom;
    State.viewport.panX = cx - (cx - State.viewport.panX) * ratio;
    State.viewport.panY = cy - (cy - State.viewport.panY) * ratio;
    State.viewport.zoom = next;
    const rootG = dom.stageSvg.querySelector("#viewport-root");
    if (rootG) applyViewportTransform(rootG);
  }

  let isPanning = false;
  let panStart = { x: 0, y: 0, panX: 0, panY: 0 };

  dom.svgStageWrap.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    if (e.target.closest(".svg-node") || e.target.closest(".lens-subcontrols") || e.target.closest(".panzoom-hud")) return;
    isPanning = true;
    panStart = { x: e.clientX, y: e.clientY, panX: State.viewport.panX, panY: State.viewport.panY };
  });

  window.addEventListener("mousemove", (e) => {
    if (!isPanning) return;
    const { W, H } = getStageDims();
    const rect = dom.stageSvg.getBoundingClientRect();
    const scaleX = W / Math.max(1, rect.width);
    const scaleY = H / Math.max(1, rect.height);
    State.viewport.panX = panStart.panX + (e.clientX - panStart.x) * scaleX;
    State.viewport.panY = panStart.panY + (e.clientY - panStart.y) * scaleY;
    const rootG = dom.stageSvg.querySelector("#viewport-root");
    if (rootG) applyViewportTransform(rootG);
  });

  window.addEventListener("mouseup", () => {
    isPanning = false;
  });

  // 1-Finger Touch Drag-Pan + 2-Finger Pinch-Zoom on #svg-stage-wrap
  let touchMode = null; // "pan" | "pinch"
  let touchStart = { x: 0, y: 0, panX: 0, panY: 0, dist: 1, zoom: 1 };

  dom.svgStageWrap.addEventListener(
    "touchstart",
    (e) => {
      if (e.target.closest(".lens-subcontrols") || e.target.closest(".panzoom-hud")) return;
      if (e.touches.length === 1) {
        const t = e.touches[0];
        touchMode = "pan";
        touchStart = { x: t.clientX, y: t.clientY, panX: State.viewport.panX, panY: State.viewport.panY, dist: 1, zoom: State.viewport.zoom };
      } else if (e.touches.length === 2) {
        e.preventDefault();
        const [t1, t2] = [e.touches[0], e.touches[1]];
        const dist = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY) || 1;
        touchMode = "pinch";
        touchStart = {
          x: (t1.clientX + t2.clientX) / 2,
          y: (t1.clientY + t2.clientY) / 2,
          panX: State.viewport.panX,
          panY: State.viewport.panY,
          dist,
          zoom: State.viewport.zoom,
        };
      }
    },
    { passive: false }
  );

  dom.svgStageWrap.addEventListener(
    "touchmove",
    (e) => {
      if (!touchMode) return;
      const { W, H } = getStageDims();
      const rect = dom.stageSvg.getBoundingClientRect();
      const scaleX = W / Math.max(1, rect.width);
      const scaleY = H / Math.max(1, rect.height);

      if (touchMode === "pan" && e.touches.length === 1) {
        const t = e.touches[0];
        const dx = t.clientX - touchStart.x;
        const dy = t.clientY - touchStart.y;
        if (Math.hypot(dx, dy) > 4) {
          e.preventDefault();
          State.viewport.panX = touchStart.panX + dx * scaleX;
          State.viewport.panY = touchStart.panY + dy * scaleY;
          const rootG = dom.stageSvg.querySelector("#viewport-root");
          if (rootG) applyViewportTransform(rootG);
        }
      } else if (touchMode === "pinch" && e.touches.length === 2) {
        e.preventDefault();
        const [t1, t2] = [e.touches[0], e.touches[1]];
        const dist = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY) || 1;
        const factor = dist / touchStart.dist;
        const nextZoom = Math.min(4.5, Math.max(0.45, touchStart.zoom * factor));
        const midX = ((t1.clientX + t2.clientX) / 2 - rect.left) * scaleX;
        const midY = ((t1.clientY + t2.clientY) / 2 - rect.top) * scaleY;
        const ratio = nextZoom / touchStart.zoom;
        State.viewport.zoom = nextZoom;
        State.viewport.panX = midX - (midX - touchStart.panX) * ratio;
        State.viewport.panY = midY - (midY - touchStart.panY) * ratio;
        const rootG = dom.stageSvg.querySelector("#viewport-root");
        if (rootG) applyViewportTransform(rootG);
      }
    },
    { passive: false }
  );

  dom.svgStageWrap.addEventListener("touchend", () => {
    touchMode = null;
  });

  dom.svgStageWrap.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      zoomBy(e.deltaY < 0 ? 1.12 : 0.89);
    },
    { passive: false }
  );

  // =========================================================================
  // LENS 1: MNEMOSYNE HOMOGRAPHY (Cross-Camera Islands + SIFT Pair Rays)
  // =========================================================================

  function renderMnemosyne(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "MNEMOSYNE · SIFT Pairs" : "MNEMOSYNE HOMOGRAPHY · Cross-Camera SIFT Constellation";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? `${corpus.cards.length} signs · ${corpus.pairs.length} SIFT pairs · Tap any card/ray`
        : `${corpus.cards.length} surviving signs · ${corpus.pairs.length} verified SIFT+RANSAC pairs · Solid crimson = Physical Instance · Dashed ochre = Printed Template`;

    const islands = mobile
      ? [
          { id: "broadcast", title: "I · BROADCAST SURVIVORS", y: 66, h: 195, cards: [] },
          { id: "stringer", title: "II · STRINGER & STREET", y: 274, h: 215, cards: [] },
          { id: "citizen", title: "III · CITIZEN WALKS (GHOST)", y: 502, h: 240, cards: [] },
        ]
      : [
          { id: "broadcast", title: "ISLAND I · BROADCAST & THUMBNAIL SURVIVORS", y: 74, h: 175, cards: [] },
          { id: "stringer", title: "ISLAND II · INDEPENDENT STRINGER & STREET CUTS", y: 274, h: 205, cards: [] },
          { id: "citizen", title: "ISLAND III · LONG-TAIL CITIZEN WALKS (ERASED IN FEED)", y: 504, h: 224, cards: [] },
        ];

    for (const c of corpus.cards) {
      const mod = String(c.source_modality || "").toLowerCase();
      if (c.survived_to_broadcast_or_thumbnail || c.is_thumbnail || mod.includes("broadcast")) {
        islands[0].cards.push(c);
      } else if (mod.includes("stringer")) {
        islands[1].cards.push(c);
      } else {
        islands[2].cards.push(c);
      }
    }

    const posMap = new Map();
    const cardsLayer = svgEl("g", { id: "mnemosyne-cards" }, root);
    const raysLayer = svgEl("g", { id: "mnemosyne-rays" }, root);
    const boxX = mobile ? 14 : 28;
    const boxW = W - boxX * 2;

    for (const isl of islands) {
      svgEl(
        "rect",
        {
          x: boxX,
          y: isl.y,
          width: boxW,
          height: isl.h,
          rx: 4,
          fill: pal.isLight ? "rgba(28,25,23,0.03)" : "rgba(255,255,255,0.025)",
          stroke: pal.grid,
          "stroke-width": 1,
        },
        cardsLayer
      );
      svgEl(
        "text",
        {
          x: boxX + 12,
          y: isl.y + (mobile ? 21 : 18),
          fill: pal.muted,
          "font-family": "ui-monospace, monospace",
          "font-size": mobile ? 13.5 : 10.5,
          "font-weight": mobile ? 700 : 400,
          "letter-spacing": "0.05em",
        },
        cardsLayer
      ).textContent = `${isl.title} (${isl.cards.length})`;

      const n = isl.cards.length;
      if (!n) continue;
      const innerW = boxW - 20;
      const innerH = isl.h - (mobile ? 34 : 32);
      const aspect = 1.45;
      let cols = Math.ceil(Math.sqrt((n * innerW) / (innerH * aspect)));
      cols = mobile ? Math.max(5, Math.min(14, cols)) : Math.max(6, Math.min(28, cols));
      const rows = Math.ceil(n / cols);
      const cellW = innerW / cols;
      const cellH = innerH / Math.max(1, rows);
      const cw = Math.max(mobile ? 22 : 18, Math.min(62, cellW - 4));
      const ch = Math.max(mobile ? 16 : 14, Math.min(44, cellH - 4));

      isl.cards.forEach((c, idx) => {
        const col = idx % cols;
        const row = Math.floor(idx / cols);
        const x = boxX + 10 + col * cellW + (cellW - cw) / 2;
        const y = isl.y + (mobile ? 28 : 26) + row * cellH + (cellH - ch) / 2;
        posMap.set(c.uid, { x: x + cw / 2, y: y + ch / 2, w: cw, h: ch });

        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.34 : 1.0 }, cardsLayer);

        const borderCol =
          c.paired_card_uids.length > 0
            ? pal.cinnabarBright
            : c.survived_to_broadcast_or_thumbnail
            ? pal.jade
            : c.paleography.is_handmade
            ? pal.ochre
            : pal.grid;

        svgEl(
          "rect",
          {
            class: "node-frame",
            x: x - 1,
            y: y - 1,
            width: cw + 2,
            height: ch + 2,
            fill: "#0A0B0D",
            stroke: borderCol,
            "stroke-width": c.paired_card_uids.length > 0 ? 1.8 : 1,
          },
          g
        );

        if (c.card_path) {
          svgEl(
            "image",
            {
              href: c.card_path,
              x,
              y,
              width: cw,
              height: ch,
              preserveAspectRatio: "xMidYMid slice",
            },
            g
          );
        }
        if (isSealed) renderFarockiSealOverlay(g, x, y, cw, ch);
        bindCardInteraction(g, c);
      });
    }

    // Draw verified SIFT homography rays
    for (const pair of corpus.pairs) {
      const a = posMap.get(pair.card_a_uid);
      const b = posMap.get(pair.card_b_uid);
      if (!a || !b) continue;
      const isPhysical = String(pair.classification).includes("PHYSICAL");
      const midX = (a.x + b.x) / 2;
      const midY = (a.y + b.y) / 2 - (Math.abs(a.y - b.y) < 40 ? 34 : 0);
      const d = `M ${a.x.toFixed(1)} ${a.y.toFixed(1)} Q ${midX.toFixed(1)} ${midY.toFixed(1)} ${b.x.toFixed(1)} ${b.y.toFixed(1)}`;

      const rayG = svgEl("g", { class: "svg-node" }, raysLayer);
      svgEl(
        "path",
        {
          d,
          fill: "none",
          stroke: isPhysical ? pal.cinnabarBright : pal.ochre,
          "stroke-width": isPhysical ? 2.1 : 1.7,
          "stroke-dasharray": isPhysical ? null : "6,4",
          opacity: 0.85,
        },
        rayG
      );
      svgEl("circle", { cx: a.x, cy: a.y, r: 3.5, fill: isPhysical ? pal.cinnabarBright : pal.ochre }, rayG);
      svgEl("circle", { cx: b.x, cy: b.y, r: 3.5, fill: isPhysical ? pal.cinnabarBright : pal.ochre }, rayG);

      // Clickable ray badge
      const bx = (a.x + 2 * midX + b.x) / 4;
      const by = (a.y + 2 * midY + b.y) / 4;
      if (!mobile) {
        svgEl(
          "rect",
          {
            x: bx - 22,
            y: by - 8,
            width: 44,
            height: 15,
            rx: 3,
            fill: "#121417",
            stroke: isPhysical ? pal.cinnabarBright : pal.ochre,
            "stroke-width": 1,
          },
          rayG
        );
        svgEl(
          "text",
          {
            x: bx,
            y: by + 3,
            "text-anchor": "middle",
            fill: "#F4F1EA",
            "font-family": "ui-monospace, monospace",
            "font-size": 8.5,
          },
          rayG
        ).textContent = `${pair.subimage_inliers} SIFT`;
      }

      rayG.addEventListener("click", (e) => {
        e.stopPropagation();
        selectItem("card", pair.card_a_uid);
      });
      rayG.addEventListener("mousemove", (e) => {
        showTooltip(
          e,
          `${pair.pair_id} · ${pair.classification}`,
          pair.forensic_evidence,
          `${pair.subimage_inliers} SIFT+RANSAC inliers · Click to inspect pair`
        );
      });
      rayG.addEventListener("mouseleave", hideTooltip);
    }
  }

  // =========================================================================
  // LENS 2: LUOPAN 64-HEXAGRAM GEOMANTIC DIAL (Zero OBB Overlap + 24 Verniers)
  // =========================================================================

  function renderLuopan(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    const cx = mobile ? W / 2 : 610;
    const cy = mobile ? 356 : 412;
    const rOuter = mobile ? 236 : 304;
    const rInner = mobile ? 58 : 76;

    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "LUOPAN · 64-Hexagram Dial" : "LUOPAN 64-HEXAGRAM · Geomantic Typology Compass";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile ? "64 angular sectors (b0..b5) · Tap any sign token" : "64 angular sectors (b0..b5) · 24 solar vernier rings · Hollow dashed sectors = forbidden/empty hexagrams";

    // Outer 24 vernier ring
    svgEl("circle", { cx, cy, r: rOuter + 14, fill: "none", stroke: pal.ink, "stroke-width": 1.4, opacity: 0.65 }, root);
    svgEl("circle", { cx, cy, r: rOuter, fill: "none", stroke: pal.grid, "stroke-width": 1.2 }, root);
    for (let i = 0; i < 24; i++) {
      const ang = (i * Math.PI * 2) / 24 - Math.PI / 2;
      const x1 = cx + Math.cos(ang) * rOuter;
      const y1 = cy + Math.sin(ang) * rOuter;
      const x2 = cx + Math.cos(ang) * (rOuter + 14);
      const y2 = cy + Math.sin(ang) * (rOuter + 14);
      svgEl("line", { x1, y1, x2, y2, stroke: pal.muted, "stroke-width": i % 6 === 0 ? 1.5 : 0.7 }, root);
    }

    // 6 concentric bit rings + clean Bit Key
    const bitNames = ["b0 Handmade", "b1 ZH / Bi", "b2 Cardboard", "b3 Portrait", "b4 Paired", "b5 Survived"];
    for (let b = 0; b < 6; b++) {
      const r = rInner + ((rOuter - rInner) * (b + 1)) / 6;
      svgEl("circle", { cx, cy, r, fill: "none", stroke: pal.grid, "stroke-width": 0.8, "stroke-dasharray": b === 5 ? null : "3,4" }, root);
    }
    if (mobile) {
      svgEl("text", { x: 18, y: 642, fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": 13.5, "font-weight": 700 }, root).textContent =
        "6 BIT RINGS (INNER → OUTER)";
      bitNames.forEach((bn, idx) => {
        const col = idx % 2;
        const row = Math.floor(idx / 2);
        svgEl("text", { x: 18 + col * 290, y: 666 + row * 22, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": 13 }, root).textContent =
          `R${idx + 1} · ${bn}`;
      });
    } else {
      svgEl("text", { x: 34, y: 564, fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": 10, "font-weight": 700 }, root).textContent =
        "CONCENTRIC BIT RINGS (INNER → OUTER)";
      bitNames.forEach((bn, idx) => {
        svgEl("text", { x: 34, y: 582 + idx * 15, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": 9.5 }, root).textContent =
          `Ring ${idx + 1} · ${bn}`;
      });
    }

    // Center Heaven Pool (Tian Chi)
    svgEl("circle", { cx, cy, r: rInner, fill: pal.panel, stroke: pal.cinnabar, "stroke-width": 1.6 }, root);
    svgEl("text", { x: cx, y: cy - 5, "text-anchor": "middle", fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 16 : 16, "font-weight": 700 }, root).textContent =
      "天池 · 64卦";
    svgEl("text", { x: cx, y: cy + 16, "text-anchor": "middle", fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10 }, root).textContent =
      `${corpus.cards.length} SIGNS`;

    // Group cards by hex_index_0_63
    const buckets = new Map();
    for (let h = 0; h < 64; h++) buckets.set(h, []);
    for (const c of corpus.cards) {
      const h = Math.max(0, Math.min(63, Number(c.luopan_hexagram.hex_index_0_63) || 0));
      buckets.get(h).push(c);
    }

    const stepAng = (Math.PI * 2) / 64;
    let populatedCount = 0;

    for (let h = 0; h < 64; h++) {
      const a0 = h * stepAng - Math.PI / 2;
      const aMid = a0 + stepAng / 2;
      const cards = buckets.get(h);

      const sx1 = cx + Math.cos(a0) * rInner;
      const sy1 = cy + Math.sin(a0) * rInner;
      const sx2 = cx + Math.cos(a0) * rOuter;
      const sy2 = cy + Math.sin(a0) * rOuter;
      svgEl(
        "line",
        {
          x1: sx1,
          y1: sy1,
          x2: sx2,
          y2: sy2,
          stroke: pal.grid,
          "stroke-width": cards.length ? 0.8 : 0.45,
          "stroke-dasharray": cards.length ? null : "2,4",
        },
        root
      );

      if ((!mobile && (cards.length > 0 || h % 4 === 0)) || (mobile && h % 8 === 0)) {
        const lx = cx + Math.cos(aMid) * (rOuter + (mobile ? 26 : 9));
        const ly = cy + Math.sin(aMid) * (rOuter + (mobile ? 26 : 9)) + 4;
        svgEl(
          "text",
          {
            x: lx,
            y: ly,
            "text-anchor": "middle",
            fill: cards.length ? pal.ink : pal.muted,
            "font-family": "ui-monospace, monospace",
            "font-size": mobile ? 13 : 7.5,
            "font-weight": cards.length ? 700 : 400,
          },
          root
        ).textContent = String(h).padStart(2, "0");
      }

      if (!cards.length) continue;
      populatedCount++;

      const maxSlots = Math.min(cards.length, mobile ? 14 : 18);
      const trackSpan = rOuter - rInner - 20;
      const rStep = Math.min(18, trackSpan / Math.max(1, maxSlots));
      const tokenR = mobile ? Math.max(4.5, Math.min(8, rStep * 0.46)) : Math.max(3.5, Math.min(7.5, rStep * 0.42));

      cards.forEach((c, idx) => {
        const ringIdx = idx % maxSlots;
        const wrapIdx = Math.floor(idx / maxSlots);
        const rad = rInner + 14 + ringIdx * rStep;
        const angOffset = wrapIdx === 0 ? 0 : (wrapIdx % 2 === 1 ? 1 : -1) * stepAng * 0.28;
        const px = cx + Math.cos(aMid + angOffset) * rad;
        const py = cy + Math.sin(aMid + angOffset) * rad;

        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const fill = isSealed
          ? pal.cinnabar
          : c.survived_to_broadcast_or_thumbnail
          ? pal.jade
          : c.paleography.is_handmade
          ? pal.ochre
          : pal.cobalt;

        const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.45 : 0.95 }, root);
        svgEl(
          "circle",
          {
            class: "node-frame",
            cx: px,
            cy: py,
            r: tokenR,
            fill,
            stroke: pal.isLight ? "#1C1917" : "#000000",
            "stroke-width": 0.9,
          },
          g
        );
        if (isSealed) {
          svgEl("line", { x1: px - tokenR, y1: py + tokenR, x2: px + tokenR, y2: py - tokenR, stroke: "#FFF4F2", "stroke-width": 1.1 }, g);
        }
        bindCardInteraction(g, c);
      });
    }

    if (mobile) {
      svgEl("text", { x: 18, y: 740, fill: pal.ochre, "font-family": "ui-monospace, monospace", "font-size": 13.5, "font-weight": 700 }, root).textContent =
        `POPULATED: ${populatedCount}/64 HEXAGRAMS · EMPTY: ${64 - populatedCount}`;
    } else {
      svgEl("text", { x: 1166, y: 34, "text-anchor": "end", fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": 11, "font-weight": 700 }, root).textContent =
        `POPULATED: ${populatedCount} / 64 HEXAGRAMS`;
      svgEl("text", { x: 1166, y: 50, "text-anchor": "end", fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": 10 }, root).textContent =
        `EMPTY FORBIDDEN: ${64 - populatedCount} SECTORS`;
    }
  }

  // =========================================================================
  // LENS 3: STELE ERASURE MATRIX (1:1 Bijective Conservation Grid + 5 Seals)
  // =========================================================================

  function renderStele(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 30, y: mobile ? 28 : 30, fill: "#EFECE6", "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 17, "font-weight": 700 }, root).textContent =
      mobile ? "STELE ERASURE · 1:1 Matrix" : "STELE ERASURE MATRIX · 1:1 Epigraphic Conservation Plane";
    svgEl("text", { x: mobile ? 18 : 30, y: mobile ? 48 : 47, fill: "#8B95A5", "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? `${corpus.cards.length} Rubbings + ${corpus.tombstones.length} Tombstones == ${corpus.conservation.canonical_ingest_total}`
        : `BIJECTIVE SLOTS: ${corpus.cards.length} Surviving Rubbings + ${corpus.tombstones.length} Vermilion Tombstones == ${corpus.conservation.canonical_ingest_total} Total (100% Conserved)`;

    const slots = [];
    for (const run of corpus.runs) {
      const runCards = corpus.cards.filter((c) => c.run_id === run.run_id);
      const runTombs = corpus.tombstones.filter((t) => t.run_id === run.run_id);
      const combined = [
        ...runCards.map((c) => ({ kind: "card", slot_index: c.slot_index, item: c })),
        ...runTombs.map((t) => ({ kind: "tombstone", slot_index: t.slot_index, item: t })),
      ].sort((a, b) => a.slot_index - b.slot_index);
      slots.push(...combined);
    }

    const total = slots.length;
    const gridX = mobile ? 16 : 30;
    const gridY = mobile ? 60 : 62;
    const gridW = W - gridX * 2;
    const gridH = mobile ? 570 : 620;

    const cols = mobile
      ? total <= 180 ? 12 : total <= 360 ? 16 : 22
      : total <= 180 ? 18 : total <= 360 ? 24 : 30;
    const rows = Math.ceil(total / cols);
    const cellW = gridW / cols;
    const cellH = Math.min(mobile ? 40 : 46, gridH / Math.max(1, rows));
    const pad = mobile ? 1.8 : 2.2;

    slots.forEach((slot, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const x = gridX + col * cellW + pad;
      const y = gridY + row * cellH + pad;
      const w = Math.max(8, cellW - pad * 2);
      const h = Math.max(8, cellH - pad * 2);

      if (slot.kind === "card") {
        const c = slot.item;
        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.35 : 1.0 }, root);

        const strokeCol = isSealed
          ? "#DC382C"
          : c.survived_to_broadcast_or_thumbnail
          ? "#3E8E68"
          : c.paleography.is_handmade
          ? "#C9A66B"
          : "#3A3F4B";

        svgEl("rect", { class: "node-frame", x, y, width: w, height: h, fill: "#0D0E12", stroke: strokeCol, "stroke-width": 1.1 }, g);

        const imgSrc = c.rubbing_path || c.card_path;
        if (imgSrc) {
          svgEl("image", { href: imgSrc, x: x + 1, y: y + 1, width: Math.max(2, w - 2), height: Math.max(2, h - 2), preserveAspectRatio: "xMidYMid slice" }, g);
        }

        if (isSealed) {
          renderFarockiSealOverlay(g, x, y, w, h);
        }
        bindCardInteraction(g, c);
      } else {
        const t = slot.item;
        const match = matchesTombstoneFilters(t);
        const g = svgEl("g", { opacity: match ? 1.0 : 0.14 }, root);
        svgEl("rect", { class: "node-frame", x, y, width: w, height: h, fill: "#050507", stroke: "#3A1719", "stroke-width": 0.9 }, g);
        renderTombstoneSeal(g, x, y, w, h, t.tombstone_class);
        bindTombstoneInteraction(g, t);
      }
    });

    // Epigraphic 5-Seal Legend Bar at bottom
    if (mobile) {
      const legY = 648;
      svgEl("line", { x1: 16, y1: legY - 8, x2: W - 16, y2: legY - 8, stroke: "#262930", "stroke-width": 1 }, root);
      DATA.tombstone_legend.forEach((leg, idx) => {
        const col = idx % 2;
        const row = Math.floor(idx / 2);
        const lx = 16 + col * 290;
        const ly = legY + row * 34;
        const cnt = corpus.tombstones.filter((t) => t.tombstone_class === leg.id).length;
        renderTombstoneSeal(root, lx, ly, 24, 24, leg.id);
        svgEl("text", { x: lx + 30, y: ly + 17, fill: "#EFECE6", "font-family": "ui-monospace, monospace", "font-size": 13, "font-weight": 700 }, root).textContent =
          `${truncate(leg.short, 16)} (${cnt})`;
      });
    } else {
      const legY = 702;
      svgEl("line", { x1: 30, y1: legY - 8, x2: 1170, y2: legY - 8, stroke: "#262930", "stroke-width": 1 }, root);
      DATA.tombstone_legend.forEach((leg, idx) => {
        const lx = 30 + idx * 228;
        const cnt = corpus.tombstones.filter((t) => t.tombstone_class === leg.id).length;
        renderTombstoneSeal(root, lx, legY, 22, 22, leg.id);
        svgEl("text", { x: lx + 28, y: legY + 10, fill: "#EFECE6", "font-family": "ui-monospace, monospace", "font-size": 10, "font-weight": 700 }, root).textContent =
          leg.short;
        svgEl("text", { x: lx + 28, y: legY + 22, fill: "#8B95A5", "font-family": "ui-monospace, monospace", "font-size": 9.5 }, root).textContent =
          `${cnt} sealed`;
      });
    }
  }

  // =========================================================================
  // LENS 4: BISHENG GALLEY PROOF (Locked Movable-Type Chase + Mirror Toggle)
  // =========================================================================

  function renderBisheng(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "BISHENG GALLEY · Type Chase" : "BISHENG GALLEY PROOF · Movable-Type Epigraphic Chase";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? "Tap any verbatim EN/ZH slug to inspect · Red [?] = occluded"
        : "Slug width scaled by verbatim character count · Hollow vermilion [?] blocks = occluded spans · Toggle Mirror Typechase above";

    const chaseG = svgEl(
      "g",
      {
        id: "bisheng-chase-inner",
        transform: State.lensOpts.bishengMirror ? `translate(${W}, 0) scale(-1, 1)` : null,
      },
      root
    );

    const frameX = mobile ? 14 : 28;
    const frameW = W - frameX * 2;
    svgEl("rect", { x: frameX, y: 64, width: frameW, height: 676, rx: 3, fill: "none", stroke: pal.ink, "stroke-width": 2.6 }, chaseG);
    svgEl("rect", { x: frameX + 6, y: 70, width: frameW - 12, height: 664, fill: "none", stroke: pal.grid, "stroke-width": 1 }, chaseG);

    let curX = frameX + 14;
    let curY = 82;
    const maxX = frameX + frameW - 14;
    const slugH = mobile ? 34 : 27;
    const gapX = mobile ? 7 : 6;
    const gapY = mobile ? 7 : 6;

    for (const c of corpus.cards) {
      const txt = truncate(c.paleography.verbatim_text || c.paleography.english_translation || c.card_id, mobile ? 24 : 28);
      const occ = Math.min(4, Number(c.bisheng_slug.occluded_span_count) || 0);
      const estW = mobile
        ? Math.max(110, Math.min(frameW - 30, 32 + txt.length * 9.5 + occ * 16))
        : Math.max(76, Math.min(250, 28 + txt.length * 7.2 + occ * 14));

      if (curX + estW > maxX) {
        curX = frameX + 14;
        curY += slugH + gapY;
      }
      if (curY + slugH > 728) break;

      const match = matchesCardFilters(c);
      const isSealed = State.broadcastFilter && c.is_ghost_sign;
      const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.34 : 1.0 }, chaseG);

      const bg = isSealed
        ? "rgba(178,34,34,0.18)"
        : c.survived_to_broadcast_or_thumbnail
        ? pal.isLight
          ? "#E2EDE7"
          : "#16241E"
        : pal.panel;
      const border = isSealed
        ? pal.cinnabarBright
        : c.paleography.is_handmade
        ? pal.ochre
        : c.survived_to_broadcast_or_thumbnail
        ? pal.jade
        : pal.grid;

      svgEl("rect", { class: "node-frame", x: curX, y: curY, width: estW, height: slugH, rx: 2, fill: bg, stroke: border, "stroke-width": 1.2 }, g);
      svgEl("rect", { x: curX, y: curY + 7, width: 3.5, height: slugH - 14, fill: border }, g);

      svgEl(
        "text",
        {
          x: curX + 10,
          y: curY + (mobile ? 22 : 17.5),
          fill: pal.ink,
          "font-family": "var(--font-serif)",
          "font-size": mobile ? 14.5 : 11.5,
        },
        g
      ).textContent = txt;

      for (let k = 0; k < occ; k++) {
        const bx = curX + estW - 15 - k * 13;
        svgEl("rect", { x: bx, y: curY + 8, width: 10, height: slugH - 16, fill: "none", stroke: pal.cinnabarBright, "stroke-width": 1, "stroke-dasharray": "2,1" }, g);
      }

      if (isSealed) {
        svgEl("line", { x1: curX + 2, y1: curY + slugH / 2, x2: curX + estW - 2, y2: curY + slugH / 2, stroke: pal.cinnabarBright, "stroke-width": 1.6 }, g);
      }

      bindCardInteraction(g, c);
      curX += estW + gapX;
    }
  }

  // =========================================================================
  // LENS 5: STRATA FAULT (Multi-Epoch Geological Trench on s_route_0_1)
  // =========================================================================

  function renderStrata(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "STRATA FAULT · Bridge Trench" : "STRATA FAULT · Multi-Epoch Brooklyn Bridge Geological Trench";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? "0.0 Cadman → 0.5 Mid-Span → 1.0 Foley Sq"
        : "Shared spatial spine s_route_0_1 (0.00 Cadman Plaza → 1.00 Foley Sq) · Fault vectors link recurring slogan families across years";

    const leftX = mobile ? 18 : 192;
    const rightX = mobile ? W - 18 : 1126;
    const spanW = rightX - leftX;
    const topY = mobile ? 86 : 92;
    const botY = mobile ? 736 : 716;

    const landmarks = mobile
      ? [
          { s: 0, label: "0.0 Cadman" },
          { s: 0.5, label: "0.5 Bridge" },
          { s: 1, label: "1.0 Foley Sq" },
        ]
      : DATA.route_landmarks;

    landmarks.forEach((lm) => {
      const lx = leftX + lm.s * spanW;
      const anchor = lm.s <= 0.01 ? "start" : lm.s >= 0.99 ? "end" : "middle";
      svgEl("line", { x1: lx, y1: topY - 10, x2: lx, y2: botY, stroke: pal.grid, "stroke-width": 1, "stroke-dasharray": "4,4" }, root);
      svgEl("text", { x: lx, y: topY - 16, "text-anchor": anchor, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 9.5 }, root).textContent =
        mobile ? lm.label : `${lm.s.toFixed(2)} ${lm.label.split("(")[0].trim()}`;
    });

    if (State.spineScrubber.enabled) {
      const x1 = leftX + Math.max(0, State.spineScrubber.center - State.spineScrubber.window) * spanW;
      const x2 = leftX + Math.min(1, State.spineScrubber.center + State.spineScrubber.window) * spanW;
      svgEl("rect", { x: x1, y: topY - 8, width: Math.max(4, x2 - x1), height: botY - topY + 8, fill: "rgba(201,166,107,0.16)", stroke: pal.ochre, "stroke-width": 1 }, root);
    }

    const runs = corpus.runs;
    const bandH = (botY - topY) / Math.max(1, runs.length);
    const faultLayer = svgEl("g", { id: "strata-fault-vectors" }, root);
    const nodesLayer = svgEl("g", { id: "strata-nodes" }, root);
    const familyAnchors = new Map();

    runs.forEach((run, rIdx) => {
      const y0 = topY + rIdx * bandH;
      const yMid = y0 + bandH / 2 + (mobile ? 10 : 0);

      svgEl(
        "rect",
        {
          x: leftX,
          y: y0 + 3,
          width: spanW,
          height: bandH - 6,
          fill: rIdx % 2 === 0 ? (pal.isLight ? "rgba(28,25,23,0.035)" : "rgba(255,255,255,0.025)") : "transparent",
        },
        nodesLayer
      );

      if (State.lensOpts.strataCunfa) {
        let d = `M ${leftX} ${(y0 + bandH - 5).toFixed(1)}`;
        for (let step = 1; step <= 20; step++) {
          const sx = leftX + (spanW * step) / 20;
          const jitter = Math.sin(step * 1.7 + rIdx * 2.3) * 4.5 + Math.cos(step * 0.9) * 2;
          d += ` L ${sx.toFixed(1)} ${(y0 + bandH - 5 + jitter).toFixed(1)}`;
        }
        svgEl("path", { d, fill: "none", stroke: pal.grid, "stroke-width": 1.2 }, nodesLayer);
      }

      if (mobile) {
        svgEl("text", { x: leftX + 6, y: y0 + 20, fill: pal.ink, "font-family": "var(--font-mono)", "font-size": 14, "font-weight": 700 }, nodesLayer).textContent =
          `${run.short_label} (${run.conservation.surviving_verified_signs})`;
      } else {
        svgEl("text", { x: 24, y: yMid - 4, fill: pal.ink, "font-family": "var(--font-mono)", "font-size": 11.5, "font-weight": 700 }, nodesLayer).textContent =
          run.short_label;
        svgEl("text", { x: 24, y: yMid + 11, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": 9.5 }, nodesLayer).textContent =
          `${truncate(run.exact_date, 12)} · ${run.conservation.surviving_verified_signs} signs`;
      }

      const rCards = corpus.cards.filter((c) => c.run_id === run.run_id);
      const binCounts = new Map();
      const nodeW = mobile ? 16 : 14;
      const nodeH = mobile ? 13 : 12;

      rCards.forEach((c) => {
        const s = Math.max(0, Math.min(1, Number(c.spatial_manifold.s_route_0_1 ?? 0.5)));
        const bin = Math.round(s * (mobile ? 28 : 48));
        const stackIdx = binCounts.get(bin) || 0;
        binCounts.set(bin, stackIdx + 1);

        const px = leftX + s * (spanW - nodeW);
        const dir = stackIdx % 2 === 0 ? -1 : 1;
        const level = Math.ceil(stackIdx / 2);
        const minY = y0 + (mobile ? 26 : 10);
        const py = Math.max(minY, Math.min(y0 + bandH - 20, yMid + dir * level * (nodeH + 2) - nodeH / 2));

        const fKey = `${run.run_id}::${c.slogan_family}`;
        if (!familyAnchors.has(fKey)) {
          familyAnchors.set(fKey, { x: px + nodeW / 2, y: py + nodeH / 2, family: c.slogan_family, runIdx: rIdx });
        }

        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const fill = isSealed ? pal.cinnabar : FAMILY_COLORS[c.slogan_family] || pal.ochre;

        const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.35 : 0.94 }, nodesLayer);
        svgEl(
          "rect",
          {
            class: "node-frame",
            x: px,
            y: py,
            width: nodeW,
            height: nodeH,
            rx: 2,
            fill,
            stroke: c.survived_to_broadcast_or_thumbnail ? pal.jade : pal.isLight ? "#1C1917" : "#000000",
            "stroke-width": c.survived_to_broadcast_or_thumbnail ? 1.6 : 0.8,
          },
          g
        );
        if (isSealed) {
          svgEl("line", { x1: px, y1: py + nodeH, x2: px + nodeW, y2: py, stroke: "#FFF4F2", "stroke-width": 1.1 }, g);
        }
        bindCardInteraction(g, c);
      });
    });

    if (State.lensOpts.strataFaults && runs.length > 1) {
      const families = Object.keys(FAMILY_LABELS);
      for (const fam of families) {
        const pts = [];
        for (const run of runs) {
          const anchor = familyAnchors.get(`${run.run_id}::${fam}`);
          if (anchor) pts.push(anchor);
        }
        for (let i = 0; i < pts.length - 1; i++) {
          const a = pts[i];
          const b = pts[i + 1];
          const midY = (a.y + b.y) / 2;
          const d = `M ${a.x.toFixed(1)} ${a.y.toFixed(1)} C ${a.x.toFixed(1)} ${midY.toFixed(1)}, ${b.x.toFixed(1)} ${midY.toFixed(1)}, ${b.x.toFixed(1)} ${b.y.toFixed(1)}`;
          svgEl(
            "path",
            {
              d,
              fill: "none",
              stroke: FAMILY_COLORS[fam] || pal.cinnabar,
              "stroke-width": 1.6,
              "stroke-dasharray": "5,3",
              opacity: 0.65,
            },
            faultLayer
          );
        }
      }
    }
  }

  // =========================================================================
  // LENS 6: ALLUVIAL FLUX (Monotonic Causal Citation Rivers)
  // =========================================================================

  function renderAlluvial(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "ALLUVIAL FLUX · Slogan Rivers" : "ALLUVIAL FLUX · Monotonic Slogan & Citation Rivers";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? "Epochs → Slogan Families → Broadcast vs Ghost Sinks"
        : "Left: Protest Epochs → Center: Slogan & Citation Families → Right: Farocki Algorithmic Sinks (Broadcast Survivor vs Ghost Erased)";

    const colX = mobile ? [14, 214, 424] : [56, 520, 985];
    const colW = mobile ? 162 : 165;
    const topY = mobile ? 90 : 92;
    const usableH = mobile ? 635 : 610;

    (mobile ? ["EPOCHS", "FAMILIES", "SINKS"] : ["PROTEST EPOCHS", "SLOGAN / CITATION FAMILIES", "ALGORITHMIC SINKS"]).forEach((lbl, idx) => {
      svgEl("text", { x: colX[idx], y: mobile ? 76 : 78, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10, "font-weight": 700, "letter-spacing": "0.06em" }, root).textContent =
        lbl;
    });

    const filteredCards = corpus.cards.filter(matchesCardFilters);
    const activeCards = filteredCards.length ? filteredCards : corpus.cards;
    const total = Math.max(1, activeCards.length);

    const runNodes = corpus.runs
      .map((r) => ({ id: r.run_id, label: r.short_label, count: activeCards.filter((c) => c.run_id === r.run_id).length }))
      .filter((n) => n.count > 0);

    const famMap = new Map();
    for (const c of activeCards) {
      famMap.set(c.slogan_family, (famMap.get(c.slogan_family) || 0) + 1);
    }
    const famNodes = Array.from(famMap.entries())
      .sort((a, b) => b[1] - a[1])
      .map(([id, count]) => ({ id, label: FAMILY_LABELS[id] || id, count, color: FAMILY_COLORS[id] || pal.ochre }));

    const survCount = activeCards.filter((c) => c.survived_to_broadcast_or_thumbnail).length;
    const ghostCount = activeCards.length - survCount;
    const sinkNodes = [
      { id: "survivor", label: mobile ? "Survivors" : "Broadcast Survivors", count: survCount, color: pal.jade },
      { id: "ghost", label: mobile ? "Ghost Erased" : "Erased Ghost Signs", count: ghostCount, color: pal.cinnabar },
    ].filter((n) => n.count > 0);

    function layoutCol(nodes, gap = 12) {
      const avail = usableH - gap * Math.max(0, nodes.length - 1);
      let y = topY;
      return nodes.map((n) => {
        const h = Math.max(mobile ? 38 : 22, (n.count / total) * avail);
        const out = { ...n, y, h, outCursor: y, inCursor: y };
        y += h + gap;
        return out;
      });
    }

    const L = layoutCol(runNodes, mobile ? 10 : 14);
    const M = layoutCol(famNodes, mobile ? 8 : 10);
    const R = layoutCol(sinkNodes, 22);

    const ribbonsG = svgEl("g", { id: "alluvial-ribbons" }, root);
    const boxesG = svgEl("g", { id: "alluvial-boxes" }, root);

    function drawRibbon(x1, y1, h1, x2, y2, h2, color, tipTitle, tipSub) {
      const mx = (x1 + x2) / 2;
      const d = `M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2} L ${x2} ${y2 + h2} C ${mx} ${y2 + h2}, ${mx} ${y1 + h1}, ${x1} ${y1 + h1} Z`;
      const p = svgEl("path", { d, fill: color, opacity: 0.34, class: "svg-node" }, ribbonsG);
      p.addEventListener("mousemove", (e) => showTooltip(e, tipTitle, tipSub));
      p.addEventListener("mouseleave", hideTooltip);
    }

    for (const rn of L) {
      for (const fn of M) {
        const cnt = activeCards.filter((c) => c.run_id === rn.id && c.slogan_family === fn.id).length;
        if (!cnt) continue;
        const h1 = (cnt / rn.count) * rn.h;
        const h2 = (cnt / fn.count) * fn.h;
        drawRibbon(colX[0] + colW, rn.outCursor, h1, colX[1], fn.inCursor, h2, fn.color, `${rn.label} → ${fn.label}`, `${cnt} signs`);
        rn.outCursor += h1;
        fn.inCursor += h2;
      }
    }

    for (const fn of M) {
      for (const sn of R) {
        const cnt = activeCards.filter(
          (c) => c.slogan_family === fn.id && (sn.id === "survivor" ? c.survived_to_broadcast_or_thumbnail : !c.survived_to_broadcast_or_thumbnail)
        ).length;
        if (!cnt) continue;
        const h1 = (cnt / fn.count) * fn.h;
        const h2 = (cnt / sn.count) * sn.h;
        const col = State.broadcastFilter && sn.id === "ghost" ? pal.cinnabarBright : sn.color;
        drawRibbon(colX[1] + colW, fn.outCursor, h1, colX[2], sn.inCursor, h2, col, `${fn.label} → ${sn.label}`, `${cnt} signs`);
        fn.outCursor += h1;
        sn.inCursor += h2;
      }
    }

    [
      [L, colX[0], () => pal.ochre],
      [M, colX[1], (n) => n.color],
      [R, colX[2], (n) => n.color],
    ].forEach(([nodes, x, getColor]) => {
      for (const n of nodes) {
        const g = svgEl("g", { class: "svg-node" }, boxesG);
        svgEl("rect", { x, y: n.y, width: colW, height: n.h, rx: 3, fill: pal.panel, stroke: getColor(n), "stroke-width": 1.6 }, g);
        svgEl("rect", { x, y: n.y, width: 5, height: n.h, fill: getColor(n) }, g);
        svgEl("text", { x: x + 10, y: n.y + Math.min(n.h / 2 + 1, mobile ? 18 : 16), fill: pal.ink, "font-family": "var(--font-ui)", "font-size": mobile ? 13.5 : 11, "font-weight": 700 }, g).textContent =
          truncate(n.label, mobile ? 15 : 20);
        if (n.h >= 28) {
          svgEl("text", { x: x + 10, y: n.y + Math.min(n.h / 2 + 16, mobile ? 34 : 30), fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 12.5 : 9.5 }, g).textContent =
            `${n.count} (${((100 * n.count) / total).toFixed(0)}%)`;
        }
        g.addEventListener("click", () => {
          const sample = activeCards.find(
            (c) =>
              c.run_id === n.id ||
              c.slogan_family === n.id ||
              (n.id === "survivor" && c.survived_to_broadcast_or_thumbnail) ||
              (n.id === "ghost" && c.is_ghost_sign)
          );
          if (sample) selectItem("card", sample.uid);
        });
      }
    });
  }

  // =========================================================================
  // LENS 7: MULTIPLANE PLATTER (7-Band 1/Z Interactive Parallax Scrubber)
  // =========================================================================

  function renderMultiplane(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 32, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "MULTIPLANE · 7-Band 1/Z" : "MULTIPLANE PLATTER · 7-Band 1/Z Orthographic Parallax";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 49, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? `Parallax u=${(State.lensOpts.multiplanePan * 100).toFixed(0)}% · Z0 Near → Z6 Distant Ridge`
        : `Parallax pan u = ${(State.lensOpts.multiplanePan * 100).toFixed(0)}% · Scrub top slider or Mute/Solo planes Z0 (Foreground) → Z6 (Distant Ridge)`;

    const compX = mobile ? 14 : 34;
    const compY = mobile ? 60 : 62;
    const compW = W - compX * 2;
    const compH = mobile ? 86 : 104;
    svgEl("rect", { x: compX, y: compY, width: compW, height: compH, rx: 4, fill: "#050608", stroke: pal.ochre, "stroke-width": 1.2 }, root);
    svgEl("text", { x: compX + 10, y: compY + (mobile ? 18 : 15), fill: pal.ochre, "font-family": "ui-monospace, monospace", "font-size": mobile ? 12.5 : 9.5, "font-weight": 700 }, root).textContent =
      mobile ? "COMPOSITE 1/Z PREVIEW" : "COMPOSITE MULTIPLANE PREVIEW (1/Z VELOCITY SHIFT)";

    const planeNames = mobile
      ? [
          "Z0 · FOREGROUND",
          "Z1 · NEAR PLACARDS",
          "Z2 · PRIMARY MARCH",
          "Z3 · MID-SPAN",
          "Z4 · DEEP CROWD",
          "Z5 · BRIDGE TOWERS",
          "Z6 · DISTANT RIDGE",
        ]
      : [
          "Z0 · FOREGROUND OCCLUSION",
          "Z1 · NEAR HANDHELD PLACARDS",
          "Z2 · PRIMARY MARCH PLANE",
          "Z3 · MID-SPAN CORRIDOR",
          "Z4 · DEEP CROWD FIELD",
          "Z5 · BRIDGE TOWER ARCHES",
          "Z6 · DISTANT RIDGE / SKYLINE",
        ];

    const planesY = mobile ? 158 : 180;
    const planeH = mobile ? 78 : 74;
    const planeGap = 6;

    for (let z = 0; z < 7; z++) {
      const isSolo = State.lensOpts.multiplaneSolo !== null && State.lensOpts.multiplaneSolo !== z;
      const isMuted = State.lensOpts.multiplaneMuted.has(z) || isSolo;
      const py = planesY + z * (planeH + planeGap);
      const zCards = corpus.cards.filter((c) => Math.max(0, Math.min(6, Number(c.spatial_manifold.multiplane_z_layer) || 0)) === z);
      const velocity = (7 - z) / 7;
      const shiftPx = State.lensOpts.multiplanePan * velocity * (mobile ? 70 : 140);

      const pg = svgEl("g", { opacity: isMuted ? 0.16 : 1.0 }, root);
      svgEl("rect", { x: compX, y: py, width: compW, height: planeH, rx: 3, fill: pal.panel, stroke: pal.grid, "stroke-width": 1 }, pg);
      svgEl("text", { x: compX + 10, y: py + (mobile ? 18 : 15), fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10, "font-weight": 700 }, pg).textContent =
        `${planeNames[z]} (${zCards.length} · 1/Z=${velocity.toFixed(2)})`;

      const cwCard = mobile ? 26 : 22;
      const chCard = mobile ? 22 : 19;

      zCards.forEach((c, idx) => {
        const s = Number(c.spatial_manifold.s_route_0_1 ?? 0.5);
        const baseX = compX + 10 + s * (compW - cwCard - 24) + ((idx % 5) - 2) * (mobile ? 4 : 8);
        const x = Math.max(compX + 6, Math.min(compX + compW - cwCard - 6, baseX + shiftPx));
        const y = py + (mobile ? 25 : 23) + (idx % 2) * (mobile ? 25 : 23);

        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;

        const cg = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.35 : 0.96 }, pg);
        svgEl(
          "rect",
          {
            class: "node-frame",
            x,
            y,
            width: cwCard,
            height: chCard,
            fill: "#0A0B0D",
            stroke: isSealed ? pal.cinnabarBright : c.survived_to_broadcast_or_thumbnail ? pal.jade : pal.ochre,
            "stroke-width": 1.1,
          },
          cg
        );
        if (c.card_path) {
          svgEl("image", { href: c.card_path, x: x + 1, y: y + 1, width: cwCard - 2, height: chCard - 2, preserveAspectRatio: "xMidYMid slice" }, cg);
        }
        if (isSealed) renderFarockiSealOverlay(cg, x, y, cwCard, chCard);
        bindCardInteraction(cg, c);

        if (!isMuted && match) {
          const cy = compY + (mobile ? 24 : 24) + z * (mobile ? 8.5 : 11);
          const cw = 8 + (6 - z) * 1.3;
          svgEl(
            "rect",
            {
              x: Math.max(compX + 4, Math.min(compX + compW - cw - 4, x)),
              y: cy,
              width: cw,
              height: mobile ? 6 : 7,
              rx: 1,
              fill: isSealed ? pal.cinnabar : c.survived_to_broadcast_or_thumbnail ? pal.jade : pal.ochre,
              opacity: 0.72,
            },
            root
          );
        }
      });
    }
  }

  // =========================================================================
  // LENS 8: ZONE DENSITOMETRY (Zone 0–X CIE L* Columns + Five-Ink Bands)
  // =========================================================================

  function renderZone(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "ZONE DENSITOMETRY · Five-Ink L*" : "ZONE DENSITOMETRY · Ansel Adams Zone 0–X & Five-Ink L* Columns";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? "5 stacked Five-Ink luminance bands (Zone 0 Black → Zone X White)"
        : "Vertical columns by median CIE L* luminance (Zone 0 = Pure Black → Zone X = Paper White) · Five-Ink Traditional Calligraphy Register";

    const fiveInks = [
      { label: "JIAO 焦墨 · Z0–1 (Deep Ink)", z0: 0, z1: 1, lum: 28 },
      { label: "NONG 濃墨 · Z2–3 (Heavy Ink)", z0: 2, z1: 3, lum: 74 },
      { label: "ZHONG 重墨 · Z4–5 (Mid Tone)", z0: 4, z1: 5, lum: 124 },
      { label: "DAN 淡墨 · Z6–7 (Light Wash)", z0: 6, z1: 7, lum: 178 },
      { label: "QING 清墨 · Z8–X (Xuan Highlight)", z0: 8, z1: 10, lum: 228 },
    ];

    if (mobile) {
      // Portrait-native 5 stacked Five-Ink bands (crisp 14px headers + large tap cards)
      const bandX = 16;
      const bandW = W - 32;
      const startY = 64;
      const bandH = 128;
      const bandGap = 10;

      fiveInks.forEach((fi, bIdx) => {
        const y = startY + bIdx * (bandH + bandGap);
        const zCards = corpus.cards
          .filter((c) => {
            const z = Number(c.sensitometry.zone_0_10 ?? 5);
            return z >= fi.z0 && z <= fi.z1;
          })
          .sort((a, b) => a.sensitometry.l_star_median - b.sensitometry.l_star_median);

        svgEl("rect", { x: bandX, y, width: bandW, height: bandH, rx: 4, fill: pal.panel, stroke: pal.grid, "stroke-width": 1.1 }, root);
        // Luminance swatch header strip
        svgEl("rect", { x: bandX, y, width: bandW, height: 26, rx: 3, fill: `rgb(${fi.lum},${fi.lum},${fi.lum})`, stroke: pal.grid, "stroke-width": 0.8 }, root);
        svgEl("text", {
          x: bandX + 10,
          y: y + 18,
          fill: fi.lum >= 150 ? "#121417" : "#F4F1EA",
          "font-family": "ui-monospace, monospace",
          "font-size": 13.5,
          "font-weight": 700,
        }, root).textContent = `${fi.label} · ${zCards.length} signs`;

        if (!zCards.length) return;
        const innerW = bandW - 16;
        const innerH = bandH - 34;
        const maxShown = Math.min(zCards.length, 48);
        const cols = maxShown <= 16 ? 8 : maxShown <= 30 ? 10 : 12;
        const rows = Math.ceil(maxShown / cols);
        const cellW = innerW / cols;
        const cellH = Math.min(34, innerH / Math.max(1, rows));

        zCards.slice(0, maxShown).forEach((c, idx) => {
          const col = idx % cols;
          const row = Math.floor(idx / cols);
          const cx = bandX + 8 + col * cellW + 1.5;
          const cy = y + 30 + row * cellH + 1.5;
          const cw = Math.max(12, cellW - 3);
          const ch = Math.max(12, cellH - 3);

          const match = matchesCardFilters(c);
          const isSealed = State.broadcastFilter && c.is_ghost_sign;
          const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.35 : 0.96 }, root);
          svgEl("rect", {
            class: "node-frame",
            x: cx,
            y: cy,
            width: cw,
            height: ch,
            fill: "#0A0B0D",
            stroke: isSealed ? pal.cinnabarBright : c.survived_to_broadcast_or_thumbnail ? pal.jade : pal.ochre,
            "stroke-width": 1.1,
          }, g);
          if (c.card_path) {
            svgEl("image", { href: c.card_path, x: cx + 1, y: cy + 1, width: cw - 2, height: ch - 2, preserveAspectRatio: "xMidYMid slice" }, g);
          }
          if (isSealed) renderFarockiSealOverlay(g, cx, cy, cw, ch);
          bindCardInteraction(g, c);
        });
      });
      return;
    }

    const leftX = 44;
    const colW = 101;
    const topY = 102;
    const botY = 690;

    fiveInks.forEach((fi) => {
      const x1 = leftX + fi.z0 * colW + 4;
      const x2 = leftX + (fi.z1 + 1) * colW - 4;
      svgEl("line", { x1, y1: 76, x2, y2: 76, stroke: pal.ochre, "stroke-width": 1.4 }, root);
      svgEl("text", { x: (x1 + x2) / 2, y: 71, "text-anchor": "middle", fill: pal.ochre, "font-family": "var(--font-serif)", "font-size": 10.5 }, root).textContent =
        fi.label.split("·")[0].trim();
    });

    const roman = ["0", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
    for (let z = 0; z <= 10; z++) {
      const x = leftX + z * colW;
      const lum = Math.round((z / 10) * 245);
      const swatchHex = `rgb(${lum},${lum},${lum})`;

      svgEl("rect", { x: x + 3, y: topY, width: colW - 6, height: botY - topY, fill: pal.panel, stroke: pal.grid, "stroke-width": 0.9 }, root);
      svgEl("rect", { x: x + 3, y: topY - 18, width: colW - 6, height: 16, fill: swatchHex, stroke: pal.grid, "stroke-width": 0.8 }, root);
      svgEl(
        "text",
        {
          x: x + colW / 2,
          y: topY - 6,
          "text-anchor": "middle",
          fill: z >= 6 ? "#121417" : "#EFECE6",
          "font-family": "ui-monospace, monospace",
          "font-size": 10,
          "font-weight": 700,
        },
        root
      ).textContent = `ZONE ${roman[z]}`;

      const zCards = corpus.cards
        .filter((c) => Number(c.sensitometry.zone_0_10) === z)
        .sort((a, b) => a.sensitometry.l_star_median - b.sensitometry.l_star_median);

      svgEl("text", { x: x + colW / 2, y: botY + 18, "text-anchor": "middle", fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": 10.5, "font-weight": 700 }, root).textContent =
        `${zCards.length}`;
      svgEl("text", { x: x + colW / 2, y: botY + 32, "text-anchor": "middle", fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": 9 }, root).textContent =
        `L* ${z * 10}–${Math.min(100, (z + 1) * 10)}`;

      if (!zCards.length) continue;

      const subCols = zCards.length > 36 ? 3 : 2;
      const subRows = Math.ceil(zCards.length / subCols);
      const cellW = (colW - 14) / subCols;
      const cellH = Math.min(34, (botY - topY - 12) / Math.max(1, subRows));

      zCards.forEach((c, idx) => {
        const sc = idx % subCols;
        const sr = Math.floor(idx / subCols);
        const cx = x + 7 + sc * cellW + 1;
        const cy = botY - 6 - (sr + 1) * cellH + 1;
        const w = Math.max(8, cellW - 2);
        const h = Math.max(6, cellH - 2);

        const match = matchesCardFilters(c);
        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const g = svgEl("g", { opacity: !match ? 0.14 : isSealed ? 0.35 : 0.96 }, root);

        svgEl(
          "rect",
          {
            class: "node-frame",
            x: cx,
            y: cy,
            width: w,
            height: h,
            fill: "#0A0B0D",
            stroke: isSealed ? pal.cinnabarBright : c.survived_to_broadcast_or_thumbnail ? pal.jade : pal.ochre,
            "stroke-width": 1,
          },
          g
        );
        if (c.card_path && h >= 10) {
          svgEl("image", { href: c.card_path, x: cx + 0.5, y: cy + 0.5, width: Math.max(2, w - 1), height: Math.max(2, h - 1), preserveAspectRatio: "xMidYMid slice" }, g);
        }
        if (isSealed) renderFarockiSealOverlay(g, cx, cy, w, h);
        bindCardInteraction(g, c);
      });
    }
  }

  // =========================================================================
  // LENS 9: HILBERT TAIHU (Space-Filling Timeline Scholar-Rock)
  // =========================================================================

  function hilbertD2XY(n, d) {
    let x = 0;
    let y = 0;
    let t = d;
    for (let s = 1; s < n; s *= 2) {
      const rx = 1 & Math.floor(t / 2);
      const ry = 1 & (t ^ rx);
      if (ry === 0) {
        if (rx === 1) {
          x = s - 1 - x;
          y = s - 1 - y;
        }
        const tmp = x;
        x = y;
        y = tmp;
      }
      x += s * rx;
      y += s * ry;
      t = Math.floor(t / 4);
    }
    return { x, y };
  }

  function renderHilbert(root, corpus, pal) {
    const { W, H, mobile } = getStageDims();
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 28 : 34, fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 19 : 18, "font-weight": 700 }, root).textContent =
      mobile ? "HILBERT TAIHU · Scholar-Rock" : "HILBERT TAIHU · Space-Filling Timeline Scholar-Rock";
    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 48 : 52, fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10.5 }, root).textContent =
      mobile
        ? "Order-5 Hilbert timeline · Highlighted dots = active window"
        : "Order-5 Hilbert curve folding chronological walk time (peak_sec) into a Taihu stone silhouette · Scrub temporal window above";

    const sorted = [...corpus.cards].sort((a, b) => a.epoch_year - b.epoch_year || a.peak_sec - b.peak_sec);
    const gridN = 32;
    const totalPts = gridN * gridN;

    const bx = mobile ? 30 : 260;
    const by = mobile ? 84 : 78;
    const bw = mobile ? 540 : 680;
    const bh = mobile ? 570 : 640;

    if (mobile) {
      svgEl("ellipse", { cx: W / 2, cy: by + bh / 2, rx: 265, ry: 280, fill: pal.isLight ? "rgba(28,25,23,0.05)" : "rgba(255,255,255,0.03)", stroke: pal.grid, "stroke-width": 1.6, "stroke-dasharray": "6,4" }, root);
      svgEl("ellipse", { cx: W / 2 + 12, cy: by + bh / 2, rx: 52, ry: 38, fill: pal.bg, stroke: pal.ochre, "stroke-width": 1.2, opacity: 0.75 }, root);
    } else {
      svgEl(
        "path",
        {
          d: "M 420 110 C 560 72, 720 82, 820 170 C 920 260, 945 430, 865 565 C 790 695, 595 725, 450 690 C 315 655, 255 510, 290 360 C 315 245, 330 135, 420 110 Z",
          fill: pal.isLight ? "rgba(28,25,23,0.05)" : "rgba(255,255,255,0.03)",
          stroke: pal.grid,
          "stroke-width": 1.6,
          "stroke-dasharray": "6,4",
        },
        root
      );
      svgEl("ellipse", { cx: 615, cy: 365, rx: 64, ry: 44, fill: pal.bg, stroke: pal.ochre, "stroke-width": 1.1, opacity: 0.7 }, root);
    }

    const pts = [];
    for (let d = 0; d < totalPts; d += 2) {
      const { x, y } = hilbertD2XY(gridN, d);
      const px = bx + (x / (gridN - 1)) * bw;
      const py = by + (y / (gridN - 1)) * bh;
      pts.push(`${px.toFixed(1)},${py.toFixed(1)}`);
    }
    svgEl("polyline", { points: pts.join(" "), fill: "none", stroke: pal.grid, "stroke-width": 0.9, opacity: 0.75 }, root);

    const winCenter = State.lensOpts.hilbertTimeFrac;
    const winHalf = State.lensOpts.hilbertWindow / 2;

    sorted.forEach((c, idx) => {
      const frac = sorted.length > 1 ? idx / (sorted.length - 1) : 0.5;
      const dIdx = Math.min(totalPts - 1, Math.floor(frac * (totalPts - 1)));
      const { x, y } = hilbertD2XY(gridN, dIdx);
      const px = bx + (x / (gridN - 1)) * bw;
      const py = by + (y / (gridN - 1)) * bh;

      const inTimeWindow = Math.abs(frac - winCenter) <= winHalf;
      const match = matchesCardFilters(c);
      const isSealed = State.broadcastFilter && c.is_ghost_sign;
      const r = inTimeWindow ? (mobile ? 8.5 : 7.5) : mobile ? 5.6 : 4.8;

      const fill = isSealed
        ? pal.cinnabar
        : c.survived_to_broadcast_or_thumbnail
        ? pal.jade
        : c.paleography.is_handmade
        ? pal.ochre
        : pal.cobalt;

      const g = svgEl("g", { opacity: !match ? 0.12 : !inTimeWindow ? 0.36 : isSealed ? 0.48 : 0.98 }, root);
      svgEl(
        "circle",
        {
          class: "node-frame",
          cx: px,
          cy: py,
          r,
          fill,
          stroke: inTimeWindow ? "#F4F1EA" : pal.bg,
          "stroke-width": inTimeWindow ? 1.4 : 0.8,
        },
        g
      );
      if (isSealed) {
        svgEl("line", { x1: px - r, y1: py + r, x2: px + r, y2: py - r, stroke: "#FFF4F2", "stroke-width": 1.1 }, g);
      }
      bindCardInteraction(g, c);
    });

    svgEl("text", { x: mobile ? 18 : 34, y: mobile ? 720 : 710, fill: pal.ochre, "font-family": "ui-monospace, monospace", "font-size": mobile ? 14 : 11, "font-weight": 700 }, root).textContent =
      `ACTIVE WINDOW: ${Math.round(Math.max(0, winCenter - winHalf) * 100)}% – ${Math.round(Math.min(1, winCenter + winHalf) * 100)}%`;
  }

  // =========================================================================
  // LENS SUB-CONTROLS HUD (Context-specific controls per lens)
  // =========================================================================

  function renderLensSubcontrols() {
    const el = dom.lensSubcontrols;
    el.innerHTML = "";
    const lens = State.activeLens;

    if (lens === "bisheng") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `subctrl-chip ${State.lensOpts.bishengMirror ? "active" : ""}`;
      btn.textContent = State.lensOpts.bishengMirror ? "Mirror Typechase: ON" : "Mirror Typechase: OFF";
      btn.addEventListener("click", () => {
        State.lensOpts.bishengMirror = !State.lensOpts.bishengMirror;
        renderAll();
      });
      el.appendChild(btn);
    } else if (lens === "strata") {
      const b1 = document.createElement("button");
      b1.type = "button";
      b1.className = `subctrl-chip ${State.lensOpts.strataCunfa ? "active" : ""}`;
      b1.textContent = "Cunfa Contours";
      b1.addEventListener("click", () => {
        State.lensOpts.strataCunfa = !State.lensOpts.strataCunfa;
        renderAll();
      });
      const b2 = document.createElement("button");
      b2.type = "button";
      b2.className = `subctrl-chip ${State.lensOpts.strataFaults ? "active" : ""}`;
      b2.textContent = "Fault Vectors";
      b2.addEventListener("click", () => {
        State.lensOpts.strataFaults = !State.lensOpts.strataFaults;
        renderAll();
      });
      el.append(b1, b2);
    } else if (lens === "multiplane") {
      const wrap = document.createElement("label");
      wrap.className = "subctrl-slider-wrap";
      wrap.innerHTML = `<span>Parallax u</span><input type="range" min="-0.14" max="0.14" step="0.01" value="${State.lensOpts.multiplanePan}" /><span>${(
        State.lensOpts.multiplanePan * 100
      ).toFixed(0)}%</span>`;
      const slider = wrap.querySelector("input");
      slider.addEventListener("input", () => {
        State.lensOpts.multiplanePan = parseFloat(slider.value);
        renderStage();
        wrap.querySelectorAll("span")[1].textContent = `${(State.lensOpts.multiplanePan * 100).toFixed(0)}%`;
      });
      el.appendChild(wrap);

      for (let z = 0; z < 7; z++) {
        const b = document.createElement("button");
        b.type = "button";
        const isMuted = State.lensOpts.multiplaneMuted.has(z);
        b.className = `subctrl-chip ${!isMuted ? "active" : ""}`;
        b.textContent = `Z${z}`;
        b.title = `Toggle Plane Z${z} Mute`;
        b.addEventListener("click", () => {
          if (State.lensOpts.multiplaneMuted.has(z)) State.lensOpts.multiplaneMuted.delete(z);
          else State.lensOpts.multiplaneMuted.add(z);
          renderAll();
        });
        el.appendChild(b);
      }
    } else if (lens === "hilbert") {
      const wrap = document.createElement("label");
      wrap.className = "subctrl-slider-wrap";
      wrap.innerHTML = `<span>Time Scrub</span><input type="range" min="0" max="1" step="0.02" value="${State.lensOpts.hilbertTimeFrac}" /><span>${Math.round(
        State.lensOpts.hilbertTimeFrac * 100
      )}%</span>`;
      const slider = wrap.querySelector("input");
      slider.addEventListener("input", () => {
        State.lensOpts.hilbertTimeFrac = parseFloat(slider.value);
        renderStage();
        wrap.querySelectorAll("span")[1].textContent = `${Math.round(State.lensOpts.hilbertTimeFrac * 100)}%`;
      });
      el.appendChild(wrap);
    } else if (lens === "shanmian_fan") {
      const wrap = document.createElement("label");
      wrap.className = "subctrl-slider-wrap";
      wrap.innerHTML = `<span>Fan Spread</span><input type="range" min="50" max="140" step="5" value="${State.lensOpts.shanmianSpread}" /><span>${State.lensOpts.shanmianSpread}°</span>`;
      const slider = wrap.querySelector("input");
      slider.addEventListener("input", () => {
        State.lensOpts.shanmianSpread = parseInt(slider.value, 10);
        renderStage();
        wrap.querySelectorAll("span")[1].textContent = `${State.lensOpts.shanmianSpread}°`;
      });
      el.appendChild(wrap);
    } else if (lens === "weiqi_liberty") {
      const wrap = document.createElement("label");
      wrap.className = "subctrl-slider-wrap";
      wrap.innerHTML = `<span>Kifu Moves</span><input type="range" min="0.15" max="1" step="0.05" value="${State.lensOpts.weiqiMoveFrac}" /><span>${Math.round(
        State.lensOpts.weiqiMoveFrac * 100
      )}%</span>`;
      const slider = wrap.querySelector("input");
      slider.addEventListener("input", () => {
        State.lensOpts.weiqiMoveFrac = parseFloat(slider.value);
        renderStage();
        wrap.querySelectorAll("span")[1].textContent = `${Math.round(State.lensOpts.weiqiMoveFrac * 100)}%`;
      });
      el.appendChild(wrap);
    }
  }

  // =========================================================================
  // MOBILE / VISUAL CARD WALL (2-Column SignCard Explorer)
  // =========================================================================

  function renderCardWall(corpus) {
    if (!dom.cardWallGrid) return;
    const matched = corpus.cards.filter(matchesCardFilters);
    const ghosts = matched.filter((c) => c.is_ghost_sign).length;
    dom.cardWallMeta.textContent = `Showing ${matched.length} of ${corpus.cards.length} SignCards · ${ghosts} Ghost-Erased · Tap any card to inspect`;
    dom.cardWallGrid.innerHTML = "";

    const frag = document.createDocumentFragment();
    matched.forEach((c) => {
      const run = RUN_BY_ID.get(c.run_id);
      const isSealed = State.broadcastFilter && c.is_ghost_sign;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `cw-card ${isSealed ? "sealed" : ""}`;
      btn.innerHTML = `
        <div class="cw-img-wrap">
          ${c.card_path ? `<img src="${escapeHtml(c.card_path)}" alt="${escapeHtml(c.card_id)}" loading="lazy" />` : ""}
          ${isSealed ? `<span class="cw-seal-stamp">SEALED</span>` : ""}
        </div>
        <div class="cw-body">
          <div class="cw-top">
            <span>${escapeHtml(run ? run.short_label : c.run_id)}</span>
            <span>${escapeHtml(c.card_id)}</span>
          </div>
          <div class="cw-text">${escapeHtml(c.paleography.verbatim_text || c.paleography.english_translation || "[No transcription]")}</div>
          <div class="cw-badges">
            <span class="cw-badge ${c.is_ghost_sign ? "ghost" : "surv"}">${c.is_ghost_sign ? "Ghost" : "Survivor"}</span>
            <span class="cw-badge">Z${c.sensitometry.zone_0_10}</span>
          </div>
        </div>
      `;
      btn.addEventListener("click", () => selectItem("card", c.uid));
      frag.appendChild(btn);
    });
    dom.cardWallGrid.appendChild(frag);
  }

  // =========================================================================
  // CINEMA SCREENING ROOM (Scope-Aware)
  // =========================================================================

  function renderCinema() {
    dom.cinemaList.innerHTML = "";
    const films = getScopedFilms();
    if (dom.cinemaPlaylistHeader) {
      dom.cinemaPlaylistHeader.textContent =
        State.scope === "asian_hate"
          ? `ASIAN HATE BRIDGE REELS (${films.length})`
          : `SCREENING REELS & ESSAY CUTS (${films.length})`;
    }
    const activeFilm = films.find((f) => f.id === State.lensOpts.activeFilmId) || films[0];
    if (!activeFilm) return;
    State.lensOpts.activeFilmId = activeFilm.id;

    films.forEach((film) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `film-card-btn ${film.id === activeFilm.id ? "active" : ""}`;
      btn.innerHTML = `
        <span class="film-card-cat">${escapeHtml(film.category)}</span>
        <span class="film-card-title">${escapeHtml(film.title)}</span>
        <span class="film-card-meta">${film.duration_sec ? formatSec(film.duration_sec) : "—"} · ${film.size_mb ?? "—"} MB</span>
      `;
      btn.addEventListener("click", () => {
        State.lensOpts.activeFilmId = film.id;
        renderCinema();
      });
      dom.cinemaList.appendChild(btn);
    });

    if (dom.cinemaVideo.getAttribute("data-film-id") !== activeFilm.id) {
      dom.cinemaVideo.src = activeFilm.src;
      dom.cinemaVideo.setAttribute("data-film-id", activeFilm.id);
    }
    dom.cinemaCategory.textContent = activeFilm.category;
    dom.cinemaTitle.textContent = activeFilm.title;
    dom.cinemaDesc.textContent = activeFilm.description;
    dom.cinemaStats.innerHTML = `
      <span class="cinema-stat-chip">DUR ${activeFilm.duration_sec ? formatSec(activeFilm.duration_sec) : "—"}</span>
      <span class="cinema-stat-chip">${activeFilm.size_mb ?? "—"} MB</span>
      <span class="cinema-stat-chip">MP4 / H.264</span>
    `;
  }

  // =========================================================================
  // RIGHT FORENSIC INSPECTOR DRAWER (Section 3.4)
  // =========================================================================

  function renderHexagramMiniSvg(bits) {
    const b = Array.isArray(bits) && bits.length === 6 ? bits : [0, 0, 0, 0, 0, 0];
    let bars = "";
    for (let i = 0; i < 6; i++) {
      const y = 32 - i * 6;
      if (b[i]) {
        bars += `<rect x="2" y="${y}" width="36" height="3.5" fill="#C9A66B"/>`;
      } else {
        bars += `<rect x="2" y="${y}" width="15" height="3.5" fill="#8B95A5"/><rect x="23" y="${y}" width="15" height="3.5" fill="#8B95A5"/>`;
      }
    }
    return `<svg width="40" height="38" viewBox="0 0 40 38" xmlns="http://www.w3.org/2000/svg">${bars}</svg>`;
  }

  function renderInspector() {
    if (!State.selectedItem) {
      dom.inspectorDrawer.classList.add("collapsed");
      dom.inspectorEmpty.classList.remove("hidden");
      dom.inspectorContent.classList.add("hidden");
      return;
    }

    dom.inspectorDrawer.classList.remove("collapsed");
    dom.inspectorEmpty.classList.add("hidden");
    dom.inspectorContent.classList.remove("hidden");

    if (State.selectedItem.kind === "tombstone") {
      const t = TOMB_BY_UID.get(State.selectedItem.uid);
      if (!t) return;
      const run = RUN_BY_ID.get(t.run_id);
      const leg = TOMB_LEGEND_BY_ID.get(t.tombstone_class);

      dom.inspectorContent.innerHTML = `
        <div class="insp-header">
          <div class="insp-title-row">
            <span class="insp-card-id">${escapeHtml(t.card_id)}</span>
            <span class="insp-run-badge">${escapeHtml(run ? run.short_label : t.run_id)}</span>
            <span class="status-pill ghost">TOMBSTONE LACUNA</span>
          </div>
          <button class="insp-close" id="btn-close-insp" type="button" aria-label="Close Inspector">×</button>
        </div>
        <div class="tombstone-preview-box" id="tombstone-preview-box"></div>
        <div class="insp-section">
          <div class="insp-section-title">Epigraphic Conservation Record</div>
          <div class="kv-grid">
            <div class="kv-cell"><div class="kv-label">Slot Index</div><div class="kv-val">#${t.slot_index}</div></div>
            <div class="kv-cell"><div class="kv-label">Seal Class</div><div class="kv-val">${escapeHtml(leg ? leg.short : t.tombstone_class)}</div></div>
            <div class="kv-cell"><div class="kv-label">Source Video</div><div class="kv-val">${escapeHtml(t.video_id || "—")}</div></div>
            <div class="kv-cell"><div class="kv-label">Peak Time</div><div class="kv-val">${formatSec(t.peak_sec)}</div></div>
          </div>
        </div>
        <div class="conservation-note">
          <strong>1:1 Conservation Invariant:</strong> This slot is preserved as a vermilion epigraphic lacuna rather than silently deleted, ensuring <code>Surviving + Tombstones == Total Ingested</code> remains auditable at all times.
        </div>
      `;
      const previewSvg = svgEl("svg", { width: 120, height: 120, viewBox: "0 0 120 120" });
      renderTombstoneSeal(previewSvg, 16, 16, 88, 88, t.tombstone_class);
      document.getElementById("tombstone-preview-box").appendChild(previewSvg);
      document.getElementById("btn-close-insp").addEventListener("click", closeInspector);
      return;
    }

    const c = CARD_BY_UID.get(State.selectedItem.uid);
    if (!c) return;
    const run = RUN_BY_ID.get(c.run_id);

    const mediaSrc =
      State.inspectorMedia === "rubbing"
        ? c.rubbing_path
        : State.inspectorMedia === "locator"
        ? c.locator_path
        : c.card_path;

    const mediaHtml = mediaSrc
      ? `<img src="${escapeHtml(mediaSrc)}" alt="${escapeHtml(c.card_id)} ${escapeHtml(State.inspectorMedia)} view" />`
      : `<div style="color:#8B95A5;font-family:var(--font-mono);font-size:11px;padding:16px;text-align:center;">No ${escapeHtml(
          State.inspectorMedia
        )} plate available for this card.</div>`;

    const showTrans =
      c.paleography.english_translation &&
      c.paleography.english_translation.trim().toLowerCase() !== c.paleography.verbatim_text.trim().toLowerCase();

    // Cross-camera SIFT twin block
    let twinHtml = "";
    const linkedPairs = DATA.pairs.filter((p) => p.card_a_uid === c.uid || p.card_b_uid === c.uid);
    if (linkedPairs.length) {
      const p = linkedPairs[0];
      const twinUid = p.card_a_uid === c.uid ? p.card_b_uid : p.card_a_uid;
      const twinCard = CARD_BY_UID.get(twinUid);
      twinHtml = `
        <div class="insp-section">
          <div class="insp-section-title">Cross-Camera SIFT Homography Twin</div>
          <div class="twin-card">
            <div class="twin-header">
              <span>${escapeHtml(p.pair_id)} · ${p.subimage_inliers} SIFT inliers</span>
              <span>${escapeHtml(p.classification.replace("CONFIRMED_", ""))}</span>
            </div>
            <div class="twin-evidence">${escapeHtml(truncate(p.forensic_evidence, 220))}</div>
            ${
              twinCard
                ? `<button class="twin-jump-btn" id="btn-jump-twin" data-uid="${escapeHtml(twinUid)}" type="button">Jump to Twin (${escapeHtml(
                    twinCard.card_id
                  )}) →</button>`
                : ""
            }
          </div>
        </div>
      `;
    }

    const ytUrl = c.video_id ? `https://www.youtube.com/watch?v=${encodeURIComponent(c.video_id)}&t=${Math.floor(c.peak_sec)}s` : null;

    dom.inspectorContent.innerHTML = `
      <div class="insp-header">
        <div class="insp-title-row">
          <span class="insp-card-id">${escapeHtml(c.card_id)}</span>
          <span class="insp-run-badge">${escapeHtml(run ? run.short_label : c.run_id)}</span>
          <span class="status-pill ${c.is_ghost_sign ? "ghost" : "survivor"}">${c.is_ghost_sign ? "GHOST SIGN" : "BROADCAST SURVIVOR"}</span>
        </div>
        <button class="insp-close" id="btn-close-insp" type="button" aria-label="Close Inspector">×</button>
      </div>

      <div class="media-tabs" role="tablist">
        <button class="media-tab ${State.inspectorMedia === "card" ? "active" : ""}" data-media="card" type="button">Rectified Card</button>
        <button class="media-tab ${State.inspectorMedia === "rubbing" ? "active" : ""}" data-media="rubbing" type="button">Rubbing (R)</button>
        <button class="media-tab ${State.inspectorMedia === "locator" ? "active" : ""}" data-media="locator" type="button">Frosted Locator</button>
      </div>

      <div class="media-frame">${mediaHtml}</div>
      <div class="media-caption">
        ${c.card_w}×${c.card_h}px · tilt ${c.tilt_deg}° · SAM IoU ${c.sam_iou} · excised faces: ${c.excised_bystander_faces} · live leaks: 0
      </div>

      <div class="insp-section">
        <div class="insp-section-title">Verbatim Transcription &amp; Paleography</div>
        <div class="verbatim-box">
          ${escapeHtml(c.paleography.verbatim_text || "[Illegible / No Text]")}
          ${showTrans ? `<div class="translation-box">${escapeHtml(c.paleography.english_translation)}</div>` : ""}
        </div>
        <div class="kv-grid">
          <div class="kv-cell"><div class="kv-label">Substrate</div><div class="kv-val">${escapeHtml(c.paleography.substrate_material)}</div></div>
          <div class="kv-cell"><div class="kv-label">Language</div><div class="kv-val">${escapeHtml(c.paleography.language_mode)}</div></div>
          <div class="kv-cell"><div class="kv-label">Barthes Register</div><div class="kv-val">${escapeHtml(c.paleography.barthes_register)}</div></div>
          <div class="kv-cell"><div class="kv-label">Handmade Punctum</div><div class="kv-val">${c.paleography.is_handmade ? "YES · Handmade" : "NO · Printed"}</div></div>
        </div>
      </div>

      <div class="insp-section">
        <div class="insp-section-title">Sensitometry, Luopan &amp; Spatial Manifold</div>
        <div class="hex-row">
          ${renderHexagramMiniSvg(c.luopan_hexagram.bits_b0_to_b5)}
          <div>
            <div class="kv-val">${escapeHtml(c.luopan_hexagram.trigram_pair)} · Hex #${c.luopan_hexagram.hex_index_0_63} (${escapeHtml(
      c.luopan_hexagram.binary_str
    )})</div>
            <div class="kv-label" style="margin-top:3px;">Zone ${c.sensitometry.zone_0_10} · L* ${c.sensitometry.l_star_median} · ${escapeHtml(
      c.sensitometry.five_ink_class
    )}</div>
            <div class="kv-label" style="margin-top:2px;">Spine s=${c.spatial_manifold.s_route_0_1.toFixed(3)} · Depth Plane Z${
      c.spatial_manifold.multiplane_z_layer
    }</div>
          </div>
        </div>
      </div>

      ${twinHtml}

      <div class="insp-section">
        <div class="insp-section-title">Farocki View-Asymmetry &amp; Provenance</div>
        <div class="kv-grid">
          <div class="kv-cell"><div class="kv-label">Channel</div><div class="kv-val">${escapeHtml(c.source_channel)}</div></div>
          <div class="kv-cell"><div class="kv-label">Views / Asymmetry</div><div class="kv-val">${formatViews(c.source_views)} (${c.view_asymmetry_ratio}×)</div></div>
          <div class="kv-cell"><div class="kv-label">Modality</div><div class="kv-val">${escapeHtml(c.source_modality)}</div></div>
          <div class="kv-cell"><div class="kv-label">Sighting Peak</div><div class="kv-val">${formatSec(c.peak_sec)} (${c.duration_sec}s)</div></div>
        </div>
        ${
          ytUrl
            ? `<a class="yt-link-btn" href="${ytUrl}" target="_blank" rel="noopener noreferrer">Open YouTube @ ${formatSec(c.peak_sec)} ↗</a>`
            : ""
        }
      </div>
    `;

    document.getElementById("btn-close-insp").addEventListener("click", closeInspector);
    dom.inspectorContent.querySelectorAll(".media-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        State.inspectorMedia = btn.getAttribute("data-media");
        renderInspector();
      });
    });
    const twinBtn = document.getElementById("btn-jump-twin");
    if (twinBtn) {
      twinBtn.addEventListener("click", () => {
        selectItem("card", twinBtn.getAttribute("data-uid"));
      });
    }
  }

  function selectItem(kind, uid) {
    State.selectedItem = { kind, uid };
    renderInspector();
    renderStage();
  }

  function closeInspector() {
    State.selectedItem = null;
    renderInspector();
    renderStage();
  }

  // =========================================================================
  // LOSSLESS NATIVE <SVG> EXPORT (XMLSerializer — Zero Raster Wrapper)
  // =========================================================================

  function exportActiveSvg() {
    if (State.activeLens === "cinema") return;
    const { W, H } = getStageDims();
    const clone = dom.stageSvg.cloneNode(true);
    clone.setAttribute("xmlns", SVG_NS);
    clone.setAttribute("xmlns:xlink", XLINK_NS);
    const pal = getPalette();
    // Inject explicit background rect so exported SVG matches Xuan/Stone ground
    const bgRect = document.createElementNS(SVG_NS, "rect");
    bgRect.setAttribute("x", "0");
    bgRect.setAttribute("y", "0");
    bgRect.setAttribute("width", String(W));
    bgRect.setAttribute("height", String(H));
    bgRect.setAttribute("fill", pal.bg);
    clone.insertBefore(bgRect, clone.firstChild);

    const serializer = new XMLSerializer();
    const svgStr = '<?xml version="1.0" encoding="UTF-8"?>\n' + serializer.serializeToString(clone);
    const blob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `scion_${State.activeLens}_${State.scope}_${State.activeRunId}.svg`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // =========================================================================
  // MASTER RENDER LOOP
  // =========================================================================

  function setScope(nextScope) {
    State.scope = nextScope === "asian_hate" ? "asian_hate" : "all";
    State.activeRunId = "ALL";
    resetViewport();
    renderAll();
  }

  function renderScopeToggle() {
    const isAh = State.scope === "asian_hate";
    if (dom.btnScopeAll) {
      dom.btnScopeAll.classList.toggle("active", !isAh);
      dom.btnScopeAll.setAttribute("aria-pressed", String(!isAh));
    }
    if (dom.btnScopeAsianHate) {
      dom.btnScopeAsianHate.classList.toggle("active", isAh);
      dom.btnScopeAsianHate.setAttribute("aria-pressed", String(isAh));
    }
    if (dom.scopeCountAll) {
      const gc = DATA.global_conservation;
      dom.scopeCountAll.textContent = `${DATA.runs.length} · ${gc.canonical_ingest_total}`;
    }
    if (dom.scopeCountAh && DATA.asian_hate_conservation) {
      const ah = DATA.asian_hate_conservation;
      dom.scopeCountAh.textContent = `2021+2026 · ${ah.canonical_ingest_total}`;
    }
  }

  function renderCorridorPills() {
    dom.corridorPills.innerHTML = "";
    const scopedRuns = State.scope === "asian_hate" ? DATA.runs.filter((r) => ASIAN_HATE_RUN_IDS.has(r.run_id)) : DATA.runs;
    const scopedSurv = scopedRuns.reduce((s, r) => s + r.conservation.surviving_verified_signs, 0);

    const allBtn = document.createElement("button");
    allBtn.type = "button";
    allBtn.className = `corridor-pill ${State.activeRunId === "ALL" ? "active" : ""}`;
    allBtn.innerHTML = `<span>${State.scope === "asian_hate" ? "2021 + 2026 FUSED" : "ALL 6 CORRIDORS"}</span><span class="pill-count">${scopedSurv}</span>`;
    allBtn.addEventListener("click", () => {
      State.activeRunId = "ALL";
      renderAll();
    });
    dom.corridorPills.appendChild(allBtn);

    scopedRuns.forEach((run) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `corridor-pill ${State.activeRunId === run.run_id ? "active" : ""}`;
      btn.innerHTML = `<span>${escapeHtml(run.short_label)}</span><span class="pill-count">${run.conservation.surviving_verified_signs}</span>`;
      btn.addEventListener("click", () => {
        State.activeRunId = run.run_id;
        renderAll();
      });
      dom.corridorPills.appendChild(btn);
    });
  }

  function renderTopbarAndFooter(corpus) {
    const c = corpus.conservation;
    const S = c.surviving_verified_signs;
    const T = c.tombstone_lacunae_total;
    const N = c.canonical_ingest_total;
    const holds = S + T === N;

    dom.conservationBadge.classList.toggle("error", !holds);
    dom.conservationText.textContent = `${S}+${T}==${N} · 0 FACES (${holds ? "100%" : "ERR"})`;
    if (dom.mobileConsPill) {
      dom.mobileConsPill.textContent = `${S}+${T}==${N}`;
    }
    if (dom.obsSteleBarcode) {
      const survRatio = S / Math.max(1, N);
      let html = "";
      for (let i = 0; i < 108; i++) {
        const isSurv = ((i * 37) % 100) / 100 < survRatio;
        html += `<span class="bc-sq ${isSurv ? "surv" : "tomb"}"></span>`;
      }
      dom.obsSteleBarcode.innerHTML = html;
    }

    const ghosts = corpus.cards.filter((x) => x.is_ghost_sign).length;
    const survs = corpus.cards.length - ghosts;
    const gPct = corpus.cards.length ? ((100 * ghosts) / corpus.cards.length).toFixed(1) : "0.0";

    if (State.broadcastFilter) {
      dom.farockiPill.classList.remove("hidden");
      dom.farockiPill.textContent = `SEALED: ${ghosts} (${gPct}%) · SURV: ${survs}`;
    } else {
      dom.farockiPill.classList.add("hidden");
    }

    dom.btnBroadcastFilter.setAttribute("aria-pressed", String(State.broadcastFilter));

    const surf = getResolvedSurface();
    dom.canvasToneLabel.textContent = surf === "xuan" ? "XUAN" : "STONE";
    dom.btnCanvasTone.setAttribute("aria-pressed", String(surf !== "xuan"));
    dom.btnExportSvg.disabled = State.activeLens === "cinema" || State.stageMode === "cardwall";
    dom.btnExportSvg.style.opacity = dom.btnExportSvg.disabled ? "0.45" : "1";

    dom.btnResetFilters.classList.toggle("hidden", !hasAnyFilterActive());

    const films = getScopedFilms();
    if (dom.railFilmCount) {
      dom.railFilmCount.textContent = `${films.length} SCION films (${State.scope === "asian_hate" ? "Asian Hate" : "All"})`;
    }

    const matchedCards = corpus.cards.filter(matchesCardFilters).length;
    const meta = LENS_META[State.activeLens];
    const scopeLabel =
      State.activeRunId === "ALL"
        ? State.scope === "asian_hate"
          ? "ASIAN HATE ONLY (2021+2026)"
          : `ALL ${DATA.runs.length} CORRIDORS`
        : RUN_BY_ID.get(State.activeRunId)?.short_label;
    dom.footerTelemetry.textContent =
      `${meta.title} · Scope: ${scopeLabel} · ` +
      `Matched: ${matchedCards}/${corpus.cards.length} signs · Sealed+Surviving: ${ghosts}+${survs}==${corpus.cards.length}`;
  }

  function renderStage() {
    const corpus = getActiveCorpus();
    const isCinema = State.activeLens === "cinema";
    const isCardWall = !isCinema && State.stageMode === "cardwall";

    dom.svgStageWrap.classList.toggle("hidden", isCinema || isCardWall);
    dom.cinemaStage.classList.toggle("hidden", !isCinema);
    if (dom.cardWallStage) dom.cardWallStage.classList.toggle("hidden", !isCardWall);
    if (dom.mobileStageHeader) dom.mobileStageHeader.classList.toggle("hidden", isCinema);

    if (dom.btnModeDiagram && dom.btnModeCardwall) {
      dom.btnModeDiagram.classList.toggle("active", !isCardWall);
      dom.btnModeDiagram.setAttribute("aria-pressed", String(!isCardWall));
      dom.btnModeCardwall.classList.toggle("active", isCardWall);
      dom.btnModeCardwall.setAttribute("aria-pressed", String(isCardWall));
    }

    if (isCinema) {
      renderCinema();
      renderTopbarAndFooter(corpus);
      return;
    }

    if (isCardWall) {
      renderCardWall(corpus);
      renderTopbarAndFooter(corpus);
      return;
    }

    // Apply Xuan Paper vs Lithic Stone surface class
    const surf = getResolvedSurface();
    dom.svgStageWrap.classList.remove("surface-xuan", "surface-stone", "surface-stele-black");
    dom.svgStageWrap.classList.add(`surface-${surf}`);

    // Set responsive portrait-native viewBox on mobile vs desktop
    const dims = getStageDims();
    dom.stageSvg.setAttribute("viewBox", `0 0 ${dims.W} ${dims.H}`);

    // Clear and rebuild native SVG DOM
    dom.stageSvg.innerHTML = "";
    const rootG = svgEl("g", { id: "viewport-root" }, dom.stageSvg);
    const pal = getPalette();

    const tier3 = window.SCION_TIER3_RENDERERS || {};
    const tier3Ctx = {
      svgEl,
      truncate,
      matchesCardFilters,
      State,
      FAMILY_LABELS,
      FAMILY_COLORS,
      showTooltip,
      hideTooltip,
      selectItem,
      bindCardInteraction,
      bindTombstoneInteraction,
      dims,
    };

    switch (State.activeLens) {
      case "mnemosyne":
        renderMnemosyne(rootG, corpus, pal);
        break;
      case "luopan":
        renderLuopan(rootG, corpus, pal);
        break;
      case "stele":
        renderStele(rootG, corpus, pal);
        break;
      case "bisheng":
        renderBisheng(rootG, corpus, pal);
        break;
      case "strata":
        renderStrata(rootG, corpus, pal);
        break;
      case "alluvial":
        renderAlluvial(rootG, corpus, pal);
        break;
      case "multiplane":
        renderMultiplane(rootG, corpus, pal);
        break;
      case "zone":
        renderZone(rootG, corpus, pal);
        break;
      case "hilbert":
        renderHilbert(rootG, corpus, pal);
        break;
      case "polar_chord":
      case "adjacency_mirror":
      case "jingluo_meridian":
      case "ortho_contour":
      case "shanmian_fan":
      case "weiqi_liberty":
        if (typeof tier3[State.activeLens] === "function") {
          tier3[State.activeLens](rootG, corpus, pal, tier3Ctx);
        }
        break;
    }

    applyViewportTransform(rootG);
    renderLensSubcontrols();
    renderTopbarAndFooter(corpus);
  }

  function renderAll() {
    renderScopeToggle();
    renderCorridorPills();
    dom.lensButtons.forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-lens") === State.activeLens);
    });
    dom.mobileLensPills.forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-lens") === State.activeLens);
    });
    renderStage();
    renderInspector();
  }

  // =========================================================================
  // EVENT WIRING & KEYBOARD SHORTCUTS (Section 3.6)
  // =========================================================================

  if (dom.btnScopeAll) dom.btnScopeAll.addEventListener("click", () => setScope("all"));
  if (dom.btnScopeAsianHate) dom.btnScopeAsianHate.addEventListener("click", () => setScope("asian_hate"));
  if (dom.obsSteleBarcode) {
    dom.obsSteleBarcode.addEventListener("click", () => {
      State.activeLens = "stele";
      State.stageMode = "diagram";
      resetViewport();
      renderAll();
    });
  }

  if (dom.btnModeDiagram) {
    dom.btnModeDiagram.addEventListener("click", () => {
      State.stageMode = "diagram";
      renderStage();
    });
  }
  if (dom.btnModeCardwall) {
    dom.btnModeCardwall.addEventListener("click", () => {
      State.stageMode = "cardwall";
      renderStage();
    });
  }

  dom.lensButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      State.activeLens = btn.getAttribute("data-lens");
      if (State.activeLens !== "cinema") State.stageMode = "diagram";
      resetViewport();
      renderAll();
    });
  });

  dom.mobileLensPills.forEach((btn) => {
    btn.addEventListener("click", () => {
      State.activeLens = btn.getAttribute("data-lens");
      if (State.activeLens !== "cinema") State.stageMode = "diagram";
      resetViewport();
      renderAll();
    });
  });

  if (dom.btnMobileFilters) {
    dom.btnMobileFilters.addEventListener("click", () => {
      const open = dom.seamBar.classList.toggle("mobile-open");
      dom.btnMobileFilters.setAttribute("aria-pressed", String(open));
    });
  }

  if (dom.btnDismissHint && dom.onboardingHint) {
    dom.btnDismissHint.addEventListener("click", () => {
      dom.onboardingHint.classList.add("hidden");
    });
  }

  dom.btnBroadcastFilter.addEventListener("click", () => {
    State.broadcastFilter = !State.broadcastFilter;
    renderStage();
  });

  dom.btnCanvasTone.addEventListener("click", () => {
    const cur = getResolvedSurface();
    State.canvasTone = cur === "xuan" ? "stone" : "xuan";
    renderStage();
  });

  dom.btnExportSvg.addEventListener("click", exportActiveSvg);

  dom.searchInput.addEventListener("input", () => {
    State.searchQuery = dom.searchInput.value;
    renderStage();
  });

  dom.facetPills.forEach((pill) => {
    pill.addEventListener("click", () => {
      const key = pill.getAttribute("data-facet");
      State.facets[key] = !State.facets[key];
      pill.setAttribute("aria-pressed", String(State.facets[key]));
      renderStage();
    });
  });

  dom.tombstoneSelect.addEventListener("change", () => {
    State.facets.tombstoneClass = dom.tombstoneSelect.value;
    renderStage();
  });

  dom.btnResetFilters.addEventListener("click", () => {
    State.searchQuery = "";
    dom.searchInput.value = "";
    State.facets = { handmade: false, bilingual: false, paired: false, survivor: false, ghost: false, tombstoneClass: "ALL" };
    dom.facetPills.forEach((p) => p.setAttribute("aria-pressed", "false"));
    dom.tombstoneSelect.value = "ALL";
    State.spineScrubber.enabled = false;
    dom.btnSpineToggle.setAttribute("aria-pressed", "false");
    renderStage();
  });

  dom.btnSpineToggle.addEventListener("click", () => {
    State.spineScrubber.enabled = !State.spineScrubber.enabled;
    dom.btnSpineToggle.setAttribute("aria-pressed", String(State.spineScrubber.enabled));
    renderStage();
  });

  dom.spineSlider.addEventListener("input", () => {
    State.spineScrubber.center = parseFloat(dom.spineSlider.value);
    dom.spineReadout.textContent = State.spineScrubber.center.toFixed(2);
    if (!State.spineScrubber.enabled) {
      State.spineScrubber.enabled = true;
      dom.btnSpineToggle.setAttribute("aria-pressed", "true");
    }
    renderStage();
  });

  dom.btnZoomIn.addEventListener("click", () => zoomBy(1.2));
  dom.btnZoomOut.addEventListener("click", () => zoomBy(0.83));
  dom.btnZoomReset.addEventListener("click", resetViewport);

  // Re-render cleanly when crossing mobile/desktop breakpoint
  let lastMobileState = isMobileViewport();
  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      const curMobile = isMobileViewport();
      if (curMobile !== lastMobileState) {
        lastMobileState = curMobile;
        resetViewport();
        renderStage();
      }
    }, 120);
  });

  // Global keyboard shortcuts (suppressed when typing inside input/select)
  const KEY_TO_LENS = {
    "1": "mnemosyne",
    "2": "luopan",
    "3": "stele",
    "4": "bisheng",
    "5": "strata",
    "6": "alluvial",
    "7": "multiplane",
    "8": "zone",
    "9": "hilbert",
    q: "polar_chord",
    Q: "polar_chord",
    w: "adjacency_mirror",
    W: "adjacency_mirror",
    e: "jingluo_meridian",
    E: "jingluo_meridian",
    a: "ortho_contour",
    A: "ortho_contour",
    s: "shanmian_fan",
    S: "shanmian_fan",
    d: "weiqi_liberty",
    D: "weiqi_liberty",
    "0": "cinema",
  };

  window.addEventListener("keydown", (e) => {
    const tag = (e.target && e.target.tagName) || "";
    const isTyping = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";

    if (e.key === "Escape") {
      if (isTyping) {
        e.target.blur();
      } else if (State.selectedItem) {
        closeInspector();
      } else if (hasAnyFilterActive()) {
        dom.btnResetFilters.click();
      }
      return;
    }

    if (isTyping) return;

    if (KEY_TO_LENS[e.key]) {
      State.activeLens = KEY_TO_LENS[e.key];
      if (State.activeLens !== "cinema") State.stageMode = "diagram";
      resetViewport();
      renderAll();
    } else if (e.key === "f" || e.key === "F") {
      State.broadcastFilter = !State.broadcastFilter;
      renderStage();
    } else if (e.key === "t" || e.key === "T") {
      const cur = getResolvedSurface();
      State.canvasTone = cur === "xuan" ? "stone" : "xuan";
      renderStage();
    } else if (e.key === "/") {
      e.preventDefault();
      dom.searchInput.focus();
    } else if ((e.key === "r" || e.key === "R") && State.selectedItem && State.selectedItem.kind === "card") {
      State.inspectorMedia = State.inspectorMedia === "rubbing" ? "card" : "rubbing";
      renderInspector();
    } else if (e.key === "+" || e.key === "=") {
      zoomBy(1.2);
    } else if (e.key === "-") {
      zoomBy(0.83);
    } else if (e.key === "h" || e.key === "H") {
      resetViewport();
    }
  });

  // Expose debug hook for automated verification
  window.__SCION_OBSERVATORY__ = {
    state: State,
    setScope,
    setStageMode(mode) {
      State.stageMode = mode === "cardwall" ? "cardwall" : "diagram";
      renderStage();
    },
    selectLens(lens) {
      State.activeLens = lens;
      if (lens !== "cinema") State.stageMode = "diagram";
      resetViewport();
      renderAll();
    },
    selectRun(runId) {
      State.activeRunId = runId;
      renderAll();
    },
    setBroadcastFilter(on) {
      State.broadcastFilter = Boolean(on);
      renderStage();
    },
    selectItem,
    exportSvgString() {
      const clone = dom.stageSvg.cloneNode(true);
      clone.setAttribute("xmlns", SVG_NS);
      return new XMLSerializer().serializeToString(clone);
    },
  };

  // Init (support optional URL query params AND #cinema hash for deep-linking)
  const params = new URLSearchParams(window.location.search);
  const hashVal = (window.location.hash || "").replace(/^#/, "").toLowerCase();
  if (hashVal && LENS_META[hashVal]) State.activeLens = hashVal;
  const qScope = (params.get("scope") || "").toLowerCase();
  if (qScope === "asian_hate") State.scope = "asian_hate";
  const qLens = params.get("lens");
  if (qLens && LENS_META[qLens]) State.activeLens = qLens;
  const qMode = (params.get("mode") || "").toLowerCase();
  if (qMode === "cardwall") State.stageMode = "cardwall";
  const qRun = params.get("run");
  if (qRun && (qRun === "ALL" || RUN_BY_ID.has(qRun))) State.activeRunId = qRun;
  if (params.get("filter") === "1") State.broadcastFilter = true;
  const qSel = params.get("select");
  if (qSel === "first" && DATA.cards.length) {
    const preferred = DATA.cards.find((c) => c.paired_card_uids.length > 0) || DATA.cards[0];
    State.selectedItem = { kind: "card", uid: preferred.uid };
  } else if (qSel && CARD_BY_UID.has(qSel)) {
    State.selectedItem = { kind: "card", uid: qSel };
  }

  renderAll();
})();
