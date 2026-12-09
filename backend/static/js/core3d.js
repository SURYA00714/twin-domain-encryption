/**
 * Interactive 3D Dual-Domain Cryptographic Core (Pure Canvas 3D Projection)
 * Zero external dependencies, clamped DPR <= 2, reduced-motion aware.
 */
(() => {
  const canvas = document.getElementById("crypto-3d-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let width = 0;
  let height = 0;
  let dpr = 1;
  let rotX = 0.35;
  let rotY = 0.6;
  let velX = 0.0025;
  let velY = 0.0045;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let pulse = 0;
  let rafId = null;

  // Icosahedron vertices & edges for central cryptographic lattice
  const phi = (1 + Math.sqrt(5)) / 2;
  const rawVerts = [
    [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
    [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
    [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1],
  ].map(([x, y, z]) => {
    const len = Math.hypot(x, y, z);
    return [x / len, y / len, z / len];
  });

  const edges = [];
  for (let i = 0; i < rawVerts.length; i++) {
    for (let j = i + 1; j < rawVerts.length; j++) {
      const d = Math.hypot(
        rawVerts[i][0] - rawVerts[j][0],
        rawVerts[i][1] - rawVerts[j][1],
        rawVerts[i][2] - rawVerts[j][2]
      );
      if (d < 1.15) edges.push([i, j]);
    }
  }

  // Orbiting Domain A & Domain B ring points
  const ringPoints = (count, radius, tiltX, tiltZ) => {
    const pts = [];
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2;
      let x = Math.cos(a) * radius;
      let y = Math.sin(a) * radius;
      let z = 0;
      // tilt around X
      const y1 = y * Math.cos(tiltX) - z * Math.sin(tiltX);
      const z1 = y * Math.sin(tiltX) + z * Math.cos(tiltX);
      // tilt around Z
      const x2 = x * Math.cos(tiltZ) - y1 * Math.sin(tiltZ);
      const y2 = x * Math.sin(tiltZ) + y1 * Math.cos(tiltZ);
      pts.push([x2, y2, z1]);
    }
    return pts;
  };

  function resize() {
    const rect = canvas.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = rect.width;
    height = rect.height;
    canvas.width = Math.max(1, Math.floor(width * dpr));
    canvas.height = Math.max(1, Math.floor(height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function project([x, y, z], rx, ry, scale) {
    // Rotate Y
    const x1 = x * Math.cos(ry) - z * Math.sin(ry);
    const z1 = x * Math.sin(ry) + z * Math.cos(ry);
    // Rotate X
    const y2 = y * Math.cos(rx) - z1 * Math.sin(rx);
    const z2 = y * Math.sin(rx) + z1 * Math.cos(rx);
    const fov = 3.2 / (3.2 - z2);
    return {
      sx: width / 2 + x1 * scale * fov,
      sy: height / 2 + y2 * scale * fov,
      depth: z2,
    };
  }

  function drawRing(pts, rx, ry, scale, color, alpha) {
    ctx.beginPath();
    pts.forEach((p, idx) => {
      const pr = project(p, rx, ry, scale);
      if (idx === 0) ctx.moveTo(pr.sx, pr.sy);
      else ctx.lineTo(pr.sx, pr.sy);
    });
    ctx.closePath();
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha;
    ctx.lineWidth = 1.25;
    ctx.stroke();
    ctx.globalAlpha = 1;
  }

  function render(t) {
    ctx.clearRect(0, 0, width, height);
    const scale = Math.min(width, height) * 0.25 * (1 + pulse * 0.08);

    // Draw Domain A & Domain B orbital shields
    const ringA = ringPoints(48, 1.48, 0.9, 0.35);
    const ringB = ringPoints(48, 1.72, -0.85, -0.45);
    drawRing(ringA, rotX + t * 0.0004, rotY - t * 0.0006, scale, "#00ff66", 0.45);
    drawRing(ringB, rotX - t * 0.0005, rotY + t * 0.0005, scale, "#10b981", 0.28);

    // Project lattice vertices
    const projected = rawVerts.map((v) => project(v, rotX, rotY, scale));

    // Draw edges with depth shading
    for (const [i, j] of edges) {
      const a = projected[i];
      const b = projected[j];
      const avgDepth = (a.depth + b.depth) * 0.5;
      const alpha = Math.max(0.18, Math.min(0.95, 0.52 + avgDepth * 0.35));
      ctx.beginPath();
      ctx.moveTo(a.sx, a.sy);
      ctx.lineTo(b.sx, b.sy);
      ctx.strokeStyle = `rgba(0, 255, 102, ${alpha.toFixed(2)})`;
      ctx.lineWidth = 1.4;
      ctx.stroke();
    }

    // Draw glowing nodes
    for (const p of projected) {
      const r = Math.max(2, 3.2 + p.depth * 1.4);
      ctx.beginPath();
      ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2);
      ctx.fillStyle = p.depth > 0 ? "#00ff66" : "#065f46";
      ctx.fill();
    }

    if (!dragging && !reducedMotion) {
      rotX += velX;
      rotY += velY;
    }
    if (pulse > 0) pulse *= 0.92;

    if (!reducedMotion) {
      rafId = requestAnimationFrame(render);
    }
  }

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    pulse = 1;
  });
  window.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    rotY += dx * 0.008;
    rotX += dy * 0.008;
    lastX = e.clientX;
    lastY = e.clientY;
  });
  window.addEventListener("pointerup", () => { dragging = false; });
  window.addEventListener("resize", resize);
  window.addEventListener("pagehide", () => {
    if (rafId) cancelAnimationFrame(rafId);
  });

  resize();
  render(0);
})();
