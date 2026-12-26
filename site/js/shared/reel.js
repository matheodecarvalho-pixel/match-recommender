// Must-watch reel: a swipeable row holding the best cards of the week. The drum curve comes from css/motion.css.
function reel(title, countText, cards) {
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
}

// The week's must-watch cards; with fewer than 2, the 5 best-scoring ones instead. Nothing when there is only one match.
// list: any order. score, isMust and card: how this sport reads and draws a match.
function weekReel(list, { score, isMust, card, one, many }) {
  const byScore = [...list].sort((a, b) => score(b) - score(a));
  const must = byScore.filter(isMust).slice(0, 8);
  const top = must.length >= 2 ? must : byScore.slice(0, 5);
  if (top.length < 2) return null;
  return reel(must.length >= 2 ? "Must-watch this week" : "Best this week", countOf(top.length, one, many), top.map(m => {
    const node = card(m);
    node.querySelector(".ko").prepend(shortDay(m.day) + ", ");  // the reel mixes days, so each card says its own
    return node;
  }));
}
