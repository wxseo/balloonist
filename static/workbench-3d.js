/**
 * Self-contained 100% offline 3D CAD Engineering Part Preview (zero CDN, zero WebGL failures).
 *
 * Renders an interactive flanged mechanical part with perspective 3D projection,
 * machined bore & bolt-circle features, CAD centerlines, polar reference grid,
 * and depth-sorted leader-linked inspection bubbles on a HiDPI 2D canvas.
 */

const workbenchContainer = document.querySelector("#idle-part-3d");
const workbenchArt = workbenchContainer?.closest(".idle-hero-art");
const marketingCanvas = document.querySelector("#marketing-part-3d");

if (workbenchContainer && workbenchArt) {
  initOfflinePart3D({ container: workbenchContainer, art: workbenchArt });
}

if (marketingCanvas) {
  initOfflinePart3D({ container: marketingCanvas, art: marketingCanvas, canvas: marketingCanvas });
}

function initOfflinePart3D({ container, art, canvas = null }) {
  const targetCanvas = canvas || document.createElement("canvas");
  if (!canvas) {
    targetCanvas.style.display = "block";
    targetCanvas.style.width = "100%";
    targetCanvas.style.height = "100%";
    container.replaceChildren(targetCanvas);
  }

  const ctx = targetCanvas.getContext("2d");
  if (!ctx) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const PALETTES = {
    light: {
      flangeFill: "rgba(37, 99, 235, 0.085)",
      sideFill: "rgba(37, 99, 235, 0.055)",
      hubFill: "rgba(8, 145, 178, 0.11)",
      primary: "rgba(37, 99, 235, 0.88)",
      primarySoft: "rgba(37, 99, 235, 0.42)",
      cyan: "rgba(8, 145, 178, 0.94)",
      cyanSoft: "rgba(8, 145, 178, 0.46)",
      axis: "rgba(37, 99, 235, 0.30)",
      grid: "rgba(100, 116, 139, 0.18)",
      scan: "rgba(8, 145, 178, ",
      leader: "rgba(8, 145, 178, 0.68)",
      bubbleBg: "rgba(255, 255, 255, 0.96)",
      bubbleBorderA: "#0891b2",
      bubbleBorderB: "#2563eb",
      bubbleText: "#0f172a",
      bubbleShadow: "rgba(15, 23, 42, 0.14)",
    },
    dark: {
      flangeFill: "rgba(56, 189, 248, 0.075)",
      sideFill: "rgba(99, 102, 241, 0.065)",
      hubFill: "rgba(34, 211, 238, 0.095)",
      primary: "rgba(56, 189, 248, 0.92)",
      primarySoft: "rgba(56, 189, 248, 0.40)",
      cyan: "rgba(34, 211, 238, 0.96)",
      cyanSoft: "rgba(34, 211, 238, 0.45)",
      axis: "rgba(56, 189, 248, 0.32)",
      grid: "rgba(148, 163, 184, 0.14)",
      scan: "rgba(34, 211, 238, ",
      leader: "rgba(34, 211, 238, 0.65)",
      bubbleBg: "rgba(17, 24, 39, 0.94)",
      bubbleBorderA: "#22d3ee",
      bubbleBorderB: "#6366f1",
      bubbleText: "#e0f2fe",
      bubbleShadow: "rgba(0, 0, 0, 0.45)",
    },
  };

  let viewW = 1;
  let viewH = 1;
  let dpr = 1;

  function resize() {
    const rect = container.getBoundingClientRect();
    viewW = Math.max(Math.round(rect.width || container.clientWidth || 360), 1);
    viewH = Math.max(Math.round(rect.height || container.clientHeight || 184), 1);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    targetCanvas.width = Math.round(viewW * dpr);
    targetCanvas.height = Math.round(viewH * dpr);
  }

  resize();
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(resize).observe(container);
  } else {
    window.addEventListener("resize", resize);
  }

  // Geometry builders
  function circlePoints(radius, y, segments = 64, cx = 0, cz = 0) {
    const pts = [];
    for (let i = 0; i <= segments; i += 1) {
      const a = (i / segments) * Math.PI * 2;
      pts.push([cx + Math.cos(a) * radius, y, cz + Math.sin(a) * radius]);
    }
    return pts;
  }

  const outerTop = circlePoints(34, 4, 64);
  const outerBot = circlePoints(34, -4, 64);
  const chamferTop = circlePoints(31.2, 4.5, 64);

  const hubTop = circlePoints(17.5, 7, 48);
  const hubBase = circlePoints(17.5, 4, 48);
  const boreTop = circlePoints(11.5, 7, 48);
  const boreBot = circlePoints(11.5, -5, 48);

  const holeCenters = [];
  const holes = [];
  for (let i = 0; i < 4; i += 1) {
    const a = i * (Math.PI / 2) + Math.PI / 4;
    const hx = Math.cos(a) * 24;
    const hz = Math.sin(a) * 24;
    holeCenters.push([hx, hz]);
    holes.push({
      cx: hx,
      cz: hz,
      top: circlePoints(4.4, 4.1, 28, hx, hz),
      bot: circlePoints(4.4, -4.1, 28, hx, hz),
    });
  }

  const gridRings = [18, 34, 50].map((r) => circlePoints(r, -15, 56));
  const gridSpokes = [];
  for (let i = 0; i < 12; i += 1) {
    const a = (i / 12) * Math.PI * 2;
    gridSpokes.push([
      [Math.cos(a) * 12, -15, Math.sin(a) * 12],
      [Math.cos(a) * 50, -15, Math.sin(a) * 50],
    ]);
  }

  const bubbles = [
    { number: "1", anchor: [0, 7, 11.5], pos: [20, 21, 14] },
    { number: "2", anchor: [holeCenters[0][0], 4.2, holeCenters[0][1]], pos: [41, 10, -2] },
    { number: "3", anchor: [-34, 0, 4], pos: [-43, 10, 12] },
    { number: "4", anchor: [-14, -4, 18], pos: [-20, -19, 22] },
  ];

  // Camera & interactive rotation state
  let rotY = 0.55;
  let rotX = 0.44;
  let targetRotX = 0.44;
  let velY = 0;
  let dragging = false;
  let prevX = 0;
  let prevY = 0;

  container.addEventListener("pointerdown", (event) => {
    dragging = true;
    velY = 0;
    prevX = event.clientX;
    prevY = event.clientY;
    container.setPointerCapture?.(event.pointerId);
  });

  container.addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const dx = event.clientX - prevX;
    const dy = event.clientY - prevY;
    prevX = event.clientX;
    prevY = event.clientY;
    velY = dx * 0.011;
    rotY += velY;
    targetRotX = Math.max(-0.25, Math.min(1.05, targetRotX + dy * 0.008));
  });

  function endDrag(event) {
    dragging = false;
    if (event?.pointerId !== undefined && container.hasPointerCapture?.(event.pointerId)) {
      container.releasePointerCapture(event.pointerId);
    }
  }

  container.addEventListener("pointerup", endDrag);
  container.addEventListener("pointercancel", endDrag);
  container.addEventListener("dblclick", () => {
    rotY = 0.55;
    targetRotX = 0.44;
    velY = 0;
  });

  const startTime = performance.now();

  function renderFrame(now) {
    requestAnimationFrame(renderFrame);

    // Skip work if hidden in active drawing mode
    if (viewW <= 2 || viewH <= 2 || document.hidden) return;

    const elapsed = (now - startTime) * 0.001;
    const motionEnabled = !reducedMotion.matches;

    if (!dragging) {
      if (Math.abs(velY) > 0.0004) {
        rotY += velY;
        velY *= 0.92;
      } else if (motionEnabled) {
        rotY += 0.0045;
      }
    }
    rotX += (targetRotX - rotX) * 0.12;

    const isLight = document.body.classList.contains("theme-light");
    const pal = isLight ? PALETTES.light : PALETTES.dark;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, viewW, viewH);

    const cx = viewW * 0.5;
    const cy = viewH * 0.53;
    const camDist = 148;
    // Fit comfortably inside both wide desktop cards and compact mobile heights
    const focal = Math.min(viewW * 0.62, viewH * 1.48);

    const cosY = Math.cos(rotY);
    const sinY = Math.sin(rotY);
    const cosX = Math.cos(rotX);
    const sinX = Math.sin(rotX);

    function project(pt) {
      const x0 = pt[0];
      const y0 = pt[1];
      const z0 = pt[2];
      // Rotate around Y
      const x1 = x0 * cosY - z0 * sinY;
      const z1 = x0 * sinY + z0 * cosY;
      // Rotate around X
      const y2 = y0 * cosX - z1 * sinX;
      const z2 = y0 * sinX + z1 * cosX;
      const scale = focal / Math.max(20, camDist - z2);
      return { x: cx + x1 * scale, y: cy - y2 * scale, z: z2, s: scale };
    }

    function drawPolyline(pts, stroke, lineWidth = 1.25, dash = null, fill = null) {
      ctx.beginPath();
      for (let i = 0; i < pts.length; i += 1) {
        const p = project(pts[i]);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      if (fill) {
        ctx.closePath();
        ctx.fillStyle = fill;
        ctx.fill();
      }
      if (stroke) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = lineWidth;
        ctx.setLineDash(dash || []);
        ctx.stroke();
      }
      ctx.setLineDash([]);
    }

    function drawSegment(a, b, stroke, lineWidth = 1, dash = null) {
      const pa = project(a);
      const pb = project(b);
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth;
      ctx.setLineDash(dash || []);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    function drawCylinderSideSilhouettes(radius, yTop, yBot, stroke, lineWidth = 1.25, cx0 = 0, cz0 = 0) {
      // Tangent angles perpendicular to view direction in XZ plane
      const tangentA = -rotY;
      const tangentB = -rotY + Math.PI;
      for (const ang of [tangentA, tangentB]) {
        const x = cx0 + Math.cos(ang) * radius;
        const z = cz0 + Math.sin(ang) * radius;
        drawSegment([x, yTop, z], [x, yBot, z], stroke, lineWidth);
      }
    }

    // 1. Base polar reference grid
    gridRings.forEach((ringPts) => drawPolyline(ringPts, pal.grid, 0.85));
    gridSpokes.forEach(([a, b]) => drawSegment(a, b, pal.grid, 0.75));

    // 2. Subtle pulsing scan ring on base plane
    const scanProgress = motionEnabled ? (elapsed * 0.30) % 1 : 0.45;
    const scanRadius = 6 + scanProgress * 44;
    const scanAlpha = (1 - scanProgress) * (isLight ? 0.34 : 0.42);
    drawPolyline(circlePoints(scanRadius, -14.8, 56), `${pal.scan}${scanAlpha.toFixed(3)})`, 1.1);

    // 3. CAD dashed centerlines (X / Z / Y)
    drawSegment([-46, 0, 0], [46, 0, 0], pal.axis, 1, [7, 4, 2, 4]);
    drawSegment([0, 0, -46], [0, 0, 46], pal.axis, 1, [7, 4, 2, 4]);
    drawSegment([0, -14, 0], [0, 20, 0], pal.axis, 1, [7, 4, 2, 4]);

    // 4. Main outer flange body
    drawPolyline(outerBot, pal.primarySoft, 1.1, null, pal.sideFill);
    // Subtle vertical rib guides around outer flange
    for (let i = 0; i < 8; i += 1) {
      const a = (i / 8) * Math.PI * 2;
      drawSegment([Math.cos(a) * 34, 4, Math.sin(a) * 34], [Math.cos(a) * 34, -4, Math.sin(a) * 34], pal.primarySoft, 0.65);
    }
    drawCylinderSideSilhouettes(34, 4, -4, pal.primary, 1.4);
    drawPolyline(outerTop, pal.primary, 1.45, null, pal.flangeFill);
    drawPolyline(chamferTop, pal.primarySoft, 0.9);

    // 5. Four bolt-circle holes
    holes.forEach((h) => {
      drawPolyline(h.bot, pal.primarySoft, 0.9);
      drawCylinderSideSilhouettes(4.4, 4.1, -4.1, pal.primarySoft, 0.95, h.cx, h.cz);
      drawPolyline(h.top, pal.primary, 1.25);
    });

    // 6. Central raised hub & through-bore
    drawPolyline(hubBase, pal.cyanSoft, 1.0);
    drawCylinderSideSilhouettes(17.5, 7, 4, pal.cyan, 1.25);
    drawPolyline(hubTop, pal.cyan, 1.4, null, pal.hubFill);
    drawPolyline(boreBot, pal.cyanSoft, 1.0);
    drawCylinderSideSilhouettes(11.5, 7, -5, pal.cyan, 1.25);
    drawPolyline(boreTop, pal.cyan, 1.5);

    // 7. Depth-sorted floating inspection bubbles + dashed leaders
    const projectedBubbles = bubbles.map((b, idx) => {
      const bob = motionEnabled ? Math.sin(elapsed * 1.5 + idx * 1.65) * 1.1 : 0;
      const worldPos = [b.pos[0], b.pos[1] + bob, b.pos[2]];
      return {
        number: b.number,
        anchor: project(b.anchor),
        p: project(worldPos),
      };
    });
    projectedBubbles.sort((a, b) => a.p.z - b.p.z);

    projectedBubbles.forEach(({ number, anchor, p }) => {
      // Leader line
      ctx.beginPath();
      ctx.moveTo(anchor.x, anchor.y);
      ctx.lineTo(p.x, p.y);
      ctx.strokeStyle = pal.leader;
      ctx.lineWidth = 1.15;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Anchor dot on part feature
      ctx.beginPath();
      ctx.arc(anchor.x, anchor.y, 2.3, 0, Math.PI * 2);
      ctx.fillStyle = pal.cyan;
      ctx.fill();

      // Bubble badge
      const radius = Math.max(9.5, Math.min(13, 11.2 * (p.s / (focal / camDist))));
      ctx.save();
      ctx.shadowColor = pal.bubbleShadow;
      ctx.shadowBlur = 8;
      ctx.shadowOffsetY = 2;
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = pal.bubbleBg;
      ctx.fill();
      ctx.restore();

      const grad = ctx.createLinearGradient(p.x - radius, p.y - radius, p.x + radius, p.y + radius);
      grad.addColorStop(0, pal.bubbleBorderA);
      grad.addColorStop(1, pal.bubbleBorderB);
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.lineWidth = 1.8;
      ctx.strokeStyle = grad;
      ctx.stroke();

      ctx.fillStyle = pal.bubbleText;
      ctx.font = `700 ${Math.round(radius * 1.05)}px Inter, "PingFang SC", system-ui, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(number, p.x, p.y + 0.5);
    });
  }

  art.classList.add("is-3d-ready");
  requestAnimationFrame(renderFrame);
}
