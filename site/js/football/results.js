// "Results" tab: past matches, with search and the score they had before kickoff.

// "Barça", "barca", "BARCELONA" all match; aliases come from teams.csv.
const fold = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

function matchesQuery(m, q) {
  if (!q) return true;
  const hay = [m.home, m.away, results.aliases[m.home] || "", results.aliases[m.away] || "", m.competition].map(fold).join(" ");
  return q.split(" ").every(word => hay.includes(word));
}

function resultRow(m) {
  const homeWon = m.home_goals > m.away_goals, awayWon = m.away_goals > m.home_goals;
  const score = el("span", { class: "result-score" + (hideScores ? " veiled" : "") },
    hideScores ? "? – ?" : `${m.home_goals} – ${m.away_goals}`);
  const centre = el("div", { class: "centre" });
  centre.hidden = true;
  let node;
  const button = el("button", { type: "button", "aria-expanded": "false",
    onclick: async () => {
      const open = centre.hidden;
      centre.hidden = !open;
      button.setAttribute("aria-expanded", String(open));
      if (open) {
        score.textContent = `${m.home_goals} – ${m.away_goals}`;  // opening a game reveals its score
        score.classList.remove("veiled");
        const before = pastScore(m);
        const note = before
          ? el("p", { class: "before" }, el("strong", {}, `Before kickoff: ${before.score}/100`), before.must ? " · Must-watch" : before.rec ? " · Recommended" : "",
              m.interest.story_sides ? versus({ ...m, forms: m.interest.forms }, m.interest.story_sides, false) : before.story ? el("span", { class: "quiet block" }, before.story) : null,
              m.interest.story_sides?.both.length ? el("span", { class: "quiet block centred" }, m.interest.story_sides.both.join(" · ")) : null,
              m.interest.reconstructed ? el("span", { class: "quiet block" }, "Rebuilt afterwards from the form, tables and results as they stood before kickoff.") : null)
          : el("p", { class: "quiet" }, "No pre-match score: played before the site started rating matches.");
        if (m.espn) { centre.replaceChildren(el("p", { class: "quiet" }, "Loading…")); await ensureEvent(m); await paintCentre(node); centre.prepend(note); }
        else centre.replaceChildren(note, el("p", { class: "quiet" }, "No match details for this game."));
      }
    } },
    el("div", { class: "meta" }, el("span", {}, timeFmt.format(new Date(m.kickoff_paris))), el("span", {}, m.competition),
      interestPill(m)),
    el("div", { class: "result-line" },
      el("span", { class: "side" + (homeWon && !hideScores ? " won" : "") }, team(m.home, false, m.interest && { ...m.interest, competition: m.competition })),
      score,
      el("span", { class: "side away" + (awayWon && !hideScores ? " won" : "") }, team(m.away, true, m.interest && { ...m.interest, competition: m.competition }))));
  node = el("article", { class: "card result" }, button, centre);
  if (m.espn) node.dataset.espn = m.espn.id;
  return node;
}

// The score a match had before kickoff (frozen in score_archive.json), re-scored with My Feed.
function pastScore(m) {
  if (!m.interest) return null;
  return rescore({ ...m, ...m.interest, breakdown: m.interest.breakdown });
}

function interestPill(m) {
  const p = pastScore(m);
  if (!p) return null;
  const cls = p.must ? "interest must" : p.rec ? "interest rec" : "interest";
  return el("span", { class: cls, title: m.interest.reconstructed ? "Worth-watching score before kickoff (rebuilt from pre-match data)" : "Worth-watching score before kickoff" }, `${p.score}`);
}

async function renderResults() {
  const list = document.getElementById("results-list");
  if (!results) {
    list.replaceChildren(el("p", { class: "empty" }, "Loading results…"));
    results = await fetchJson(RESULTS_SOURCES);
    if (!results) { list.replaceChildren(el("p", { class: "empty" }, "Couldn't load results.")); return; }
    for (const [k, v] of Object.entries(results.crests || {})) crests[k] ??= v;
    for (const [k, v] of Object.entries(results.styles || {})) teamStyles[k] ??= v;
  }
  const q = fold(document.getElementById("search").value || "");
  const found = results.matches.filter(m => !hidden.has(m.competition) && matchesQuery(m, q));
  const byDay = new Map();
  for (const m of found.slice(0, shown)) {
    if (!byDay.has(m.day)) byDay.set(m.day, []);
    byDay.get(m.day).push(m);
  }
  list.replaceChildren(
    found.length ? el("p", { class: "quiet" }, `${found.length} match${found.length === 1 ? "" : "es"}${q ? ` for “${document.getElementById("search").value.trim()}”` : " this season"}`)
      : el("p", { class: "empty" }, "No results for this search."),
    ...[...byDay.entries()].map(([day, ms]) => el("section", { class: "day" }, el("h2", {}, dayLabel(day)),
      (sortBy === "time" ? ms : [...ms].sort((a, b) => (pastScore(b)?.score ?? -1) - (pastScore(a)?.score ?? -1))).map(resultRow))),
    found.length > shown ? el("button", { type: "button", class: "more", onclick: () => { shown += PAGE; renderResults(); } }, `Show more (${found.length - shown} left)`) : null);
}
