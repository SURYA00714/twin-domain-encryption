/**
 * Interactive 3D Dotted & Banded-ASCII Horizon Globe with Animated Arcs
 * - Fibonacci-lattice 3D sphere shaded by a distant directional sun
 * - Banded ASCII glyphs on lit hemisphere + luminous atmospheric rim
 * - Animated 3D great-circle data arcs & tilted orbital ring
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
  let rotY = 0.4;
  let rotX = 0.22;
  let velY = 0.0028;
  let velX = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let pulse = 0;
  let rafId = null;

  // Distant sun direction (normalized)
  const sun = { x: 0.58, y: -0.52, z: 0.62 };
  const sunLen = Math.hypot(sun.x, sun.y, sun.z);
  sun.x /= sunLen;
  sun.y /= sunLen;
  sun.z /= sunLen;

  const ASCII_BANDS = ["·", ":", "+", "*", "#"];

  // Precompute Fibonacci sphere points (zero per-frame allocations)
  const NUM_POINTS = 720;
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  const points = [];
  for (let i = 0; i < NUM_POINTS; i++) {
    const y = 1 - (i / (NUM_POINTS - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = goldenAngle * i;
    const x = Math.cos(theta) * r;
    const z = Math.sin(theta) * r;
    // Slight continental / band clustering using deterministic trig
    const band = Math.sin(y * 7.5 + Math.cos(theta * 3.0) * 1.4);
    points.push({ x, y, z, isLand: band > -0.15 });
  }

  // Animated 3D arcs between pairs of surface coordinates
  const arcDefs = [
    { a: [0.4, 0.7, 0.58], b: [-0.6, 0.45, 0.65], speed: 0.009, offset: 0.0 },
    { a: [-0.75, 0.2, 0.62], b: [0.5, -0.25, 0.82], speed: 0.007, offset: 0.35 },
    { a: [0.15, 0.85, 0.5], b: [0.82, 0.1, 0.55], speed: 0.011, offset: 0.65 },
    { a: [-0.3, 0.78, -0.55], b: [0.45, 0.62, 0.64], speed: 0.008, offset: 0.18 },
  ].map((arc) => {
    const norm = (v) => {
      const l = Math.hypot(v[0], v[1], v[2]);
      return [v[0] / l, v[1] / l, v[2] / l];
    };
    const p0 = norm(arc.a);
    const p2 = norm(arc.b);
    const mid = [p0[0] + p2[0], p0[1] + p2[1], p0[2] + p2[2]];
    const ml = Math.hypot(mid[0], mid[1], mid[2]) || 1;
    // Elevated control point for curved arc above surface
    const p1 = [(mid[0] / ml) * 1.38, (mid[1] / ml) * 1.38, (mid[2] / ml) * 1.38];
    return { p0, p1, p2, speed: arc.speed, offset: arc.offset };
  });

  // Tilted orbital ring
  const ringPts = [];
  for (let i = 0; i < 84; i++) {
    const a = (i / 84) * Math.PI * 2;
    const x = Math.cos(a) * 1.24;
    const y = Math.sin(a) * 1.24 * Math.sin(0.28);
    const z = Math.sin(a) * 1.24 * Math.cos(0.28);
    ringPts.push([x, y - 0.05, z]);
  }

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

    // Center globe near bottom horizon so upper hemisphere rises dramatically
    const radius = Math.min(width * 0.44, height * 0.92);
    const cx = width * 0.5;
    const cy = height * 0.98;

    // Atmospheric rim glow behind globe
    const glow = ctx.createRadialGradient(
      cx + radius * 0.15,
      cy - radius * 0.35,
      radius * 0.45,
      cx,
      cy,
      radius * 1.22
    );
    glow.addColorStop(0, "rgba(0, 255, 102, 0.16)");
    glow.addColorStop(0.55, "rgba(0, 255, 102, 0.06)");
    glow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.22, Math.PI, 0);
    ctx.fill();

    // Globe base sphere silhouette + crisp horizon rim
    const sphereGrad = ctx.createRadialGradient(
      cx + radius * 0.32,
      cy - radius * 0.45,
      radius * 0.1,
      cx,
      cy,
      radius
    );
    sphereGrad.addColorStop(0, "rgba(10, 28, 18, 0.92)");
    sphereGrad.addColorStop(0.75, "rgba(2, 8, 5, 0.98)");
    sphereGrad.addColorStop(1, "rgba(0, 255, 102, 0.22)");
    ctx.fillStyle = sphereGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fill();

    // Tilted orbital ring (back half then front half)
    ctx.beginPath();
    ringPts.forEach((pt, idx) => {
      const [rxp, ryp] = rotatePoint(pt[0], pt[1], pt[2], rotX * 0.3, rotY * 0.5);
      const sx = cx + rxp * radius;
      const sy = cy + ryp * radius;
      if (idx === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    });
    ctx.closePath();
    ctx.strokeStyle = "rgba(0, 255, 102, 0.28)";
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Draw Dotted + Banded ASCII sphere points
    ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    for (let i = 0; i < NUM_POINTS; i++) {
      const p = points[i];
      const [x, y, z] = rotatePoint(p.x, p.y, p.z, rotX, rotY);
      if (z < -0.08) continue; // cull back hemisphere

      const sx = cx + x * radius;
      const sy = cy + y * radius;
      if (sy > height + 10) continue;

      // Distant sun lambertian illumination
      const light = Math.max(0, x * sun.x + y * sun.y + z * sun.z);
      const rim = Math.pow(1 - Math.max(0, z), 2.4);
      const intensity = Math.min(1, light * 0.85 + rim * 0.45 + pulse * 0.25);

      if (p.isLand && intensity > 0.22) {
        const glyphIdx = Math.min(
          ASCII_BANDS.length - 1,
          Math.floor(intensity * ASCII_BANDS.length)
        );
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.28 + intensity * 0.72).toFixed(2)})`;
        ctx.fillText(ASCII_BANDS[glyphIdx], sx, sy);
      } else {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.08 + intensity * 0.32).toFixed(2)})`;
        ctx.fillRect(sx - 1, sy - 1, 2, 2);
      }
    }

    // Draw Animated Great-Circle Arcs & Traveling Data Packets
    const tSec = now * 0.001;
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
      ctx.strokeStyle = "rgba(0, 255, 102, 0.36)";
      ctx.lineWidth = 1.3;
      ctx.stroke();

      // Animated packet along quadratic bezier
      const u = (tSec * arc.speed * 18 + arc.offset) % 1;
      const inv = 1 - u;
      const px = inv * inv * sx0 + 2 * inv * u * sx1 + u * u * sx2;
      const py = inv * inv * sy0 + 2 * inv * u * sy1 + u * u * sy2;

      if (py <= height) {
        ctx.beginPath();
        ctx.arc(px, py, 2.8 + pulse * 1.5, 0, Math.PI * 2);
        ctx.fillStyle = "#00ff66";
        ctx.fill();
      }
    }

    if (!dragging && !reducedMotion) {
      rotY += velY;
      rotX += velX;
      velX *= 0.94;
      velY = velY * 0.98 + 0.0028 * 0.02;
    }
    if (pulse > 0.01) pulse *= 0.92;

    if (!reducedMotion && !document.hidden) {
      rafId = requestAnimationFrame(render);
    } else if (!reducedMotion) {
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
