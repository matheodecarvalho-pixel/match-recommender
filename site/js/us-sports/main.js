// Starts the NBA or NFL page: buttons, favourites, and loading the games. Loaded last.

function renderFavs() {
  const n = favs.length;
  document.getElementById("fav-count").textContent = n ? String(n) : "";
  const list = document.getElementById("fav-list");
  list.replaceChildren();
  for (const t of (data.teams || []).slice().sort()) {
    const cb = el("input", { type: "checkbox" });
    cb.checked = favs.includes(t);
    cb.addEventListener("change", () => { favs = cb.checked ? [...favs, t] : favs.filter(x => x !== t); saveFavs(); renderFavs(); render(); renderRecent(); syncBest(); });
    list.append(el("label", {}, cb, t));
  }
}

document.getElementById("show-final").addEventListener("change", () => data && renderRecent());
document.getElementById("open-favs").addEventListener("click", () => data && document.getElementById("favs").showModal());

document.querySelectorAll(".sort button").forEach(b => b.addEventListener("click", () => {
  sortBy = b.dataset.sort;
  document.querySelectorAll(".sort button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  if (data) render();
}));

fetch(SPORT.data, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
  data = j;
  window.RING_BANDS = j.ring_bands || null;
  const t = new Date(j.generated_at);
  document.getElementById("updated").textContent = `Updated ${dayFmt.format(t)}, ${timeFmt.format(t)} Paris time`;
  render(); renderRecent(); renderFavs(); syncBest();
}).catch(() => {
  document.getElementById("updated").textContent = "";
  document.getElementById("days").append(el("p", { class: "empty" }, `${SPORT.name} games are not available yet. Check back after the next refresh.`));
});

// The live button shows how many games are on, and the list follows when one starts or ends (live.js sends the event).
document.addEventListener("eyeball:live", e => {
  paintLiveButton(e.detail.count, "game", "games");
  if (data && sortBy === "live") render();
  if (data) syncBest();
});

document.getElementById("best-btn").addEventListener("click", () => {
  const b = bestGame();
  if (!b) return;
  document.getElementById("best-title").textContent = `Best game ${b.when}`;
  document.getElementById("best-body").replaceChildren(card(b.m));
  document.getElementById("best").showModal();
});
