/**
 * Large Half-Horizon 3D Dotted Earth Globe with Real Continent Polygons & Network Signals
 * - 2,400 Fibonacci-lattice points tested once at startup against real Earth landmass polygons
 * - Pulsing country network-sharing beacons + animated 3D great-circle arcs
 * - Tilted orbital ring + diagonal data streaks + smooth bottom fade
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
  let rotY = -0.35;
  let rotX = 0.25;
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

  // Simplified real Earth continent polygons [lat, lon] in degrees
  const LAND_POLYGONS = [
    // North America
    [[70,-162],[71,-135],[69,-95],[62,-76],[53,-56],[45,-62],[40,-74],[30,-81],[25,-81],[28,-96],[20,-97],[16,-92],[10,-84],[9,-78],[16,-88],[21,-90],[22,-105],[32,-117],[48,-125],[58,-137],[61,-152],[65,-168]],
    // Greenland
    [[82,-35],[78,-18],[70,-22],[60,-44],[66,-54],[76,-68],[81,-55]],
    // South America
    [[11,-74],[10,-62],[5,-52],[0,-50],[-6,-35],[-15,-39],[-23,-42],[-34,-53],[-42,-65],[-54,-68],[-52,-74],[-40,-73],[-20,-70],[-5,-81],[4,-77]],
    // Africa
    [[36,-6],[37,10],[32,15],[31,32],[22,37],[12,44],[11,51],[2,45],[-10,40],[-25,35],[-34,25],[-34,18],[-20,13],[-6,12],[4,9],[5,-4],[10,-15],[21,-17]],
    // Europe
    [[36,-9],[43,-9],[44,-2],[49,-4],[54,8],[58,10],[62,5],[70,20],[69,32],[60,30],[55,20],[48,18],[44,12],[41,16],[38,15],[41,28],[45,29],[40,24],[38,22],[40,3],[36,-5]],
    // Asia
    [[42,28],[42,40],[45,48],[55,60],[68,68],[73,105],[70,145],[65,175],[55,160],[44,145],[40,130],[35,129],[30,122],[22,114],[16,108],[10,104],[2,103],[8,98],[16,96],[22,90],[15,80],[8,77],[20,72],[25,62],[26,56],[29,48],[22,39],[31,34],[36,36],[40,29]],
    // Australia
    [[-12,130],[-14,142],[-25,153],[-37,150],[-38,141],[-34,135],[-32,126],[-34,115],[-22,114],[-16,123]],
    // UK & Japan & Madagascar accents
    [[58,-6],[58,-2],[51,1],[50,-5],[54,-5]],
    [[44,144],[40,141],[35,140],[33,130],[36,136],[41,140]],
    [[-12,49],[-18,50],[-25,47],[-25,44],[-16,45]],
  ];

  function pointInPoly(lat, lon, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const yi = poly[i][0], xi = poly[i][1];
      const yj = poly[j][0], xj = poly[j][1];
      const intersect =
        yi > lat !== yj > lat &&
        lon < ((xj - xi) * (lat - yi)) / (yj - yi + 1e-9) + xi;
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function isContinent(latDeg, lonDeg) {
    for (const poly of LAND_POLYGONS) {
      if (pointInPoly(latDeg, lonDeg, poly)) return true;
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

  // 2,400 Fibonacci sphere points pre-tagged with real Earth continents
  const NUM_POINTS = 2400;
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

  // Country network-sharing hubs
  const HUBS = [
    { name: "US-NYC", vec: latLonToVec(40.7, -74.0) },
    { name: "EU-LON", vec: latLonToVec(51.5, -0.1) },
    { name: "IN-BOM", vec: latLonToVec(19.1, 72.8) },
    { name: "JP-TYO", vec: latLonToVec(35.7, 139.7) },
    { name: "BR-GRU", vec: latLonToVec(-23.5, -46.6) },
    { name: "AU-SYD", vec: latLonToVec(-33.8, 151.2) },
  ];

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

  const ringPts = [];
  for (let i = 0; i < 108; i++) {
    const a = (i / 108) * Math.PI * 2;
    ringPts.push([
      Math.cos(a) * 1.24,
      Math.sin(a) * 1.24 * Math.sin(0.22) - 0.04,
      Math.sin(a) * 1.24 * Math.cos(0.22),
    ]);
  }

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

    const radius = Math.min(width * 0.44, height * 0.88);
    const cx = width * 0.5;
    const cy = height * 0.96;
    const tSec = now * 0.001;

    // Diagonal streaks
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

    // Atmospheric rim glow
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

    // Globe sphere body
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

    // Dotted Earth Continents
    for (let i = 0; i < NUM_POINTS; i++) {
      const p = points[i];
      const [x, y, z] = rotatePoint(p.x, p.y, p.z, rotX, rotY);
      if (z < -0.02) continue;
      const sx = cx + x * radius;
      const sy = cy + y * radius;
      if (sy > height + 6) continue;

      const light = Math.max(0, x * sun.x + y * sun.y + z * sun.z);
      const rim = Math.pow(1 - Math.max(0, z), 2.1);
      const intensity = Math.min(1, light * 0.85 + rim * 0.5 + pulse * 0.25);

      if (p.isLand) {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.58 + intensity * 0.42).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(sx, sy, 2.0, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = `rgba(0, 255, 102, ${(0.06 + intensity * 0.14).toFixed(2)})`;
        ctx.fillRect(sx - 0.6, sy - 0.6, 1.2, 1.2);
      }
    }

    // Country Network Signal Beacons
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

    // Animated Network Arcs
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
