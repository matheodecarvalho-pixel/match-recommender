// "This week" tab: matches by day, the reel on top, and the Best match button.

const matchCount = n => countOf(n, "match", "matches");

function render() {
  document.getElementById("days").hidden = view !== "week";
  document.getElementById("results").hidden = view !== "results";
  document.getElementById("team").hidden = view !== "team";
  document.getElementById("filter-row").hidden = view === "team";
  syncLiveButton();
  syncBest();
  document.querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-selected", String(b.dataset.view === view)));
  if (view === "results") return renderResults();
  if (view === "team") return renderTeam();
  // Days already over drop off even if the last update is older (scheduled runs can be hours late):
  // finished games live in the Results tab.
  const today = parisDay();
  const liveMode = sortBy === "live";
  const matches = data.matches.map(rescore).filter(m => !hidden.has(m.competition) && m.day >= today && (!liveMode || isLiveNow(m)));
  const byDay = new Map();
  for (const m of matches) {
    const key = liveMode ? "live" : m.day;   // Live now is one list, whatever the day
    if (!byDay.has(key)) byDay.set(key, []);
    byDay.get(key).push(m);
  }
  const root = document.getElementById("days");
  root.replaceChildren();
  if (!matches.length) {
    root.append(el("p", { class: "empty" }, liveMode ? "No matches are live right now. Matches show up here from kickoff." : data.matches.some(m => m.day >= today)
      ? "No matches for these filters this week."
      : `No matches in the next ${data.window_days} days in these competitions.`));
    return;
  }
  const top = liveMode ? null : weekReel(matches, { score: m => m.score, isMust: m => m.must, card, one: "match", many: "matches" });
  if (top) root.append(top);
  for (const day of [...byDay.keys()].sort()) {
    // Best first: must-watch, then favourites, then score. By kickoff: the day in time order.
    const list = byDay.get(day).sort(sortBy === "time"
      ? (a, b) => a.kickoff_paris.localeCompare(b.kickoff_paris) || (b.score - a.score)
      : (a, b) => (b.must - a.must) || (b.fav - a.fav) || (b.score - a.score) || a.kickoff_paris.localeCompare(b.kickoff_paris));
    root.append(el("section", { class: "day" }, el("h2", {}, liveMode ? "Live now" : dayLabel(day), el("span", { class: "count" }, liveMode ? matchCount(list.length) : dayNote(day, matchCount(list.length)))), list.map(card)));
  }
  const n = favourites.size + data.favourites.length;
  document.getElementById("fav-count").textContent = n ? `(${n})` : "";
}

// Best match today: the top-ranked match still to play today (or on the next day with matches), under the same filters as the list.
function bestMatch() {
  if (!data) return null;
  const today = parisDay();
  const open = data.matches.map(rescore).filter(m => m.day >= today && !hidden.has(m.competition) && !(m.espn && live.get(m.espn.id)?.state === "post"));
  if (!open.length) return null;
  const day = open.map(m => m.day).sort()[0];
  const best = open.filter(m => m.day === day).sort((a, b) => (b.must - a.must) || (b.fav - a.fav) || (b.score - a.score))[0];
  return { m: best, when: whenLabel(day) };
}
function syncBest() {
  const b = bestMatch(), btn = document.getElementById("best-btn");
  btn.hidden = !b || view !== "week";
  if (b) btn.textContent = `Best match ${b.when}`;
}

function setupBest() {
  document.getElementById("best-btn").addEventListener("click", () => {
    const b = bestMatch();
    if (!b) return;
    document.getElementById("best-title").textContent = `Best match ${b.when}`;
    document.getElementById("best-body").replaceChildren(card(b.m));
    document.getElementById("best").showModal();
  });
}
