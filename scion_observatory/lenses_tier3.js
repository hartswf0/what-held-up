/* ==========================================================================
   SCION OBSERVATORY — Tier 3 Topological & Relational Native-<svg> Lenses
   6 New SCION Renderers:
     10. SCION-POLAR-CHORD       (polar_chord)
     11. SCION-ADJACENCY-MIRROR  (adjacency_mirror)
     12. SCION-JINGLUO-MERIDIAN  (jingluo_meridian)
     13. SCION-ORTHO-CONTOUR     (ortho_contour)
     14. SCION-SHANMIAN-FAN      (shanmian_fan)
     15. SCION-WEIQI-LIBERTY     (weiqi_liberty)
   Full Desktop (1200x760) + Portrait-Native Mobile (600x760) Rendering
   ========================================================================== */

(() => {
  "use strict";

  function polarToXY(cx, cy, r, angleRad) {
    return { x: cx + Math.cos(angleRad) * r, y: cy + Math.sin(angleRad) * r };
  }

  function describeArcPath(cx, cy, rInner, rOuter, startAngle, endAngle) {
    const p1 = polarToXY(cx, cy, rOuter, startAngle);
    const p2 = polarToXY(cx, cy, rOuter, endAngle);
    const p3 = polarToXY(cx, cy, rInner, endAngle);
    const p4 = polarToXY(cx, cy, rInner, startAngle);
    const largeArc = endAngle - startAngle > Math.PI ? 1 : 0;
    return [
      `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`,
      `A ${rOuter.toFixed(1)} ${rOuter.toFixed(1)} 0 ${largeArc} 1 ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`,
      `L ${p3.x.toFixed(1)} ${p3.y.toFixed(1)}`,
      `A ${rInner.toFixed(1)} ${rInner.toFixed(1)} 0 ${largeArc} 0 ${p4.x.toFixed(1)} ${p4.y.toFixed(1)}`,
      "Z",
    ].join(" ");
  }

  // =========================================================================
  // LENS 10: SCION-POLAR-CHORD (Circular Astrolabe & Provenance Chords)
  // =========================================================================
  function renderPolarChord(root, corpus, pal, ctx) {
    const { svgEl, truncate, matchesCardFilters, State, FAMILY_LABELS, FAMILY_COLORS, showTooltip, hideTooltip, selectItem, dims } = ctx;
    const { W, H, mobile } = dims;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? "POLAR CHORD · Astrolabe" : "POLAR CHORD ASTROLABE · Corridor × Theme Provenance Ring";

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "Tap any arc or chord to inspect linked SignCards"
      : "Top arcs: Protest Corridors / Sources · Bottom arcs: Slogan Families · Interior Bezier chords trace verified provenance";

    const cx = mobile ? W / 2 : 600;
    const cy = mobile ? 388 : 408;
    const rOuter = mobile ? 148 : 272;
    const rInner = mobile ? 124 : 242;
    const rChord = rInner - 5;

    const filtered = corpus.cards.filter(matchesCardFilters);
    const activeCards = filtered.length ? filtered : corpus.cards;
    const total = Math.max(1, activeCards.length);

    // Outer astrolabe degree ring
    svgEl("circle", { cx, cy, r: rOuter + 12, fill: "none", stroke: pal.grid, "stroke-width": 1, "stroke-dasharray": "3,4" }, root);
    for (let i = 0; i < 36; i++) {
      const a = (i * Math.PI * 2) / 36;
      const p1 = polarToXY(cx, cy, rOuter + 4, a);
      const p2 = polarToXY(cx, cy, rOuter + (i % 3 === 0 ? 12 : 8), a);
      svgEl("line", { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y, stroke: pal.grid, "stroke-width": i % 3 === 0 ? 1.2 : 0.7 }, root);
    }

    // Build top-half groups (corridors if >1 run, else modalities/channels)
    let leftGroups = [];
    if (corpus.runs.length > 1) {
      leftGroups = corpus.runs
        .map((r, i) => ({
          id: r.run_id,
          label: r.short_label,
          cards: activeCards.filter((c) => c.run_id === r.run_id),
          color: ["#C9A66B", "#B22222", "#3E8E68", "#4A7C9B", "#8D6A9F", "#D48A42"][i % 6],
        }))
        .filter((g) => g.cards.length > 0);
    } else {
      const modMap = new Map();
      for (const c of activeCards) {
        const k = c.survived_to_broadcast_or_thumbnail ? "Broadcast Survivor" : c.paleography.is_handmade ? "Handmade Street" : "Printed Street";
        if (!modMap.has(k)) modMap.set(k, []);
        modMap.get(k).push(c);
      }
      const modColors = { "Broadcast Survivor": pal.jade, "Handmade Street": pal.ochre, "Printed Street": pal.cobalt };
      leftGroups = Array.from(modMap.entries()).map(([k, cards]) => ({
        id: k,
        label: k,
        cards,
        color: modColors[k] || pal.ochre,
      }));
    }

    // Build bottom-half groups (slogan families)
    const famMap = new Map();
    for (const c of activeCards) {
      if (!famMap.has(c.slogan_family)) famMap.set(c.slogan_family, []);
      famMap.get(c.slogan_family).push(c);
    }
    const rightGroups = Array.from(famMap.entries())
      .sort((a, b) => b[1].length - a[1].length)
      .slice(0, mobile ? 6 : 8)
      .map(([id, cards]) => ({
        id,
        label: FAMILY_LABELS[id] || id,
        cards,
        color: FAMILY_COLORS[id] || pal.ochre,
      }));

    // Assign angular spans: top semicircle [-PI + 0.14, -0.14], bottom semicircle [0.14, PI - 0.14]
    function layoutHalf(groups, startA, endA, gap) {
      const sum = Math.max(1, groups.reduce((acc, g) => acc + g.cards.length, 0));
      const usable = endA - startA - gap * Math.max(0, groups.length - 1);
      let cur = startA;
      return groups.map((g) => {
        const span = Math.max(0.08, (g.cards.length / sum) * usable);
        const out = { ...g, a0: cur, a1: cur + span, aMid: cur + span / 2, cursor: cur };
        cur += span + gap;
        return out;
      });
    }

    const topArcs = layoutHalf(leftGroups, -Math.PI + 0.14, -0.14, 0.045);
    const botArcs = layoutHalf(rightGroups, 0.14, Math.PI - 0.14, 0.045);

    // Interior ink-wash mountain ridge density silhouette (SCION-POLAR-CHORD spec)
    const ridgePts = [];
    const bins = 48;
    for (let i = 0; i < bins; i++) {
      const ang = (i / bins) * Math.PI * 2;
      const wave = 12 + Math.abs(Math.sin(ang * 3.0 + total * 0.1)) * 22 + Math.abs(Math.cos(ang * 5.0)) * 10;
      const pt = polarToXY(cx, cy, rInner - wave, ang);
      ridgePts.push(`${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    }
    svgEl("polygon", {
      points: ridgePts.join(" "),
      fill: pal.isLight ? "rgba(28,25,23,0.06)" : "rgba(255,255,255,0.04)",
      stroke: pal.grid,
      "stroke-width": 0.9,
    }, root);

    const chordsLayer = svgEl("g", { id: "polar-chords" }, root);
    const arcsLayer = svgEl("g", { id: "polar-arcs" }, root);

    // Draw quadratic Bezier provenance chords
    for (const ta of topArcs) {
      for (const ba of botArcs) {
        const shared = ta.cards.filter((c) => c.slogan_family === ba.id);
        if (!shared.length) continue;
        const ghostCnt = shared.filter((c) => c.is_ghost_sign).length;
        const w1 = (shared.length / Math.max(1, ta.cards.length)) * (ta.a1 - ta.a0);
        const w2 = (shared.length / Math.max(1, ba.cards.length)) * (ba.a1 - ba.a0);
        const a1s = ta.cursor;
        const a1e = Math.min(ta.a1, ta.cursor + w1);
        const a2s = ba.cursor;
        const a2e = Math.min(ba.a1, ba.cursor + w2);
        ta.cursor = a1e;
        ba.cursor = a2e;

        const p1 = polarToXY(cx, cy, rChord, a1s);
        const p2 = polarToXY(cx, cy, rChord, a1e);
        const p3 = polarToXY(cx, cy, rChord, a2e);
        const p4 = polarToXY(cx, cy, rChord, a2s);

        const isCrimson = State.broadcastFilter && ghostCnt > shared.length / 2;
        const fill = isCrimson ? pal.cinnabarBright : ba.color;
        const d = [
          `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`,
          `A ${rChord} ${rChord} 0 0 1 ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`,
          `Q ${cx} ${cy} ${p3.x.toFixed(1)} ${p3.y.toFixed(1)}`,
          `A ${rChord} ${rChord} 0 0 1 ${p4.x.toFixed(1)} ${p4.y.toFixed(1)}`,
          `Q ${cx} ${cy} ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`,
          "Z",
        ].join(" ");

        const chordEl = svgEl("path", {
          d,
          fill,
          opacity: isCrimson ? 0.56 : 0.34,
          stroke: fill,
          "stroke-width": 0.6,
          class: "svg-node",
        }, chordsLayer);

        chordEl.addEventListener("click", (e) => {
          e.stopPropagation();
          selectItem("card", shared[0].uid);
        });
        chordEl.addEventListener("mousemove", (e) => {
          showTooltip(
            e,
            `${ta.label} ↔ ${ba.label}`,
            `${shared.length} verified SignCards (${ghostCnt} ghost-erased)`,
            `Click to inspect exemplar ${shared[0].card_id}`
          );
        });
        chordEl.addEventListener("mouseleave", hideTooltip);
      }
    }

    // Draw outer ring arcs & crisp non-overlapping labels
    const allArcs = [...topArcs, ...botArcs];
    allArcs.forEach((arc) => {
      const g = svgEl("g", { class: "svg-node" }, arcsLayer);
      svgEl("path", {
        class: "node-frame",
        d: describeArcPath(cx, cy, rInner, rOuter, arc.a0, arc.a1),
        fill: arc.color,
        stroke: pal.bg,
        "stroke-width": 1.6,
        opacity: 0.92,
      }, g);

      const lblR = rOuter + (mobile ? 14 : 24);
      const lp = polarToXY(cx, cy, lblR, arc.aMid);
      const anchor = Math.cos(arc.aMid) > 0.25 ? "start" : Math.cos(arc.aMid) < -0.25 ? "end" : "middle";
      svgEl("text", {
        x: lp.x,
        y: lp.y + 4,
        "text-anchor": anchor,
        fill: pal.ink,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 12.5 : 10.5,
        "font-weight": 700,
      }, g).textContent = `${truncate(arc.label, mobile ? 10 : 18)} (${arc.cards.length})`;

      g.addEventListener("click", (e) => {
        e.stopPropagation();
        if (arc.cards.length) selectItem("card", arc.cards[0].uid);
      });
      g.addEventListener("mousemove", (e) => {
        const ghosts = arc.cards.filter((c) => c.is_ghost_sign).length;
        showTooltip(e, arc.label, `${arc.cards.length} SignCards · ${ghosts} Ghost-Erased`, "Click to inspect exemplar card");
      });
      g.addEventListener("mouseleave", hideTooltip);
    });

    // Center astrolabe medallion
    svgEl("circle", { cx, cy, r: mobile ? 44 : 52, fill: pal.bg, stroke: pal.cinnabar, "stroke-width": 1.6, opacity: 0.94 }, root);
    svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", fill: pal.ink, "font-family": "var(--font-serif)", "font-size": mobile ? 15 : 14, "font-weight": 700 }, root).textContent =
      "渾天 · CHORD";
    svgEl("text", { x: cx, y: cy + 16, "text-anchor": "middle", fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10 }, root).textContent =
      `${activeCards.length} SIGNS`;

    // Bottom legend / telemetry
    if (mobile) {
      svgEl("text", { x: 18, y: 706, fill: pal.ochre, "font-family": "ui-monospace, monospace", "font-size": 13.5, "font-weight": 700 }, root).textContent =
        "TOP RING: CORRIDORS / SOURCES";
      svgEl("text", { x: 18, y: 728, fill: pal.cinnabarBright, "font-family": "ui-monospace, monospace", "font-size": 13.5, "font-weight": 700 }, root).textContent =
        "BOTTOM RING: SLOGAN FAMILIES";
    }
  }

  // =========================================================================
  // LENS 11: SCION-ADJACENCY-MIRROR (Bilateral Water-Mirror Co-Occurrence)
  // =========================================================================
  function renderAdjacencyMirror(root, corpus, pal, ctx) {
    const { svgEl, truncate, matchesCardFilters, State, FAMILY_LABELS, showTooltip, hideTooltip, selectItem, dims } = ctx;
    const { W, H, mobile } = dims;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? "ADJACENCY MIRROR · Matrix" : "ADJACENCY MIRROR · Bilateral Co-Occurrence & Erasure Water-Reflection";

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "Upper: Ink Co-occurrence · Lower: Cinnabar Erasure Mirror"
      : "Upper Triangle: Total Co-Occurrence Sumi Wash · 45° Crimson Waterline: Diagonal Tombstones · Lower Triangle: Ghost-Erasure Asymmetry Mirror";

    const filtered = corpus.cards.filter(matchesCardFilters);
    const activeCards = filtered.length ? filtered : corpus.cards;

    // Build entity list: Corridors (or Substrates) + Top Slogan Families + Material Attributes
    const entities = [];
    if (corpus.runs.length > 1) {
      corpus.runs.forEach((r) => {
        entities.push({
          id: `run:${r.run_id}`,
          label: r.short_label,
          short: truncate(r.short_label, mobile ? 9 : 14),
          test: (c) => c.run_id === r.run_id,
          tombCount: corpus.tombstones.filter((t) => t.run_id === r.run_id).length,
        });
      });
    } else {
      entities.push(
        { id: "attr:handmade", label: "Handmade Punctum", short: "Handmade", test: (c) => c.paleography.is_handmade, tombCount: 0 },
        { id: "attr:bilingual", label: "Bilingual / ZH", short: "ZH / Bi", test: (c) => ["zh", "bilingual", "zh_en"].includes(String(c.paleography.language_mode).toLowerCase()), tombCount: 0 },
        { id: "attr:cardboard", label: "Cardboard Substrate", short: "Cardboard", test: (c) => String(c.paleography.substrate_material).toLowerCase().includes("cardboard"), tombCount: 0 },
        { id: "attr:paired", label: "SIFT Paired", short: "SIFT Pair", test: (c) => c.paired_card_uids.length > 0, tombCount: 0 }
      );
    }

    // Add top slogan families to reach N=8 on mobile, N=11 on desktop
    const famCounts = new Map();
    for (const c of activeCards) famCounts.set(c.slogan_family, (famCounts.get(c.slogan_family) || 0) + 1);
    const maxEntities = mobile ? 8 : 11;
    for (const [fid] of Array.from(famCounts.entries()).sort((a, b) => b[1] - a[1])) {
      if (entities.length >= maxEntities) break;
      entities.push({
        id: `fam:${fid}`,
        label: FAMILY_LABELS[fid] || fid,
        short: truncate(FAMILY_LABELS[fid] || fid, mobile ? 9 : 14),
        test: (c) => c.slogan_family === fid,
        tombCount: 0,
      });
    }

    const N = entities.length;
    const labelW = mobile ? 104 : 156;
    const topPad = mobile ? 148 : 162;
    const matSize = mobile ? Math.min(W - labelW - 22, 468) : Math.min(550, H - topPad - 40);
    const startX = mobile ? labelW + 8 : (W - matSize) / 2 + 40;
    const startY = topPad;
    const cell = matSize / Math.max(1, N);

    // Precompute cell intersections
    let maxVal = 1;
    const matrix = Array.from({ length: N }, () => Array(N).fill(null));
    for (let i = 0; i < N; i++) {
      for (let j = 0; j < N; j++) {
        let cards;
        if (i === j) {
          cards = activeCards.filter(entities[i].test);
        } else {
          // Co-occurrence: cards matching both i and j, or if disjoint runs, shared slogan families between runs
          const both = activeCards.filter((c) => entities[i].test(c) && entities[j].test(c));
          if (both.length > 0) {
            cards = both;
          } else if (entities[i].id.startsWith("run:") && entities[j].id.startsWith("run:")) {
            const famsI = new Set(activeCards.filter(entities[i].test).map((c) => c.slogan_family));
            cards = activeCards.filter((c) => entities[j].test(c) && famsI.has(c.slogan_family));
          } else {
            cards = [];
          }
        }
        const ghosts = cards.filter((c) => c.is_ghost_sign).length;
        matrix[i][j] = { cards, count: cards.length, ghosts };
        if (i !== j && cards.length > maxVal) maxVal = cards.length;
      }
    }

    // Outer matrix frame
    svgEl("rect", { x: startX, y: startY, width: matSize, height: matSize, fill: pal.panel, stroke: pal.grid, "stroke-width": 1.4 }, root);

    // Row & Column labels
    entities.forEach((ent, idx) => {
      const yMid = startY + idx * cell + cell / 2 + 5;
      svgEl("text", {
        x: startX - 8,
        y: yMid,
        "text-anchor": "end",
        fill: pal.ink,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10.5,
        "font-weight": 600,
      }, root).textContent = ent.short;

      const xMid = startX + idx * cell + cell / 2;
      svgEl("text", {
        x: xMid,
        y: startY - 8,
        "text-anchor": "start",
        fill: pal.ink,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10.5,
        "font-weight": 600,
        transform: `rotate(-40 ${xMid.toFixed(1)} ${(startY - 8).toFixed(1)})`,
      }, root).textContent = ent.short;
    });

    // Render cells
    for (let i = 0; i < N; i++) {
      for (let j = 0; j < N; j++) {
        const x = startX + j * cell;
        const y = startY + i * cell;
        const entry = matrix[i][j];
        const g = svgEl("g", { class: "svg-node" }, root);

        if (i === j) {
          // Diagonal tombstone & self-mass cell
          svgEl("rect", { class: "node-frame", x: x + 1, y: y + 1, width: cell - 2, height: cell - 2, fill: pal.bg, stroke: pal.cinnabar, "stroke-width": 1.4 }, g);
          svgEl("text", {
            x: x + cell / 2,
            y: y + cell / 2 + 5,
            "text-anchor": "middle",
            fill: pal.cinnabarBright,
            "font-family": "ui-monospace, monospace",
            "font-size": mobile ? 13.5 : 11,
            "font-weight": 700,
          }, g).textContent = String(entry.count);
        } else if (j > i) {
          // Upper triangle: Co-occurrence Sumi / Ochre wash
          const intensity = Math.min(1, entry.count / maxVal);
          const fill = entry.count
            ? pal.isLight
              ? `rgba(28, 25, 23, ${(0.12 + intensity * 0.72).toFixed(2)})`
              : `rgba(201, 166, 107, ${(0.14 + intensity * 0.72).toFixed(2)})`
            : "transparent";
          svgEl("rect", { class: "node-frame", x: x + 1, y: y + 1, width: cell - 2, height: cell - 2, fill, stroke: pal.grid, "stroke-width": 0.6 }, g);
          if (entry.count > 0 && cell >= 26) {
            svgEl("text", {
              x: x + cell / 2,
              y: y + cell / 2 + 5,
              "text-anchor": "middle",
              fill: intensity > 0.55 ? (pal.isLight ? "#F4F1EA" : "#121417") : pal.ink,
              "font-family": "ui-monospace, monospace",
              "font-size": mobile ? 13.5 : 10.5,
              "font-weight": 700,
            }, g).textContent = String(entry.count);
          }
        } else {
          // Lower triangle: Bilateral water-reflection showing Ghost-Erasure asymmetry in Cinnabar
          const ghostVal = State.broadcastFilter ? entry.ghosts : entry.ghosts;
          const intensity = Math.min(1, ghostVal / maxVal);
          const fill = ghostVal
            ? `rgba(178, 34, 34, ${(0.18 + intensity * 0.72).toFixed(2)})`
            : entry.count
            ? "rgba(62, 142, 104, 0.24)"
            : "transparent";
          svgEl("rect", { class: "node-frame", x: x + 1, y: y + 1, width: cell - 2, height: cell - 2, fill, stroke: pal.grid, "stroke-width": 0.6 }, g);
          if (ghostVal > 0 && cell >= 26) {
            svgEl("text", {
              x: x + cell / 2,
              y: y + cell / 2 + 5,
              "text-anchor": "middle",
              fill: intensity > 0.45 ? "#FFF4F2" : pal.ink,
              "font-family": "ui-monospace, monospace",
              "font-size": mobile ? 13.5 : 10.5,
              "font-weight": 700,
            }, g).textContent = String(ghostVal);
          }
        }

        g.addEventListener("click", (e) => {
          e.stopPropagation();
          if (entry.cards.length) selectItem("card", entry.cards[0].uid);
        });
        g.addEventListener("mousemove", (e) => {
          const modeTxt = i === j ? "DIAGONAL ENTITY" : j > i ? "UPPER · CO-OCCURRENCE" : "LOWER · GHOST ERASURE MIRROR";
          showTooltip(
            e,
            `${entities[i].label} × ${entities[j].label}`,
            `${entry.count} total signs · ${entry.ghosts} ghost-erased`,
            `${modeTxt}${entry.cards.length ? " · Click to inspect" : ""}`
          );
        });
        g.addEventListener("mouseleave", hideTooltip);
      }
    }

    // 45° Crimson Waterline Diagonal
    svgEl("line", {
      x1: startX,
      y1: startY,
      x2: startX + matSize,
      y2: startY + matSize,
      stroke: pal.cinnabarBright,
      "stroke-width": 2.2,
      "stroke-dasharray": "6,4",
      "pointer-events": "none",
    }, root);

    // Side/bottom legend
    const legY = mobile ? startY + matSize + 32 : 210;
    const legX = mobile ? 18 : 34;
    svgEl("text", { x: legX, y: legY, fill: pal.ochre, "font-family": "ui-monospace, monospace", "font-size": mobile ? 14 : 11, "font-weight": 700 }, root).textContent =
      "▲ UPPER: TOTAL CO-OCCURRENCE";
    svgEl("text", { x: legX, y: legY + (mobile ? 22 : 20), fill: pal.cinnabarBright, "font-family": "ui-monospace, monospace", "font-size": mobile ? 14 : 11, "font-weight": 700 }, root).textContent =
      "▼ LOWER: GHOST-ERASURE MIRROR";
    svgEl("text", { x: legX, y: legY + (mobile ? 44 : 40), fill: pal.muted, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13 : 10 }, root).textContent =
      "Tap any cell to open its SignCard";
  }

  // =========================================================================
  // LENS 12: SCION-JINGLUO-MERIDIAN (Neijing-Tu Circulation & Acupoints)
  // =========================================================================
  function renderJingluoMeridian(root, corpus, pal, ctx) {
    const { svgEl, truncate, matchesCardFilters, State, showTooltip, hideTooltip, selectItem, dims } = ctx;
    const { W, H, mobile } = dims;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? "JINGLUO MERIDIAN · Acupoints" : "JINGLUO MERIDIAN · Neijing-Tu Civic Circulation & Victim-Name Acupoints";

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "Pulsing acupoints = victim/slogan nodes · Crimson box = Stasis Void"
      : "12-channel civic circulation tracing named victims & slogans · Hollow crimson STASIS_VOID squares mark algorithmic broadcast chokepoints";

    const filtered = corpus.cards.filter(matchesCardFilters);
    const activeCards = filtered.length ? filtered : corpus.cards;

    // Define canonical victim/slogan acupoint nodes along central & flanking meridians
    const ACUPOINTS = [
      { id: "jacky", code: "JL-01", label: "Jacky Cai / Liang", zh: "梁", keys: ["jacky", "liang", "cai", "梁", "蔡"], xD: 600, yD: 155, xM: 300, yM: 145, trunk: 0 },
      { id: "vincent", code: "JL-02", label: "Vincent Chin", zh: "陳果仁", keys: ["vincent", "chin", "1982", "陳果仁"], xD: 330, yD: 230, xM: 145, yM: 235, trunk: 1 },
      { id: "atlanta", code: "JL-03", label: "Atlanta 2021 / Asian Hate", zh: "反仇恨", keys: ["atlanta", "stop asian hate", "asian", "病毒", "反仇恨", "反歧視", "hate"], xD: 870, yD: 230, xM: 455, yM: 235, trunk: 2 },
      { id: "floyd", code: "JL-04", label: "George Floyd / BLM", zh: "弗洛伊德", keys: ["floyd", "black lives", "blm", "breonna", "justice"], xD: 300, yD: 400, xM: 145, yM: 380, trunk: 1 },
      { id: "renee", code: "JL-05", label: "Renee Good / Anti-ICE", zh: "反移民局", keys: ["renee", "good", "ice", "abolish", "migra", "deport", "minneapolis"], xD: 600, yD: 385, xM: 300, yM: 380, trunk: 0 },
      { id: "pretti", code: "JL-06", label: "Alex Pretti / Sanctuary", zh: "庇護", keys: ["pretti", "alex", "sanctuary", "immigrant", "families", "rights"], xD: 900, yD: 400, xM: 455, yM: 380, trunk: 2 },
      { id: "gaza", code: "JL-07", label: "Gaza / Ceasefire", zh: "停火", keys: ["gaza", "palestine", "ceasefire", "rafah", "free"], xD: 340, yD: 575, xM: 155, yM: 535, trunk: 1 },
      { id: "solidarity", code: "JL-08", label: "No Hate / Civic Unity", zh: "團結", keys: ["solidarity", "together", "unity", "love", "fear", "團結", "安全", "protect"], xD: 600, yD: 590, xM: 300, yM: 575, trunk: 0 },
      { id: "memory", code: "JL-09", label: "Historical Citations", zh: "史記", keys: ["history", "never again", "remember", "1942", "exclusion", "constitution", "amendment"], xD: 860, yD: 575, xM: 445, yM: 535, trunk: 2 },
    ];

    // Match active cards to acupoints
    const nodeData = ACUPOINTS.map((ap) => {
      const matched = activeCards.filter((c) => {
        const hay = `${c.paleography.verbatim_text} ${c.paleography.english_translation} ${c.paleography.peircean_symbol} ${c.slogan_family} ${c.run_id}`.toLowerCase();
        return ap.keys.some((k) => hay.includes(k));
      });
      const ghosts = matched.filter((c) => c.is_ghost_sign).length;
      const ghostRatio = matched.length ? ghosts / matched.length : 0;
      return {
        ...ap,
        x: mobile ? ap.xM : ap.xD,
        y: mobile ? ap.yM : ap.yD,
        cards: matched,
        ghosts,
        isStasis: matched.length > 0 && (ghostRatio >= 0.6 || (State.broadcastFilter && ghosts > 0)),
      };
    });

    // Flanking orthographic shan-shui topographic contours (Neijing Tu inner landscape)
    const cx = W / 2;
    for (let ring = 1; ring <= 4; ring++) {
      const rx = (mobile ? 120 : 250) + ring * (mobile ? 42 : 78);
      const ry = (mobile ? 160 : 140) + ring * (mobile ? 48 : 54);
      svgEl("ellipse", {
        cx,
        cy: mobile ? 375 : 395,
        rx,
        ry,
        fill: "none",
        stroke: pal.grid,
        "stroke-width": 0.9,
        "stroke-dasharray": ring % 2 === 0 ? "4,5" : null,
        opacity: 0.65,
      }, root);
    }

    // Draw 3 major Jingluo circulation meridian trunks + collateral anastomoses
    const EDGES = [
      [0, 4], [4, 7], // Central Ren/Du spine
      [0, 1], [1, 3], [3, 6], [6, 7], // West meridian
      [0, 2], [2, 5], [5, 8], [8, 7], // East meridian
      [1, 4], [2, 4], [3, 4], [5, 4], [6, 4], [8, 4], // Collateral anastomoses
    ];

    const edgesLayer = svgEl("g", { id: "jingluo-channels" }, root);
    const nodesLayer = svgEl("g", { id: "jingluo-acupoints" }, root);

    EDGES.forEach(([ai, bi], idx) => {
      const a = nodeData[ai];
      const b = nodeData[bi];
      const isMain = idx < 10;
      const mx = (a.x + b.x) / 2 + (a.x === b.x ? 0 : (ai < bi ? -18 : 18));
      const my = (a.y + b.y) / 2;
      const bothActive = a.cards.length > 0 && b.cards.length > 0;
      const isBlocked = State.broadcastFilter && (a.isStasis || b.isStasis);

      svgEl("path", {
        d: `M ${a.x} ${a.y} Q ${mx} ${my} ${b.x} ${b.y}`,
        fill: "none",
        stroke: isBlocked ? pal.cinnabarBright : bothActive ? (isMain ? pal.ochre : pal.cobalt) : pal.grid,
        "stroke-width": isMain ? (bothActive ? 2.8 : 1.4) : 1.2,
        "stroke-dasharray": isBlocked ? "6,4" : isMain ? null : "3,3",
        opacity: bothActive ? 0.82 : 0.35,
      }, edgesLayer);
    });

    // Render pulsing acupoint nodes + STASIS_VOID crimson bottleneck markers
    nodeData.forEach((ap) => {
      const hasCards = ap.cards.length > 0;
      const r = hasCards ? Math.min(mobile ? 32 : 34, (mobile ? 18 : 16) + Math.sqrt(ap.cards.length) * 2.2) : mobile ? 14 : 13;
      const g = svgEl("g", { class: "svg-node", opacity: hasCards ? 1.0 : 0.42 }, nodesLayer);

      // Outer meridian pulse halo
      if (hasCards) {
        svgEl("circle", {
          cx: ap.x,
          cy: ap.y,
          r: r + 8,
          fill: "none",
          stroke: ap.isStasis ? pal.cinnabarBright : pal.jade,
          "stroke-width": 1.3,
          "stroke-dasharray": "4,3",
          opacity: 0.72,
        }, g);
      }

      // Main acupoint disc
      svgEl("circle", {
        class: "node-frame",
        cx: ap.x,
        cy: ap.y,
        r,
        fill: hasCards ? (ap.isStasis ? "rgba(178,34,34,0.22)" : pal.panel) : pal.bg,
        stroke: ap.isStasis ? pal.cinnabarBright : hasCards ? pal.ochre : pal.grid,
        "stroke-width": hasCards ? 2.2 : 1.2,
      }, g);

      // Count inside node
      svgEl("text", {
        x: ap.x,
        y: ap.y + 5,
        "text-anchor": "middle",
        fill: hasCards ? pal.ink : pal.muted,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 14.5 : 12.5,
        "font-weight": 700,
      }, g).textContent = String(ap.cards.length);

      // STASIS_VOID crimson bottleneck square
      if (ap.isStasis) {
        svgEl("rect", {
          x: ap.x + r - 4,
          y: ap.y - r - 4,
          width: 14,
          height: 14,
          fill: pal.bg,
          stroke: pal.cinnabarBright,
          "stroke-width": 2,
        }, g);
        svgEl("line", { x1: ap.x + r - 2, y1: ap.y - r + 8, x2: ap.x + r + 8, y2: ap.y - r - 2, stroke: pal.cinnabarBright, "stroke-width": 1.6 }, g);
      }

      // Acupoint label below node
      svgEl("text", {
        x: ap.x,
        y: ap.y + r + (mobile ? 20 : 18),
        "text-anchor": "middle",
        fill: pal.ink,
        "font-family": "var(--font-serif)",
        "font-size": mobile ? 14 : 12,
        "font-weight": 700,
      }, g).textContent = mobile ? truncate(ap.label, 16) : `${ap.code} · ${ap.label}`;

      if (!mobile) {
        svgEl("text", {
          x: ap.x,
          y: ap.y + r + 32,
          "text-anchor": "middle",
          fill: ap.isStasis ? pal.cinnabarBright : pal.muted,
          "font-family": "ui-monospace, monospace",
          "font-size": 9.5,
        }, g).textContent = `${ap.cards.length} signs · ${ap.ghosts} ghost-sealed`;
      }

      g.addEventListener("click", (e) => {
        e.stopPropagation();
        if (ap.cards.length) selectItem("card", ap.cards[0].uid);
      });
      g.addEventListener("mousemove", (e) => {
        showTooltip(
          e,
          `${ap.code} · ${ap.label} (${ap.zh})`,
          `${ap.cards.length} linked SignCards · ${ap.ghosts} Ghost-Erased`,
          ap.isStasis ? "STASIS_VOID: Broadcast circulation bottleneck · Click to inspect" : "Active meridian flow · Click to inspect"
        );
      });
      g.addEventListener("mouseleave", hideTooltip);
    });

    // Bottom telemetry bar
    const stasisCount = nodeData.filter((n) => n.isStasis).length;
    svgEl("text", {
      x: mobile ? 18 : 34,
      y: H - 24,
      fill: pal.cinnabarBright,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13.5 : 11,
      "font-weight": 700,
    }, root).textContent = `STASIS_VOID CHOKEPOINTS: ${stasisCount} / ${nodeData.length} ACUPOINTS`;
  }

  // =========================================================================
  // LENS 13: SCION-ORTHO-CONTOUR (Topographic Elevation Isolines)
  // =========================================================================
  function renderOrthoContour(root, corpus, pal, ctx) {
    const { svgEl, matchesCardFilters, State, showTooltip, hideTooltip, bindCardInteraction, dims } = ctx;
    const { W, H, mobile } = dims;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? "ORTHO CONTOUR · Relief Map" : "ORTHO CONTOUR · Topographic Spine × CIE L* Elevation Isolines";

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "X: Brooklyn Bridge Spine · Y: Zone 0–X · Contours = Sign Density"
      : "Zero-perspective orthographic elevation field h(x, y): X = s_route_0_1 (Cadman → Foley Sq), Y = CIE L* Zone 0–X";

    const leftX = mobile ? 58 : 88;
    const rightX = W - (mobile ? 20 : 44);
    const topY = mobile ? 86 : 92;
    const botY = H - (mobile ? 82 : 76);
    const plotW = rightX - leftX;
    const plotH = botY - topY;

    // Surveyed coordinate grid
    svgEl("rect", { x: leftX, y: topY, width: plotW, height: plotH, fill: pal.panel, stroke: pal.grid, "stroke-width": 1.2 }, root);

    // Horizontal Zone L* gridlines (0, 2, 4, 6, 8, 10)
    for (let z = 0; z <= 10; z += 2) {
      const y = botY - (z / 10) * plotH;
      svgEl("line", { x1: leftX, y1: y, x2: rightX, y2: y, stroke: pal.grid, "stroke-width": 0.8, "stroke-dasharray": "3,4" }, root);
      svgEl("text", {
        x: leftX - 8,
        y: y + 4,
        "text-anchor": "end",
        fill: pal.muted,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10,
      }, root).textContent = `Z${z}`;
    }

    // Vertical spine landmarks
    const marks = mobile
      ? [
          { s: 0, label: "0.0 Cadman" },
          { s: 0.5, label: "0.5 Bridge" },
          { s: 1, label: "1.0 Foley" },
        ]
      : [
          { s: 0, label: "0.00 Cadman Plaza" },
          { s: 0.25, label: "0.25 Bklyn Tower" },
          { s: 0.5, label: "0.50 Mid-Span" },
          { s: 0.75, label: "0.75 Manh Tower" },
          { s: 1, label: "1.00 Foley Sq" },
        ];
    marks.forEach((m) => {
      const x = leftX + m.s * plotW;
      const anchor = m.s <= 0.01 ? "start" : m.s >= 0.99 ? "end" : "middle";
      svgEl("line", { x1: x, y1: topY, x2: x, y2: botY, stroke: pal.grid, "stroke-width": 0.8, "stroke-dasharray": "3,4" }, root);
      svgEl("text", {
        x,
        y: botY + (mobile ? 22 : 18),
        "text-anchor": anchor,
        fill: pal.muted,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10,
      }, root).textContent = m.label;
    });

    // Compute 2D density grid peaks for concentric topographic isolines
    const gxN = 12;
    const gyN = 8;
    const bins = Array.from({ length: gxN * gyN }, (_, idx) => ({
      ix: idx % gxN,
      iy: Math.floor(idx / gxN),
      cards: [],
    }));

    const filtered = corpus.cards.filter(matchesCardFilters);
    const activeCards = filtered.length ? filtered : corpus.cards;

    activeCards.forEach((c) => {
      const s = Math.max(0, Math.min(0.999, Number(c.spatial_manifold.s_route_0_1 ?? 0.5)));
      const z = Math.max(0, Math.min(9.99, Number(c.sensitometry.zone_0_10 ?? 5)));
      const ix = Math.floor(s * gxN);
      const iy = Math.floor((z / 10) * gyN);
      bins[iy * gxN + ix].cards.push(c);
    });

    // Sort dense peaks & draw concentric topographic elevation contours + cunfa strokes
    const peaks = bins.filter((b) => b.cards.length >= 2).sort((a, b) => b.cards.length - a.cards.length).slice(0, 14);
    const contourLayer = svgEl("g", { id: "ortho-contours" }, root);
    const peakLayer = svgEl("g", { id: "ortho-peaks" }, root);

    peaks.forEach((pk) => {
      const cx = leftX + ((pk.ix + 0.5) / gxN) * plotW;
      const cy = botY - ((pk.iy + 0.5) / gyN) * plotH;
      const levels = Math.min(5, Math.max(2, Math.ceil(pk.cards.length / 4)));
      const baseRx = (plotW / gxN) * 0.65;
      const baseRy = (plotH / gyN) * 0.65;

      for (let lv = levels; lv >= 1; lv--) {
        const scale = 0.4 + lv * 0.34;
        const rx = Math.min(plotW * 0.25, baseRx * scale);
        const ry = Math.min(plotH * 0.25, baseRy * scale);
        svgEl("ellipse", {
          cx,
          cy,
          rx,
          ry,
          fill: lv === 1 ? (pal.isLight ? "rgba(178,34,34,0.10)" : "rgba(201,166,107,0.12)") : "none",
          stroke: lv === 1 ? pal.cinnabar : pal.ochre,
          "stroke-width": lv === 1 ? 1.5 : 0.9,
          opacity: 0.35 + (levels - lv + 1) * 0.12,
        }, contourLayer);
      }

      // Northern Song axe-cut cunfa hash ticks orthogonal to gradient
      for (let t = 0; t < 5; t++) {
        const ang = -Math.PI * 0.8 + t * 0.35;
        const x1 = cx + Math.cos(ang) * baseRx * 0.5;
        const y1 = cy + Math.sin(ang) * baseRy * 0.5;
        const x2 = cx + Math.cos(ang) * baseRx * 0.9;
        const y2 = cy + Math.sin(ang) * baseRy * 0.9;
        svgEl("line", { x1, y1, x2, y2, stroke: pal.muted, "stroke-width": 0.9, opacity: 0.55 }, contourLayer);
      }
    });

    // Plot all surviving SignCards as clickable topographic elevation markers
    activeCards.forEach((c, idx) => {
      const s = Math.max(0, Math.min(1, Number(c.spatial_manifold.s_route_0_1 ?? 0.5)));
      const z = Math.max(0, Math.min(10, Number(c.sensitometry.l_star_median ?? 50) / 10));
      const jitterX = ((idx % 7) - 3) * (mobile ? 2.5 : 3.2);
      const jitterY = ((idx % 5) - 2) * (mobile ? 2.5 : 2.8);
      const px = Math.max(leftX + 6, Math.min(rightX - 6, leftX + s * plotW + jitterX));
      const py = Math.max(topY + 6, Math.min(botY - 6, botY - (z / 10) * plotH + jitterY));

      const isSealed = State.broadcastFilter && c.is_ghost_sign;
      const fill = isSealed ? pal.cinnabarBright : c.survived_to_broadcast_or_thumbnail ? pal.jade : c.paleography.is_handmade ? pal.ochre : pal.cobalt;
      const r = mobile ? 6.2 : 5.2;

      const g = svgEl("g", { opacity: isSealed ? 0.48 : 0.94 }, peakLayer);
      svgEl("circle", {
        class: "node-frame",
        cx: px,
        cy: py,
        r,
        fill,
        stroke: pal.bg,
        "stroke-width": 1,
      }, g);
      if (isSealed) {
        svgEl("line", { x1: px - r, y1: py + r, x2: px + r, y2: py - r, stroke: "#FFF4F2", "stroke-width": 1.1 }, g);
      }
      bindCardInteraction(g, c);
    });

    // Highlight top 3 peak elevations with crisp elevation callouts
    peaks.slice(0, 3).forEach((pk, rank) => {
      const cx = leftX + ((pk.ix + 0.5) / gxN) * plotW;
      const cy = botY - ((pk.iy + 0.5) / gyN) * plotH;
      svgEl("text", {
        x: cx,
        y: cy - 10,
        "text-anchor": "middle",
        fill: pal.ink,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10,
        "font-weight": 700,
      }, root).textContent = `▲ PK-${rank + 1} (${pk.cards.length})`;
    });

    // Bottom conservation footer
    svgEl("text", {
      x: leftX,
      y: H - 18,
      fill: pal.ochre,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
      "font-weight": 700,
    }, root).textContent = `ELEVATION MASS: ${activeCards.length} SIGNS · ${peaks.length} TOPOGRAPHIC PEAKS`;
  }

  // =========================================================================
  // LENS 14: SCION-SHANMIAN-FAN (140° Folding Fan Leaf, Ribs & Torn Fissures)
  // =========================================================================
  function renderShanmianFan(root, corpus, pal, ctx) {
    const { svgEl, truncate, matchesCardFilters, State, FAMILY_LABELS, FAMILY_COLORS, bindCardInteraction, dims } = ctx;
    const { W, H, mobile } = dims;

    const spreadDeg = Number(State.lensOpts.shanmianSpread || 140);
    const halfRad = ((spreadDeg / 2) * Math.PI) / 180;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? `SHANMIAN FAN · ${spreadDeg}° Arc` : `SHANMIAN FOLDING FAN · ${spreadDeg}° Conformal Annular Leaf & Torn-Rib Lacunae`;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "Curved staves = Corridors · Jagged fissures = Tombstone lacunae"
      : "Ming-school annular fan leaf anchored at RIB_PIVOT · 1/r radial bands · Crimson jagged fissures mark missing tombstone cohorts";

    const cx = W / 2;
    const cy = mobile ? 556 : 790;
    const rOuter = mobile ? 290 : 655;
    const rInner = mobile ? 122 : 275;

    const startA = -Math.PI / 2 - halfRad;
    const endA = -Math.PI / 2 + halfRad;

    // Fan paper leaf background
    svgEl("path", {
      d: describeArcPath(cx, cy, rInner, rOuter, startA, endA),
      fill: pal.isLight ? "#FAF6EC" : "#15181F",
      stroke: pal.ochre,
      "stroke-width": 2.2,
    }, root);

    // Continuous three-peak Ming ink-wash mountain horizon across the curved fan leaf
    const mtnPts = [];
    const steps = 40;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const ang = startA + t * (endA - startA);
      const peakH =
        Math.exp(-Math.pow((t - 0.25) / 0.12, 2)) * 85 +
        Math.exp(-Math.pow((t - 0.52) / 0.16, 2)) * 120 +
        Math.exp(-Math.pow((t - 0.78) / 0.11, 2)) * 75;
      const pt = polarToXY(cx, cy, rInner + 28 + peakH, ang);
      mtnPts.push(`${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    }
    for (let i = steps; i >= 0; i--) {
      const t = i / steps;
      const ang = startA + t * (endA - startA);
      const pt = polarToXY(cx, cy, rInner + 4, ang);
      mtnPts.push(`${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    }
    svgEl("polygon", {
      points: mtnPts.join(" "),
      fill: pal.isLight ? "rgba(28,25,23,0.08)" : "rgba(201,166,107,0.09)",
      stroke: pal.grid,
      "stroke-width": 1,
    }, root);

    // Group into ribs (by run if >1 run, else by slogan family)
    const filtered = corpus.cards.filter(matchesCardFilters);
    const activeCards = filtered.length ? filtered : corpus.cards;
    let ribs = [];
    if (corpus.runs.length > 1) {
      ribs = corpus.runs.map((r) => ({
        id: r.run_id,
        label: r.short_label,
        cards: activeCards.filter((c) => c.run_id === r.run_id),
        tombCount: corpus.tombstones.filter((t) => t.run_id === r.run_id).length,
      }));
    } else {
      const fm = new Map();
      for (const c of activeCards) {
        if (!fm.has(c.slogan_family)) fm.set(c.slogan_family, []);
        fm.get(c.slogan_family).push(c);
      }
      ribs = Array.from(fm.entries())
        .sort((a, b) => b[1].length - a[1].length)
        .slice(0, 6)
        .map(([fid, cards]) => ({
          id: fid,
          label: FAMILY_LABELS[fid] || fid,
          cards,
          tombCount: Math.round(corpus.tombstones.length / Math.max(1, fm.size)),
        }));
    }

    const ribCount = Math.max(1, ribs.length);
    const ribSpan = (endA - startA) / ribCount;

    ribs.forEach((rib, idx) => {
      const a0 = startA + idx * ribSpan;
      const a1 = a0 + ribSpan;
      const aMid = (a0 + a1) / 2;

      // Bamboo rib line from pivot to outer rim
      const pPivot = polarToXY(cx, cy, rInner - 28, a0);
      const pRim = polarToXY(cx, cy, rOuter, a0);
      svgEl("line", { x1: pPivot.x, y1: pPivot.y, x2: pRim.x, y2: pRim.y, stroke: pal.ochre, "stroke-width": 1.3, opacity: 0.72 }, root);

      // Torn-paper tombstone fissure wedge on right edge of rib proportional to tombstone ratio
      const totalRib = rib.cards.length + rib.tombCount;
      const tombFrac = totalRib ? Math.min(0.28, (rib.tombCount / totalRib) * 0.35) : 0;
      if (tombFrac > 0.04) {
        const fa0 = a1 - ribSpan * tombFrac;
        const f1 = polarToXY(cx, cy, rOuter, fa0);
        const f2 = polarToXY(cx, cy, rOuter, a1);
        const fMid = polarToXY(cx, cy, (rInner + rOuter) * 0.55, (fa0 + a1) / 2);
        const f3 = polarToXY(cx, cy, rInner + 20, fa0 + (a1 - fa0) * 0.35);
        svgEl("polygon", {
          points: `${f1.x.toFixed(1)},${f1.y.toFixed(1)} ${f2.x.toFixed(1)},${f2.y.toFixed(1)} ${fMid.x.toFixed(1)},${fMid.y.toFixed(1)} ${f3.x.toFixed(1)},${f3.y.toFixed(1)}`,
          fill: pal.bg,
          stroke: pal.cinnabarBright,
          "stroke-width": 1.4,
          "stroke-dasharray": "4,2",
        }, root);
      }

      // Outer rim rib label
      const lp = polarToXY(cx, cy, rOuter + (mobile ? 20 : 18), aMid);
      const rotDeg = ((aMid + Math.PI / 2) * 180) / Math.PI;
      svgEl("text", {
        x: lp.x,
        y: lp.y,
        "text-anchor": "middle",
        fill: pal.ink,
        "font-family": "ui-monospace, monospace",
        "font-size": mobile ? 13 : 10.5,
        "font-weight": 700,
        transform: `rotate(${rotDeg.toFixed(1)} ${lp.x.toFixed(1)} ${lp.y.toFixed(1)})`,
      }, root).textContent = `${truncate(rib.label, mobile ? 10 : 16)} (${rib.cards.length})`;

      // Array SignCard tiles along curved radial staves (1/r Jacobian band spacing)
      const usableSpan = ribSpan * (1 - tombFrac) * 0.84;
      const bands = mobile ? 5 : 6;
      const maxPerRib = mobile ? 25 : 42;
      const shown = rib.cards.slice(0, maxPerRib);
      const perBand = Math.max(1, Math.ceil(shown.length / bands));

      shown.forEach((c, ci) => {
        const bIdx = Math.floor(ci / perBand);
        const inBand = ci % perBand;
        const rFrac = (bIdx + 0.5) / bands;
        const rad = rInner + 24 + rFrac * (rOuter - rInner - 48);
        const ang = a0 + ribSpan * 0.08 + ((inBand + 0.5) / perBand) * usableSpan;
        const pt = polarToXY(cx, cy, rad, ang);

        const isSealed = State.broadcastFilter && c.is_ghost_sign;
        const fill = isSealed ? pal.cinnabarBright : c.survived_to_broadcast_or_thumbnail ? pal.jade : FAMILY_COLORS[c.slogan_family] || pal.ochre;
        const tw = mobile ? 12 : 13;
        const th = mobile ? 10 : 10;
        const tileRot = ((ang + Math.PI / 2) * 180) / Math.PI;

        const g = svgEl("g", {
          opacity: isSealed ? 0.45 : 0.94,
          transform: `translate(${pt.x.toFixed(1)}, ${pt.y.toFixed(1)}) rotate(${tileRot.toFixed(1)})`,
        }, root);
        svgEl("rect", {
          class: "node-frame",
          x: -tw / 2,
          y: -th / 2,
          width: tw,
          height: th,
          rx: 1.5,
          fill,
          stroke: pal.bg,
          "stroke-width": 0.9,
        }, g);
        if (isSealed) {
          svgEl("line", { x1: -tw / 2, y1: th / 2, x2: tw / 2, y2: -th / 2, stroke: "#FFF4F2", "stroke-width": 1.1 }, g);
        }
        bindCardInteraction(g, c);
      });
    });

    // Closing right-most bamboo rib
    const pLastP = polarToXY(cx, cy, rInner - 28, endA);
    const pLastR = polarToXY(cx, cy, rOuter, endA);
    svgEl("line", { x1: pLastP.x, y1: pLastP.y, x2: pLastR.x, y2: pLastR.y, stroke: pal.ochre, "stroke-width": 1.6 }, root);

    // Bottom Fan Pivot badge
    svgEl("text", {
      x: cx,
      y: H - 18,
      "text-anchor": "middle",
      fill: pal.ochre,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13.5 : 11,
      "font-weight": 700,
    }, root).textContent = `RIB_PIVOT · ${ribCount} STAVES · ${corpus.tombstones.length} TORN-FISSURE LACUNAE`;
  }

  // =========================================================================
  // LENS 15: SCION-WEIQI-LIBERTY (19x19 Go Board & Liberty Encirclement)
  // =========================================================================
  function renderWeiqiLiberty(root, corpus, pal, ctx) {
    const { svgEl, matchesCardFilters, State, bindCardInteraction, bindTombstoneInteraction, dims } = ctx;
    const { W, H, mobile } = dims;

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 28 : 34,
      fill: pal.ink,
      "font-family": "var(--font-serif)",
      "font-size": mobile ? 19 : 18,
      "font-weight": 700,
    }, root).textContent = mobile ? "WEIQI LIBERTY · 19×19 Board" : "WEIQI LIBERTY · 19×19 Topological Encirclement & Moyo Potential";

    svgEl("text", {
      x: mobile ? 18 : 34,
      y: mobile ? 48 : 52,
      fill: pal.muted,
      "font-family": "ui-monospace, monospace",
      "font-size": mobile ? 13 : 10.5,
    }, root).textContent = mobile
      ? "Gold/Black = Surviving · Cinnabar = Ghost/Tombstone"
      : "19×19 Kifu lattice: Black/Gold = Broadcast/Street Survivors · Cinnabar = Encircling Ghost/Tombstone Erasures · Hollow red = LIBERTY_0";

    const N = 19;
    const boardSize = mobile ? 530 : 594;
    const bx = mobile ? (W - boardSize) / 2 : 344;
    const by = mobile ? 76 : 82;
    const step = boardSize / (N - 1);

    // Moyo potential outer ink-wash aura
    svgEl("rect", {
      x: bx - 16,
      y: by - 16,
      width: boardSize + 32,
      height: boardSize + 32,
      rx: 6,
      fill: pal.isLight ? "#E8DFC8" : "#14171D",
      stroke: pal.ochre,
      "stroke-width": 1.8,
    }, root);

    // Draw 19x19 lattice lines
    for (let i = 0; i < N; i++) {
      const pos = i * step;
      svgEl("line", { x1: bx + pos, y1: by, x2: bx + pos, y2: by + boardSize, stroke: pal.grid, "stroke-width": 0.9 }, root);
      svgEl("line", { x1: bx, y1: by + pos, x2: bx + boardSize, y2: by + pos, stroke: pal.grid, "stroke-width": 0.9 }, root);
    }

    // 9 Hoshi star points
    [3, 9, 15].forEach((gx) => {
      [3, 9, 15].forEach((gy) => {
        svgEl("circle", { cx: bx + gx * step, cy: by + gy * step, r: 3.2, fill: pal.muted }, root);
      });
    });

    // Build chronological kifu move stream (up to 361 intersections)
    const filteredCards = corpus.cards.filter(matchesCardFilters);
    const activeCards = filteredCards.length ? filteredCards : corpus.cards;
    const kifuFrac = Number(State.lensOpts.weiqiMoveFrac ?? 1.0);

    // Combine surviving cards & tombstones into deterministic kifu placements
    const moves = [];
    activeCards.forEach((c) => {
      const isBlack = !c.is_ghost_sign || !State.broadcastFilter;
      moves.push({
        kind: "card",
        item: c,
        stone: c.survived_to_broadcast_or_thumbnail ? "B" : c.is_ghost_sign ? "W" : "B",
        key: c.epoch_year * 10000 + c.slot_index,
        s: Number(c.spatial_manifold.s_route_0_1 ?? 0.5),
        z: Number(c.sensitometry.zone_0_10 ?? 5),
      });
    });
    corpus.tombstones.slice(0, Math.max(0, 340 - moves.length)).forEach((t) => {
      moves.push({
        kind: "tombstone",
        item: t,
        stone: "W",
        key: 20250000 + t.slot_index,
        s: ((t.slot_index * 37) % 100) / 100,
        z: (t.slot_index * 13) % 11,
      });
    });
    moves.sort((a, b) => a.key - b.key);

    const kifuPool = moves.slice(0, 220);
    const maxMoves = Math.max(1, Math.floor(kifuPool.length * kifuFrac));
    const activeMoves = kifuPool.slice(0, maxMoves);

    // Place stones on 19x19 grid without collision
    const grid = Array.from({ length: N }, () => Array(N).fill(null));
    activeMoves.forEach((mv, idx) => {
      let gx = Math.min(N - 1, Math.max(0, Math.round(mv.s * (N - 1))));
      let gy = Math.min(N - 1, Math.max(0, Math.round((1 - mv.z / 10) * (N - 1))));
      // Spiral probe for open intersection
      if (grid[gy][gx]) {
        outer: for (let rad = 1; rad < N; rad++) {
          for (let dy = -rad; dy <= rad; dy++) {
            for (let dx = -rad; dx <= rad; dx++) {
              const nx = (gx + dx + N) % N;
              const ny = (gy + dy + N) % N;
              if (!grid[ny][nx]) {
                gx = nx;
                gy = ny;
                break outer;
              }
            }
          }
        }
      }
      grid[gy][gx] = { ...mv, gx, gy, moveNum: idx + 1 };
    });

    // Compute exact orthogonal connected-component liberties L(G)
    const visited = Array.from({ length: N }, () => Array(N).fill(false));
    let totalBlackLibs = 0;
    let totalWhiteLibs = 0;
    let libertyZeroGroups = 0;
    const libZeroCells = new Set();

    const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        if (!grid[y][x] || visited[y][x]) continue;
        const color = grid[y][x].stone;
        const queue = [[x, y]];
        const comp = [];
        const libs = new Set();
        visited[y][x] = true;
        while (queue.length) {
          const [cx0, cy0] = queue.shift();
          comp.push([cx0, cy0]);
          for (const [dx, dy] of dirs) {
            const nx = cx0 + dx;
            const ny = cy0 + dy;
            if (nx < 0 || ny < 0 || nx >= N || ny >= N) continue;
            if (!grid[ny][nx]) {
              libs.add(`${nx},${ny}`);
            } else if (grid[ny][nx].stone === color && !visited[ny][nx]) {
              visited[ny][nx] = true;
              queue.push([nx, ny]);
            }
          }
        }
        if (color === "B") totalBlackLibs += libs.size;
        else totalWhiteLibs += libs.size;
        if (libs.size === 0) {
          libertyZeroGroups++;
          comp.forEach(([cx0, cy0]) => libZeroCells.add(`${cx0},${cy0}`));
        }
      }
    }

    // Draw stones
    const stoneR = step * 0.43;
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const cell = grid[y][x];
        if (!cell) continue;
        const px = bx + x * step;
        const py = by + y * step;
        const isZeroLib = libZeroCells.has(`${x},${y}`);
        const g = svgEl("g", { class: "svg-node" }, root);

        if (cell.stone === "B") {
          svgEl("circle", {
            class: "node-frame",
            cx: px,
            cy: py,
            r: stoneR,
            fill: "#14161A",
            stroke: cell.item.survived_to_broadcast_or_thumbnail ? pal.jade : pal.ochre,
            "stroke-width": 1.6,
          }, g);
        } else {
          svgEl("circle", {
            class: "node-frame",
            cx: px,
            cy: py,
            r: stoneR,
            fill: cell.kind === "tombstone" ? pal.cinnabar : State.broadcastFilter ? pal.cinnabarBright : "#EAE4D7",
            stroke: pal.cinnabarBright,
            "stroke-width": 1.3,
          }, g);
        }

        if (isZeroLib) {
          svgEl("rect", {
            x: px - stoneR * 0.65,
            y: py - stoneR * 0.65,
            width: stoneR * 1.3,
            height: stoneR * 1.3,
            fill: "none",
            stroke: "#FFF4F2",
            "stroke-width": 1.4,
          }, g);
        }

        if (cell.kind === "card") bindCardInteraction(g, cell.item);
        else bindTombstoneInteraction(g, cell.item);
      }
    }

    // Liberty Telemetry panel (left on desktop with clean margin, bottom on mobile)
    const tx = mobile ? 20 : 28;
    const ty = mobile ? by + boardSize + 44 : 150;
    svgEl("text", { x: tx, y: ty, fill: pal.ink, "font-family": "ui-monospace, monospace", "font-size": mobile ? 14 : 11, "font-weight": 700 }, root).textContent =
      `KIFU MOVES: ${activeMoves.length} / ${moves.length}`;
    svgEl("text", { x: tx, y: ty + 24, fill: pal.jade, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13.5 : 10.5 }, root).textContent =
      `SURVIVOR LIBERTIES L(B): ${totalBlackLibs}`;
    svgEl("text", { x: tx, y: ty + 46, fill: pal.cinnabarBright, "font-family": "ui-monospace, monospace", "font-size": mobile ? 13.5 : 10.5 }, root).textContent =
      mobile
        ? `ENCIRCLING L(W): ${totalWhiteLibs} · LIBERTY_0: ${libertyZeroGroups}`
        : `ENCIRCLING LIBERTIES L(W): ${totalWhiteLibs}`;
    if (!mobile) {
      svgEl("text", { x: tx, y: ty + 68, fill: pal.cinnabarBright, "font-family": "ui-monospace, monospace", "font-size": 10.5, "font-weight": 700 }, root).textContent =
        `LIBERTY_0 CAPTURED GROUPS: ${libertyZeroGroups}`;
    }
  }

  window.SCION_TIER3_RENDERERS = {
    polar_chord: renderPolarChord,
    adjacency_mirror: renderAdjacencyMirror,
    jingluo_meridian: renderJingluoMeridian,
    ortho_contour: renderOrthoContour,
    shanmian_fan: renderShanmianFan,
    weiqi_liberty: renderWeiqiLiberty,
  };
})();
