// Tabs, sort order, competitions and favourite teams: everything that picks what is on screen.

function setupTabs() {
  document.querySelectorAll(".tabs button").forEach(b => b.addEventListener("click", () => {
    view = b.dataset.view;
    save(VIEW_KEY, view);
    render();
  }));
  const sorts = document.querySelectorAll(".sort button");
  const paintSort = () => sorts.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.sort === sortBy)));
  paintSort();
  // "Live now" is a view of the moment, so it is not remembered for the next visit.
  sorts.forEach(b => b.addEventListener("click", () => { sortBy = b.dataset.sort; if (sortBy !== "live") save(SORT_KEY, sortBy); paintSort(); render(); }));
  const search = document.getElementById("search");
  search.addEventListener("input", () => { shown = PAGE; renderResults(); });
  const spoiler = document.getElementById("hide-scores");
  spoiler.checked = hideScores;
  spoiler.addEventListener("change", () => { hideScores = spoiler.checked; save(SPOILER_KEY, hideScores); renderResults(); });
}

function compsLabel() {
  const all = [...new Set(data.matches.map(m => m.competition))];
  const shown = all.filter(c => !hidden.has(c));
  const text = shown.length === all.length ? "All competitions" : shown.length === 1 ? shown[0] : `${shown.length} of ${all.length} competitions`;
  // Phones have no room for the full label next to the sort buttons: they show the short one, never a cut-off "A...".
  document.getElementById("comps-label").textContent = text;
  document.getElementById("comps-short").textContent = shown.length === all.length ? "All" : `${shown.length} of ${all.length}`;
  document.getElementById("open-comps").setAttribute("aria-label", `Competitions: ${text}`);
}

function renderChips() {
  const comps = [...new Set(data.matches.map(m => m.competition))].sort();
  const box = document.getElementById("competitions");
  box.replaceChildren(...comps.map(c => {
    const chip = el("button", { type: "button", class: "chip", "aria-pressed": String(!hidden.has(c)) }, c);
    chip.addEventListener("click", () => {
      hidden.has(c) ? hidden.delete(c) : hidden.add(c);
      chip.setAttribute("aria-pressed", String(!hidden.has(c)));
      save(COMP_KEY, [...hidden]);
      compsLabel();
      render();
    });
    return chip;
  }));
  compsLabel();
}

function setupFavourites() {
  const dialog = document.getElementById("favs");
  const list = document.getElementById("fav-list");
  const search = document.getElementById("fav-search");
  document.getElementById("boost").textContent = data.favourite_boost;
  const teams = [...new Set(data.matches.flatMap(m => [m.home, m.away]))].sort((a, b) => a.localeCompare(b));

  function draw() {
    const q = search.value.trim().toLowerCase();
    list.replaceChildren(...teams.filter(t => t.toLowerCase().includes(q)).map(t => {
      const fixed = data.favourites.includes(t);
      const box = el("input", { type: "checkbox" });
      box.checked = fixed || favourites.has(t);
      box.disabled = fixed;
      box.addEventListener("change", () => {
        box.checked ? favourites.add(t) : favourites.delete(t);
        save(FAV_KEY, [...favourites]);
        render();
      });
      return el("label", {}, box, t + (fixed ? " (from scoring.json)" : ""));
    }));
  }
  search.addEventListener("input", draw);
  document.getElementById("open-favs").addEventListener("click", () => { draw(); dialog.showModal(); });
}
