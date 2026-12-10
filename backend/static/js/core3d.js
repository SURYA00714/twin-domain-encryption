/**
 * Large Interactive 3D Dotted & Banded-ASCII Globe with Animated Arcs & Shooting Streaks
 * - 1400 Fibonacci-lattice sphere points with luminous distant-sun shading
 * - Prominent tilted orbital ring + 5 animated 3D great-circle data arcs
 * - Diagonal data-packet streaks matching cybersecurity reference aesthetic
 * - Drag-to-rotate with inertia, click-to-pulse, DPR <= 2, zero dependencies
 */
(() => {
  const canvas = document.getElementById("crypto-3d-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let width = 0;
  let height = 0;
  let dpr = 1;
  let rotY = 0.45;
  let rotX = 0.24;
  let velY = 0.0026;
  let velX = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let pulse = 0;
  let rafId = null;

  const sun = { x: 0.55, y: -0.58, z: 0.6 };
  const sunLen = Math.hypot(sun.x, sun.y, sun.z);
  sun.x /= sunLen;
  sun.y /= sunLen;
  sun.z /= sunLen;

  const ASCII_BANDS = ["·", ":", "+", "*", "#"];

  // Dense 1400-point Fibonacci sphere for unmistakable continental silhouette
  const NUM_POINTS = 1400;
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  const points = [];
  for (let i = 0; i < NUM_POINTS; i++) {
    const y = 1 - (i / (NUM_POINTS - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = goldenAngle * i;
    const x = Math.cos(theta) * r;
    const z = Math.sin(theta) * r;
    const continent =
      Math.sin(y * 6.5 + Math.cos(theta * 2.5) * 1.6) +
      0.5 * Math.cos(theta * 4.0 - y * 3.0);
    points.push({ x, y, z, isLand: continent > 0.05 });
  }

  // Animated 3D great-circle arcs
  const arcDefs = [
    { a: [0.35, 0.72, 0.58], b: [-0.62, 0.44, 0.65], speed: 0.011, offset: 0.0 },
    { a: [-0.78, 0.22, 0.58], b: [0.55, -0.22, 0.8], speed: 0.008, offset: 0.32 },
    { a: [0.12, 0.86, 0.48], b: [0.84, 0.08, 0.52], speed: 0.013, offset: 0.61 },
    { a: [-0.32, 0.78, -0.52], b: [0.48, 0.6, 0.62], speed: 0.009, offset: 0.19 },
    { a: [-0.55, -0.35, 0.75], b: [0.68, 0.35, 0.64], speed: 0.01, offset: 0.48 },
  ].map((arc) => {
    const norm = (v) => {
      const l = Math.hypot(v[0], v[1], v[2]);
      return [v[0] / l, v[1] / l, v[2] / l];
    };
    const p0 = norm(arc.a);
    const p2 = norm(arc.b);
    const mid = [p0[0] + p2[0], p0[1] + p2[1], p0[2] + p2[2]];
    const ml = Math.hypot(mid[0], mid[1], mid[2]) || 1;
    const p1 = [(mid[0] / ml) * 1.38, (mid[1] / ml) * 1.38, (mid[2] / ml) * 1.38];
    return { p0, p1, p2, speed: arc.speed, offset: arc.offset };
  });

  // Tilted orbital ring
  const ringPts = [];
  for (let i = 0; i < 100; i++) {
    const a = (i / 100) * Math.PI * 2;
    ringPts.push([
      Math.cos(a) * 1.24,
      Math.sin(a) * 1.24 * Math.sin(0.24) - 0.04,
      Math.sin(a) * 1.24 * Math.cos(0.24),
    ]);
  }

  // Diagonal shooting-star data streaks
  const streaks = [
    { x: 0.14, y: 0.25, len: 95, speed: 0.004, phase: 0.1 },
    { x: 0.84, y: 0.22, len: 70, speed: 0.0032, phase: 0.55 },
    { x: 0.78, y: 0.62, len: 85, speed: 0.0038, phase: 0.82 },
  ];

  function resize() {
    const rect = canvas.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = rect.width;
    height = rect.height;
    canvas.width = Math.max(1, Math.floor(width * dpr));
    canvas.height = Math.max(1, Math.floor(height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function rotatePoint(x, y, z, rx, ry) {
    const cosY = Math.cos(ry);
    const sinY = Math.sin(ry);
    const x1 = x * cosY - z * sinY;
    const z1 = x * sinY + z * cosY;

    const cosX = Math.cos(rx);
    const sinX = Math.sin(rx);
    const y2 = y * cosX - z1 * sinX;
    const z2 = y * sinX + z1 * cosX;
    return [x1, y2, z2];
  }

  function render(now) {
    ctx.clearRect(0, 0, width, height);

    // Large globe centered behind lower-middle of hero (matching reference scale)
    const radius = Math.min(width * 0.42, height * 0.62);
    const cx = width * 0.5;
    const cy = height * 0.66;

    // Shooting-star diagonal streaks
    const tSec = now * 0.001;
    for (const s of streaks) {
      const prog = (tSec * s.speed * 45 + s.phase) % 1.4;
      const sx = s.x * width - prog * 140;
      const sy = s.y * height + prog * 140;
      const grad = ctx.createLinearGradient(sx, sy, sx + s.len, sy - s.len);
      grad.addColorStop(0, "rgba(0, 255, 102, 0.9)");
      grad.addColorStop(1, "rgba(0, 255, 102, 0)");
      ctx.strokeStyle = grad;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + s.len, sy - s.len);
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(sx, sy, 2.2, 0, Math.PI * 2);
      ctx.fillStyle = "#ecfdf5";
      ctx.fill();
    }

    // Outer atmospheric emerald/cyan glow
    const glow = ctx.createRadialGradient(
      cx + radius * 0.12,
      cy - radius * 0.35,
      radius * 0.5,
      cx,
      cy,
      radius * 1.28
    );
    glow.addColorStop(0, "rgba(0, 255, 102, 0.24)");
    glow.addColorStop(0.55, "rgba(0, 255, 102, 0.09)");
    glow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.28, 0, Math.PI * 2);
    ctx.fill();

    // Globe sphere body + bright horizon edge
    const sphereGrad = ctx.createRadialGradient(
      cx + radius * 0.28,
      cy - radius * 0.42,
      radius * 0.08,
      cx,
      cy,
      radius
    );
    sphereGrad.addColorStop(0, "rgba(12, 42, 26, 0.85)");
    sphereGrad.addColorStop(0.72, "rgba(3, 12, 8, 0.94)");
    sphereGrad.addColorStop(1, "rgba(0, 255, 102, 0.35)");
    ctx.fillStyle = sphereGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "rgba(0, 255, 102, 0.45)";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    // Tilted orbital ring
    ctx.beginPath();
    ringPts.forEach((pt, idx) => {
      const [rxp, ryp] = rotatePoint(pt[0], pt[1], pt[2], rotX * 0.25, rotY * 0.4);
      const sx = cx + rxp * radius;
      const sy = cy + ryp * radius;
      if (idx === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    });
    ctx.closePath();
    ctx.strokeStyle = "rgba(0, 255, 102, 0.42)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Dense Dotted & Banded-ASCII Sphere
    ctx.font = "600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    for (let i = 0; i < NUM_POINTS; i++) {
      const p = points[i];
      const [x, y, z] = rotatePoint(p.x, p.y, p.z, rotX, rotY);
      if (z < -0.05) continue;

      const sx = cx + x * radius;
      const sy = cy + y * radius;

      const light = Math.max(0, x * sun.x + y * sun.y + z * sun.z);
      const rim = Math.pow(1 - Math.max(0, z), 2.1);
      const intensity = Math.min(1, light * 0.85 + rim * 0.55 + pulse * 0.25);

      if (p.isLand) {
        const glyphIdx = Math.min(
          ASCII_BANDS.length - 1,
          Math.floor(intensity * ASCII_BANDS.length)
        );
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.42 + intensity * 0.58).toFixed(2)})`;
        ctx.fillText(ASCII_BANDS[glyphIdx], sx, sy);
      } else {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.12 + intensity * 0.35).toFixed(2)})`;
        ctx.fillRect(sx - 1, sy - 1, 2, 2);
      }
    }

    // Animated Great-Circle Arcs & Traveling Packets
    for (const arc of arcDefs) {
      const [x0, y0, z0] = rotatePoint(...arc.p0, rotX, rotY);
      const [x1, y1, z1] = rotatePoint(...arc.p1, rotX, rotY);
      const [x2, y2, z2] = rotatePoint(...arc.p2, rotX, rotY);
      if (z0 < -0.2 && z2 < -0.2) continue;

      const sx0 = cx + x0 * radius, sy0 = cy + y0 * radius;
      const sx1 = cx + x1 * radius, sy1 = cy + y1 * radius;
      const sx2 = cx + x2 * radius, sy2 = cy + y2 * radius;

      ctx.beginPath();
      ctx.moveTo(sx0, sy0);
      ctx.quadraticCurveTo(sx1, sy1, sx2, sy2);
      ctx.strokeStyle = "rgba(0, 255, 102, 0.52)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      const u = (tSec * arc.speed * 18 + arc.offset) % 1;
      const inv = 1 - u;
      const px = inv * inv * sx0 + 2 * inv * u * sx1 + u * u * sx2;
      const py = inv * inv * sy0 + 2 * inv * u * sy1 + u * u * sy2;

      ctx.beginPath();
      ctx.arc(px, py, 3.2 + pulse * 1.5, 0, Math.PI * 2);
      ctx.fillStyle = "#ecfdf5";
      ctx.fill();
    }

    if (!dragging && !reducedMotion) {
      rotY += velY;
      rotX += velX;
      velX *= 0.94;
      velY = velY * 0.98 + 0.0026 * 0.02;
    }
    if (pulse > 0.01) pulse *= 0.92;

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
    velY = dx * 0.004;
    velX = dy * 0.003;
    rotY += velY;
    rotX = Math.max(-0.55, Math.min(0.65, rotX + velX));
    lastX = e.clientX;
    lastY = e.clientY;
  });
  window.addEventListener("pointerup", () => { dragging = false; });
  window.addEventListener("resize", resize);
  window.addEventListener("pagehide", () => {
    if (rafId) cancelAnimationFrame(rafId);
  });

  resize();
  if (reducedMotion) {
    render(0);
  } else {
    rafId = requestAnimationFrame(render);
  }
})();
