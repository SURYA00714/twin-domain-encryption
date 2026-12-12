/**
 * Non-interactive, performance-tuned cipher rain background for the landing page.
 * - DPR = 1, 30 FPS cap, sparse columns, pauses on hidden tab.
 * - Fades from top into AMOLED black without disturbing foreground text.
 */
(() => {
  const canvas = document.getElementById("cipher-rain-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d", { alpha: true });
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const glyphs = "0123456789ABCDEF01";
  const colWidth = 22;
  const fontSize = 14;
  const frameInterval = 34; // ~30 FPS for minimal CPU/battery impact

  let width = 0;
  let height = 0;
  let drops = [];
  let rafId = null;
  let lastTime = 0;

  function initGrid() {
    width = window.innerWidth;
    height = Math.min(window.innerHeight, 760);
    const activeColWidth = width < 768 ? 32 : colWidth;
    canvas.width = width;
    canvas.height = height;
    const cols = Math.ceil(width / activeColWidth);
    // Pre-seed across top rows so cipher streams are immediately visible on load
    drops = Array.from({ length: cols }, () => Math.floor(Math.random() * 18));
    ctx.font = `600 ${fontSize}px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`;
  }

  function step(now) {
    if (!document.hidden && now - lastTime >= frameInterval) {
      lastTime = now;

      // Gentle trail fade so streams stay clearly visible
      ctx.fillStyle = "rgba(0, 0, 0, 0.08)";
      ctx.fillRect(0, 0, width, height);

      for (let i = 0; i < drops.length; i++) {
        const y = drops[i] * fontSize;
        if (y > 0 && y < height) {
          const ch = glyphs[(Math.random() * glyphs.length) | 0];
          const isHead = Math.random() > 0.72;
          ctx.fillStyle = isHead ? "rgba(0, 255, 102, 0.88)" : "rgba(0, 255, 102, 0.36)";
          ctx.fillText(ch, i * colWidth, y);
        }
        if (y > height && Math.random() > 0.95) {
          drops[i] = 0;
        } else {
          drops[i] += 1;
        }
      }
    }
    if (!reducedMotion) {
      rafId = requestAnimationFrame(step);
    }
  }

  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(initGrid, 150);
  });
  window.addEventListener("pagehide", () => {
    if (rafId) cancelAnimationFrame(rafId);
  });

  initGrid();
  if (reducedMotion) {
    // Render one subtle static frame for reduced-motion users
    for (let i = 0; i < drops.length; i++) {
      drops[i] = Math.floor(Math.random() * 14);
    }
    step(frameInterval);
  } else {
    rafId = requestAnimationFrame(step);
  }
})();
