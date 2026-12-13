"use strict";
// After the first moment on the page the score rings stop sweeping on every re-sort or filter.
setTimeout(() => document.body && document.body.classList.add("settled"), 1600);
// Swipe left or right to move between the sports: football, NBA, NFL. Touch screens only; no effect on desktop.
(function () {
  const path = location.pathname;
  const here = /\/nba\/?(index\.html)?$/.test(path) ? 1 : /\/nfl\/?(index\.html)?$/.test(path) ? 2 : /\/(index\.html)?$/.test(path) ? 0 : -1;
  if (here < 0) return;
  const root = here === 0 ? "" : "../";
  const pages = [root || "./", root + "nba/", root + "nfl/"];
  let x0 = 0, y0 = 0, t0 = 0, tracking = false;
  addEventListener("touchstart", e => {
    tracking = false;
    if (e.touches.length !== 1 || document.querySelector("dialog[open]")) return;
    if (e.target.closest && e.target.closest("input, select, textarea, [role=slider], .no-swipe")) return;
    x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; t0 = Date.now(); tracking = true;
  }, { passive: true });
  addEventListener("touchend", e => {
    if (!tracking) return;
    tracking = false;
    const t = e.changedTouches[0], dx = t.clientX - x0, dy = t.clientY - y0;
    if (Math.abs(dx) < 80 || Math.abs(dx) < 2 * Math.abs(dy) || Date.now() - t0 > 700) return;
    const next = here + (dx < 0 ? 1 : -1);
    if (next >= 0 && next < pages.length) location.href = pages[next];
  }, { passive: true });
})();
