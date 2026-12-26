"use strict";
// Genie scroll: while the page scrolls, cards pinch a little in the direction of travel, then spring back when you stop.
// It only touches the CSS `scale` property (so existing transforms keep working) and does nothing for reduced motion.
// The effect is limited to a few percent so scores and names stay readable.
(function () {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const root = document.documentElement;
  const MAX_SPEED = 48;     // px per frame at which the pinch is full
  const STIFF = 0.16, DAMP = 0.78;   // spring: pulls to the target, loses speed each frame (a tiny overshoot on release)
  let lastY = scrollY, target = 0, pos = 0, vel = 0, running = false, idle = 0;

  function frame() {
    const y = scrollY, dy = y - lastY;
    lastY = y;
    target = Math.max(-1, Math.min(1, dy / MAX_SPEED));
    vel = (vel + (target - pos) * STIFF) * DAMP;
    pos += vel;
    idle = Math.abs(dy) < 0.5 && Math.abs(pos) < 0.004 && Math.abs(vel) < 0.004 ? idle + 1 : 0;
    if (idle > 3) { stop(); return; }
    root.style.setProperty("--gp", Math.abs(pos).toFixed(4));
    root.style.setProperty("--gy", (pos >= 0 ? 100 : 0) + "%");   // pinch toward the edge the page is moving to
    requestAnimationFrame(frame);
  }
  function stop() {
    running = false;
    root.classList.remove("genie-on");
    root.style.removeProperty("--gp");
    root.style.removeProperty("--gy");
  }
  addEventListener("scroll", () => {
    if (running) { idle = 0; return; }
    running = true; idle = 0; lastY = scrollY;
    root.classList.add("genie-on");
    requestAnimationFrame(frame);
  }, { passive: true });
})();
