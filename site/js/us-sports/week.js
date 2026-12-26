// NBA and NFL: games by day, last night's games, and the Best game button.

function render() {
  const root = document.getElementById("days");
  root.replaceChildren();
  const liveMode = sortBy === "live";
  const list = data.matches.filter(m => !liveMode || (window.EyeballLive && window.EyeballLive.isLive(m.id)));
  if (!list.length) { root.append(el("p", { class: "empty" }, liveMode ? `No games are live right now. Games show up here from ${SPORT.start}.` : `No ${SPORT.name} games in the next 7 days.`)); return; }
  const days = liveMode ? ["live"] : [...new Set(list.map(m => m.day))].sort();
  const top = liveMode ? null : weekReel(list, { score: shown, isMust: m => m.must_watch, card, one: "game", many: "games" });
  if (top) root.append(top);
  for (const d of days) {
    const ms = liveMode ? list : list.filter(m => m.day === d);
    ms.sort(sortBy === "time" ? (a, b) => a.kickoff_paris.localeCompare(b.kickoff_paris)
      : (a, b) => (b.must_watch - a.must_watch) || (shown(b) - shown(a)) || a.kickoff_paris.localeCompare(b.kickoff_paris));
    root.append(el("div", { class: "day" }, el("h2", {}, liveMode ? "Live now" : dayLabel(d), el("span", { class: "count" }, liveMode ? gameCount(ms.length) : dayNote(d, gameCount(ms.length)))), ms.map(card)));
  }
}

function renderRecent() {
  const box = document.getElementById("recent"), list = document.getElementById("recent-list");
  list.replaceChildren();
  const rows = (data.recent || []).slice(0, 6);
  box.hidden = !rows.length;
  const show = document.getElementById("show-final").checked;
  for (const m of rows) {
    const c = card(m);
    if (show && m.final) c.querySelector(".meta").append(el("span", { class: "final" }, `Final: ${m.away.split(" ").pop()} ${m.final.away}, ${m.home.split(" ").pop()} ${m.final.home}`));
    list.append(c);
  }
  if (rows.length) list.append(el("p", { class: "zero" }, data.recent_note || ""));
}

// The top-ranked game still to play today (or on the next day with games).
function bestGame() {
  const today = parisDay();
  const open = data.matches.filter(m => m.day >= today && !(window.EyeballLive && window.EyeballLive.isOver(m.id)));
  if (!open.length) return null;
  const day = open.map(m => m.day).sort()[0];
  const rank = m => (m.must_watch ? 1000 : 0) + shown(m);
  const best = open.filter(m => m.day === day).reduce((a, b) => rank(b) > rank(a) ? b : a);
  return { m: best, when: whenLabel(day) };
}

function syncBest() {
  const b = bestGame(), btn = document.getElementById("best-btn");
  btn.hidden = !b;
  if (b) btn.textContent = `Best game ${b.when}`;
}
