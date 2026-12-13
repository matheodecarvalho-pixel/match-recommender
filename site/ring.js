"use strict";
// Score rings: colour by band, and each ring fills the first time it scrolls into view.
// Bands come from the pipeline (config ring_bands) through window.RING_BANDS; without them a ring stays neutral.
// The ring is a plain CSS transition on --p, so without JavaScript every ring simply shows its full score.
(function () {
  const root = document.documentElement;
  root.classList.add("rings-js");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const seen = new Set();   // cards whose ring already filled: re-sorting or filtering shows them full at once
  let queue = [];

  function band(score, host) {
    if (host && host.classList.contains("must")) return "must";
    if (host && host.classList.contains("rec")) return "rec";
    const b = window.RING_BANDS;
    if (!b || !Number.isFinite(score)) return "";
    return score >= b.yellow_from ? "yellow" : score >= b.orange_from ? "orange" : score >= b.dark_orange_from ? "dark" : "low";
  }
  const keyOf = el => { const c = el.closest(".card, .toppick"); return c ? c.textContent.slice(0, 90) : null; };

  function paint(el) {
    if (el.dataset.ringReady) return;
    el.dataset.ringReady = "1";
    const score = parseFloat(el.style.getPropertyValue("--s"));
    const b = band(score, el.closest(".must, .rec"));
    if (b) el.dataset.band = b;
    const k = keyOf(el);
    if (reduced || (k && seen.has(k))) el.classList.add("lit", "now");
    else io.observe(el);
  }
  const io = new IntersectionObserver(entries => {
    const showing = entries.filter(e => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
    showing.forEach((e, i) => {
      const el = e.target, k = keyOf(el);
      io.unobserve(el);
      if (k) seen.add(k);
      el.style.setProperty("--delay", Math.min(i, 5) * 70 + "ms");
      el.classList.add("lit");
    });
  }, { threshold: 0.6 });

  function scan() { document.querySelectorAll(".score:not([data-ring-ready])").forEach(paint); }
  new MutationObserver(() => { if (!queue.length) queue.push(requestAnimationFrame(() => { queue = []; scan(); })); })
    .observe(document.documentElement, { childList: true, subtree: true });
  scan();
})();
