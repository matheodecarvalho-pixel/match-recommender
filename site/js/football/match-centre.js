// Inside an opened card: goals, cards and match stats from ESPN.

const STAT_ROWS = [  // ESPN boxscore label -> what we show
  ["Possession", "Possession", v => `${Math.round(parseFloat(v))}%`],
  ["SHOTS", "Shots"], ["ON GOAL", "On target"], ["Corner Kicks", "Corners"],
  ["Fouls", "Fouls"], ["Yellow Cards", "Yellow cards"], ["Red Cards", "Red cards"], ["Saves", "Saves"],
];

async function loadStats(m) {
  const cached = summaries.get(m.espn.id);
  const state = live.get(m.espn.id)?.state;
  if (cached && (state === "post" || Date.now() - cached.at < 60e3)) return cached.stats;
  try {
    const r = await fetch(`${ESPN}/${m.espn.league}/summary?event=${m.espn.id}`);
    if (!r.ok) return cached?.stats;
    const teams = (await r.json()).boxscore?.teams || [];
    const homeId = live.get(m.espn.id)?.homeId;
    const pick = isHome => teams.find(t => (t.team.id === homeId) === isHome);
    const values = t => Object.fromEntries((t?.statistics || []).map(s => [s.label || s.name, s.displayValue]));
    const stats = { home: values(pick(true)), away: values(pick(false)) };
    summaries.set(m.espn.id, { at: Date.now(), stats });
    return stats;
  } catch { return cached?.stats; }
}

async function paintCentre(node) {
  const m = data.matches.find(x => x.espn && x.espn.id === node.dataset.espn)
    || results?.matches.find(x => x.espn && x.espn.id === node.dataset.espn);
  const info = live.get(node.dataset.espn);
  const centre = node.querySelector(".centre");
  if (!m || !info || info.state === "pre") { centre.hidden = true; return; }
  centre.hidden = false;
  const line = ev => el("li", { class: ev.side },
    el("span", { class: "min" }, ev.minute),
    el("span", {}, icon(ev.kind === "red" ? "red-card" : "goal", " sm"), " " + ev.who + (["own goal", "pen"].includes(ev.kind) ? ` (${ev.kind})` : "")));
  const stats = await loadStats(m);
  const rows = stats ? STAT_ROWS.filter(([k]) => stats.home[k] != null || stats.away[k] != null).map(([k, label, fmt]) => {
    const f = fmt || (v => v ?? "–");
    return el("tr", {}, el("td", {}, f(stats.home[k])), el("th", { scope: "row" }, label), el("td", {}, f(stats.away[k])));
  }) : [];
  centre.replaceChildren(
    info.events.length ? el("ul", { class: "events" }, info.events.map(line)) : el("p", { class: "quiet" }, "No goals yet."),
    rows.length ? el("table", { class: "stats" },
      el("thead", {}, el("tr", {}, el("th", {}, m.home), el("th", {}), el("th", {}, m.away))),
      el("tbody", {}, rows)) : null,
    el("p", { class: "quiet" }, "Data: ESPN"));
}
