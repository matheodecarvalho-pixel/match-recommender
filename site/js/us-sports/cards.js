// NBA and NFL: the game card, same layout as football. SPORT comes from nba.js or nfl.js.

const RESULT_WORD = { W: "Win", D: "Tie", L: "Loss" };

function side(name, logo, record, form) {
  return el("div", { class: "vs-side" },
    el("div", { class: "vs-team" },
      logo ? el("img", { class: "crest", src: logo, alt: "", width: "40", height: "40", loading: "lazy" }) : el("span", { class: "crest-gap" }),
      el("span", { class: "vs-name" + (favs.includes(name) ? " fav" : "") }, name)),
    formBar(form, RESULT_WORD),
    record ? el("ul", { class: "vs-facts" }, el("li", {}, record)) : null);
}
function versus(m) {
  return el("div", { class: "versus" }, side(m.away, m.away_logo, m.away_record, m.away_form),
    el("div", { class: "vs-line" }, el("span", { class: "vs-mid", "aria-hidden": "true" }, "@")),
    side(m.home, m.home_logo, m.home_record, m.home_form));
}

function breakdown(m) {
  const box = el("div", { class: "breakdown", hidden: true });
  const weights = data.weights[m.profile];
  const zeros = [];
  for (const [k, w] of Object.entries(weights)) {
    const b = m.breakdown[k];
    if (!w) continue;
    if (!b || !b.points) { zeros.push(SPORT.signals[k] || k); continue; }
    const on = b.points / w > 0.5;
    box.append(el("div", { class: "row" },
      el("div", { class: "lbl" }, el("span", { class: "name" }, SPORT.signals[k] || k), b.reason ? el("span", { class: "why" }, b.reason) : null),
      el("div", { class: "track", role: "img", "aria-label": `${b.points} of ${w}` },
        el("div", { class: "fill", style: `width:${Math.round(100 * b.points / w)}%` }),
        el("span", { class: "pts" + (on ? " on-fill" : "") }, `${b.points} / ${w}`))));
  }
  if (zeros.length) box.append(el("p", { class: "zero" }, "No points (no data or not applicable): " + zeros.join(", ")));
  box.append(el("p", { class: "extras" }, `Profile: ${m.profile.replace("_", " ")}. Total capped at 100.`));
  return box;
}

function card(m) {
  const cls = "card" + (m.must_watch ? " must" : m.recommended ? " rec" : "") + (isFav(m) ? " fav" : "");
  const bd = breakdown(m);
  const btn = el("button", { type: "button", "aria-expanded": "false" },
    el("div", { class: "meta" }, el("span", { class: "ko" }, timeFmt.format(new Date(m.kickoff_paris))),
      m.week ? el("span", {}, `Week ${m.week}`) : null,
      m.competition !== SPORT.name ? el("span", {}, m.competition) : null,
      m.must_watch ? el("span", { class: "badge" }, "Must watch") : m.recommended ? el("span", { class: "badge rec" }, "Recommended") : null,
      m.broadcasts && m.broadcasts.length ? el("span", {}, m.broadcasts.join(", ")) : null),
    el("div", { class: "score", style: `--s:${shown(m)}`, "aria-label": `Score ${shown(m)} out of 100` }, String(shown(m))),
    el("div", { class: "live", hidden: "" }),
    versus(m),
    m.story ? el("div", { class: "story both" }, m.story) : null);
  btn.addEventListener("click", () => { bd.hidden = !bd.hidden; btn.setAttribute("aria-expanded", String(!bd.hidden)); });
  return el("section", { class: cls, "data-game": m.id, "data-kickoff": m.kickoff_paris }, btn, bd);
}
