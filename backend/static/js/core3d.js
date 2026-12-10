/**
 * Large Half-Horizon 3D Dotted Globe with Real Continent Clusters & Network-Sharing Signals
 * - Real lat/lon continent bounding masks for recognizable Earth landmasses
 * - Pulsing country/hub signal beacons + animated 3D great-circle network arcs
 * - Tilted orbital ring + diagonal data-packet streaks
 * - Smooth bottom fade, drag-to-rotate with inertia, DPR <= 2, zero dependencies
 */
(() => {
  const canvas = document.getElementById("crypto-3d-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let width = 0;
  let height = 0;
  let dpr = 1;
  let rotY = -0.35;
  let rotX = 0.28;
  let velY = 0.0022;
  let velX = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let pulse = 0;
  let rafId = null;

  const sun = { x: 0.52, y: -0.62, z: 0.58 };
  const sunLen = Math.hypot(sun.x, sun.y, sun.z);
  sun.x /= sunLen;
  sun.y /= sunLen;
  sun.z /= sunLen;

  // Approximate continent lat/lon boxes (deg) for recognizable Earth dot-matrix
  const CONTINENTS = [
    // North America
    { latMin: 18, latMax: 68, lonMin: -162, lonMax: -58 },
    // South America
    { latMin: -52, latMax: 12, lonMin: -80, lonMax: -36 },
    // Europe
    { latMin: 36, latMax: 70, lonMin: -10, lonMax: 42 },
    // Africa
    { latMin: -34, latMax: 35, lonMin: -17, lonMax: 50 },
    // Asia
    { latMin: 8, latMax: 72, lonMin: 42, lonMax: 145 },
    // Australia
    { latMin: -39, latMax: -12, lonMin: 114, lonMax: 153 },
  ];

  function isContinent(latDeg, lonDeg) {
    for (const c of CONTINENTS) {
      if (latDeg >= c.latMin && latDeg <= c.latMax && lonDeg >= c.lonMin && lonDeg <= c.lonMax) {
        // Organic coastal noise
        const edge =
          Math.sin(latDeg * 0.22 + lonDeg * 0.14) +
          0.6 * Math.cos(lonDeg * 0.19 - latDeg * 0.17);
        return edge > -0.35;
      }
    }
    return false;
  }

  function latLonToVec(latDeg, lonDeg) {
    const lat = (latDeg * Math.PI) / 180;
    const lon = (lonDeg * Math.PI) / 180;
    return [
      Math.cos(lat) * Math.cos(lon),
      -Math.sin(lat),
      Math.cos(lat) * Math.sin(lon),
    ];
  }

  // Build 1600 Fibonacci sphere points tagged with real continent mask
  const NUM_POINTS = 1600;
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  const points = [];
  for (let i = 0; i < NUM_POINTS; i++) {
    const y = 1 - (i / (NUM_POINTS - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = goldenAngle * i;
    const x = Math.cos(theta) * r;
    const z = Math.sin(theta) * r;
    const latDeg = (Math.asin(-y) * 180) / Math.PI;
    const lonDeg = (Math.atan2(z, x) * 180) / Math.PI;
    points.push({ x, y, z, isLand: isContinent(latDeg, lonDeg) });
  }

  // Country network-sharing hubs (San Francisco, London, Mumbai, Tokyo, Sao Paulo, Sydney)
  const HUBS = [
    { name: "US-WEST", vec: latLonToVec(37.7, -122.4) },
    { name: "EU-LON", vec: latLonToVec(51.5, -0.1) },
    { name: "IN-BOM", vec: latLonToVec(19.1, 72.8) },
    { name: "JP-TYO", vec: latLonToVec(35.7, 139.7) },
    { name: "BR-GRU", vec: latLonToVec(-23.5, -46.6) },
    { name: "AU-SYD", vec: latLonToVec(-33.8, 151.2) },
  ];

  // Network-sharing arcs between hubs
  const ARC_PAIRS = [
    [0, 1, 0.011, 0.0],
    [1, 2, 0.013, 0.25],
    [2, 3, 0.01, 0.52],
    [0, 4, 0.009, 0.74],
    [2, 5, 0.012, 0.14],
    [1, 4, 0.008, 0.41],
  ].map(([i, j, speed, offset]) => {
    const p0 = HUBS[i].vec;
    const p2 = HUBS[j].vec;
    const mid = [p0[0] + p2[0], p0[1] + p2[1], p0[2] + p2[2]];
    const ml = Math.hypot(mid[0], mid[1], mid[2]) || 1;
    const p1 = [(mid[0] / ml) * 1.42, (mid[1] / ml) * 1.42, (mid[2] / ml) * 1.42];
    return { p0, p1, p2, speed, offset };
  });

  // Tilted orbital ring
  const ringPts = [];
  for (let i = 0; i < 108; i++) {
    const a = (i / 108) * Math.PI * 2;
    ringPts.push([
      Math.cos(a) * 1.24,
      Math.sin(a) * 1.24 * Math.sin(0.22) - 0.04,
      Math.sin(a) * 1.24 * Math.cos(0.22),
    ]);
  }

  // Diagonal shooting-star streaks
  const streaks = [
    { x: 0.12, y: 0.18, len: 95, speed: 0.0042, phase: 0.1 },
    { x: 0.86, y: 0.14, len: 75, speed: 0.0034, phase: 0.5 },
    { x: 0.76, y: 0.56, len: 85, speed: 0.0039, phase: 0.85 },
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

    // Half-globe anchored at bottom horizon (matching reference screenshot)
    const radius = Math.min(width * 0.44, height * 0.88);
    const cx = width * 0.5;
    const cy = height * 0.96;
    const tSec = now * 0.001;

    // Diagonal shooting-star data streaks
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

    // Outer atmospheric emerald halo
    const glow = ctx.createRadialGradient(
      cx + radius * 0.14,
      cy - radius * 0.36,
      radius * 0.5,
      cx,
      cy,
      radius * 1.26
    );
    glow.addColorStop(0, "rgba(0, 255, 102, 0.22)");
    glow.addColorStop(0.55, "rgba(0, 255, 102, 0.08)");
    glow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.26, Math.PI, 0);
    ctx.fill();

    // Globe sphere silhouette + bright horizon rim
    const sphereGrad = ctx.createRadialGradient(
      cx + radius * 0.28,
      cy - radius * 0.45,
      radius * 0.08,
      cx,
      cy,
      radius
    );
    sphereGrad.addColorStop(0, "rgba(10, 38, 22, 0.88)");
    sphereGrad.addColorStop(0.75, "rgba(2, 10, 6, 0.96)");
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
    ctx.strokeStyle = "rgba(0, 255, 102, 0.4)";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    // Dotted Continent Matrix
    for (let i = 0; i < NUM_POINTS; i++) {
      const p = points[i];
      const [x, y, z] = rotatePoint(p.x, p.y, p.z, rotX, rotY);
      if (z < -0.04) continue;
      const sx = cx + x * radius;
      const sy = cy + y * radius;
      if (sy > height + 6) continue;

      const light = Math.max(0, x * sun.x + y * sun.y + z * sun.z);
      const rim = Math.pow(1 - Math.max(0, z), 2.1);
      const intensity = Math.min(1, light * 0.85 + rim * 0.5 + pulse * 0.25);

      if (p.isLand) {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.48 + intensity * 0.52).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(sx, sy, 1.85, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.08 + intensity * 0.22).toFixed(2)})`;
        ctx.fillRect(sx - 0.75, sy - 0.75, 1.5, 1.5);
      }
    }

    // Pulsing Country Network-Sharing Signal Beacons
    for (let h = 0; h < HUBS.length; h++) {
      const [hx, hy, hz] = rotatePoint(...HUBS[h].vec, rotX, rotY);
      if (hz < 0) continue;
      const sx = cx + hx * radius;
      const sy = cy + hy * radius;
      if (sy > height) continue;

      const ringPhase = (tSec * 0.9 + h * 0.35) % 1;
      const signalR = 3 + ringPhase * 14;
      ctx.beginPath();
      ctx.arc(sx, sy, signalR, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(0, 255, 102, ${(1 - ringPhase) * 0.85})`;
      ctx.lineWidth = 1.3;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(sx, sy, 2.8, 0, Math.PI * 2);
      ctx.fillStyle = "#ecfdf5";
      ctx.fill();
    }

    // Animated Network-Sharing Great-Circle Arcs
    for (const arc of ARC_PAIRS) {
      const [x0, y0, z0] = rotatePoint(...arc.p0, rotX, rotY);
      const [x1, y1, z1] = rotatePoint(...arc.p1, rotX, rotY);
      const [x2, y2, z2] = rotatePoint(...arc.p2, rotX, rotY);
      if (z0 < -0.15 && z2 < -0.15) continue;

      const sx0 = cx + x0 * radius, sy0 = cy + y0 * radius;
      const sx1 = cx + x1 * radius, sy1 = cy + y1 * radius;
      const sx2 = cx + x2 * radius, sy2 = cy + y2 * radius;

      ctx.beginPath();
      ctx.moveTo(sx0, sy0);
      ctx.quadraticCurveTo(sx1, sy1, sx2, sy2);
      ctx.strokeStyle = "rgba(0, 255, 102, 0.55)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      const u = (tSec * arc.speed * 18 + arc.offset) % 1;
      const inv = 1 - u;
      const px = inv * inv * sx0 + 2 * inv * u * sx1 + u * u * sx2;
      const py = inv * inv * sy0 + 2 * inv * u * sy1 + u * u * sy2;

      if (py <= height) {
        ctx.beginPath();
        ctx.arc(px, py, 3.2 + pulse * 1.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ecfdf5";
        ctx.fill();
      }
    }

    if (!dragging && !reducedMotion) {
      rotY += velY;
      rotX += velX;
      velX *= 0.94;
      velY = velY * 0.98 + 0.0022 * 0.02;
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
    rotX = Math.max(-0.5, Math.min(0.65, rotX + velX));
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
