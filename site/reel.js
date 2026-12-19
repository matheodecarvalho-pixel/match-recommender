"use strict";
// Must-watch reel: a swipeable row holding the best cards of the week. The drum curve comes from CSS (style.css, .reel).
window.eyeballReel = function (title, countText, cards) {
  const h = document.createElement("h2");
  h.textContent = title;
  const c = document.createElement("span");
  c.className = "count"; c.textContent = countText;
  h.append(c);
  const track = document.createElement("div");
  track.className = "reel-track"; track.tabIndex = 0;
  track.setAttribute("role", "group"); track.setAttribute("aria-label", title + ", swipe sideways");
  for (const n of cards) { const i = document.createElement("div"); i.className = "reel-item"; i.append(n); track.append(i); }
  const s = document.createElement("section");
  s.className = "day reel";
  s.append(h, track);
  return s;
};
