// The match card: teams, story line, and the score breakdown under it.

const SIGNAL_LABELS = {
  form: "Form", stakes: "On the line", entertainment: "Goals", rivalry: "Rivalry",
  closeness: "Closeness", records: "Records", revenge: "Revenge",
  big_match: "Big match", par: "Above / under par",
};

const RESULT_WORD = { W: "Win", D: "Draw", L: "Loss" };

const crests = {};  // team -> badge URL, from matches_ranked.json and results.json

function crest(name) {
  const url = crests[name];
  if (!url) return null;
  const img = el("img", { class: "crest", src: url, alt: "", width: "28", height: "28", loading: "lazy", decoding: "async" });
  img.addEventListener("error", () => img.remove());  // a missing badge just disappears
  return img;
}

// A team name with its badge and table position; `after` puts the badge on the right (away side of a result).
function team(name, after = false, m = null) {
  const label = isFavourite(name) ? el("span", { class: "fav" }, icon("star", " sm"), " " + name) : el("span", {}, name);
  const p = m?.positions?.[name];
  const pos = p ? el("span", { class: "pos", title: `${ordinal(p)} in the ${m.competition} table` }, String(p)) : null;
  return el("span", { class: "team" }, after ? [label, pos, crest(name)] : [crest(name), label, pos]);
}

// Two columns split by a line: each team (badge, name, table place) over the facts about it.
function versus(m, sides, withTeams) {
  const col = (name, facts) => el("div", { class: "vs-side" },
    withTeams ? teamStack(name, m) : el("span", { class: "vs-name" }, name),
    formBar(m.forms?.[name], RESULT_WORD),
    facts?.length ? el("ul", { class: "vs-facts" }, facts.map(f => el("li", {}, f))) : null);
  return el("div", { class: "versus" + (withTeams ? "" : " compact") },
    col(m.home, sides?.home), el("div", { class: "vs-line" }, el("span", { class: "vs-mid", "aria-hidden": "true" }, "v")), col(m.away, sides?.away));
}

function teamStack(name, m) {
  const p = m?.positions?.[name];
  return el("div", { class: "vs-team" }, crest(name) || el("span", { class: "crest-gap" }),
    el("span", { class: "vs-name" + (isFavourite(name) ? " fav" : "") }, ...(isFavourite(name) ? [icon("star", " sm"), " "] : []), name,
      p ? el("span", { class: "pos", title: `${ordinal(p)} in the ${m.competition} table` }, String(p)) : null));
}

function ordinal(n) {
  const s = ["th", "st", "nd", "rd"], v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

function breakdown(m) {
  const all = Object.entries(m.breakdown).map(([name, b]) => ({ name, b, max: data.weights[name] }));
  // A signal with no points and no reason says nothing: one muted line instead of an empty bar.
  const shown = all.filter(({ b }) => b.points > 0 || b.reason);
  const zero = all.filter(({ b }) => !(b.points > 0 || b.reason));
  const rows = shown.map(({ name, b, max }) => {
    const pct = max ? Math.round((b.points / max) * 100) : 0;
    const k = m.parts?.[name] ?? 1;
    const label = `${b.points}/${max}` + (k !== 1 ? ` ×${k}` : "");
    return el("div", { class: "row" },
      el("div", { class: "lbl" },
        el("span", { class: "name" }, SIGNAL_LABELS[name] || name),
        b.reason && !m.story_sides?.both?.includes(b.reason) ? el("span", { class: "why" }, b.reason) : null),
      // The points sit inside the bar: chalk on the dark part, night on the filled part.
      el("div", { class: "track", role: "img", "aria-label": `${b.points} of ${max}` },
        el("div", { class: "fill", style: `width:${pct}%` }),
        el("span", { class: "pts" }, label),
        el("span", { class: "pts on-fill", "aria-hidden": "true", style: `clip-path:inset(0 ${100 - pct}% 0 0)` }, label)));
  });
  const zeroLine = zero.length
    ? el("p", { class: "zero" }, zero.map(({ name, max }) => `${SIGNAL_LABELS[name] || name} 0/${max}`).join(" · "))
    : null;
  const tvSource = watchSource(m);
  const extras = [];
  if (m.competition_bonus) extras.push(`+${m.competition_bonus} ${m.competition} bonus`);
  if (m.stage_bonus) extras.push(`+${m.stage_bonus} knockout round`);
  if (m.tier1_rivalry) extras.push("Must-watch: tier-1 rivalry");
  if (m.styleBonus?.text) extras.push(m.styleBonus.text);
  if (Object.keys(feed.mults).length) extras.push("Weighted by My Feed");
  const styleLine = [m.home, m.away].filter(t => teamStyles[t]).map(t => {
    const [name, label] = STYLE_INFO[teamStyles[t].style];
    return [`${t}: `, icon(name), ` ${label}`];
  });
  return el("div", { class: "breakdown" },
    styleLine.length ? el("p", { class: "styles-line" }, styleLine.flatMap((s, i) => i ? [el("br"), ...s] : s)) : null,
    rows,
    zeroLine,
    extras.length || tvSource ? el("p", { class: "extras" }, extras.join(" · "), tvSource ? [extras.length ? " · TV: " : "TV: ", tvSource] : null) : null);
}

let cardCount = 0;
function card(m) {
  const id = `b-${m.id}-${++cardCount}`;  // the same match can be in the reel and in the list: each card needs its own id
  const centre = el("div", { class: "centre" });
  centre.hidden = true;
  const detail = el("div", { id }, centre, watchDetail(m), breakdown(m));
  detail.hidden = true;
  let node;
  const button = el("button", {
    type: "button", "aria-expanded": "false", "aria-controls": id,
    onclick: () => {
      detail.hidden = !detail.hidden;
      button.setAttribute("aria-expanded", String(!detail.hidden));
      if (!detail.hidden && m.espn) { centre.hidden = false; paintCentre(node); }
    },
  },
    el("div", { class: "meta" },
      el("span", { class: "ko" }, timeFmt.format(new Date(m.kickoff_paris))),
      el("span", {}, m.competition),
      m.must ? el("span", { class: "badge" }, "Must-watch") : null,
      m.rec ? el("span", { class: "badge rec" }, "Recommended") : null),
    el("div", { class: "score", style: `--s:${m.score}`, "aria-label": `Score ${m.score} out of 100` }, String(m.score)),
    el("div", { class: "live", hidden: "" }),
    versus(m, m.story_sides, true),
    m.story_sides ? (m.story_sides.both.length ? el("div", { class: "story both" }, m.story_sides.both.join(" · ")) : null)
      : m.story ? el("div", { class: "story" }, m.story) : null,
    watchLine(m));
  node = el("article", { class: "card" + (m.must ? " must" : m.rec ? " rec" : "") + (m.fav ? " fav" : "") }, button, detail);
  if (m.espn) {
    node.dataset.espn = m.espn.id;
    paintLive(node);
  }
  return node;
}
