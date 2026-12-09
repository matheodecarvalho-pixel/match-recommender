"use strict";
const DATA = "../nba_matches_ranked.json";
const dayFmt = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Paris" });
const timeFmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris" });
const ymd = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" });
const LABELS = { stakes: "Stakes", quality: "Quality", stars: "Stars", closeness: "Closeness", form: "Form",
  rivalry: "Rivalry", style: "Style and pace", former_team: "Return to former team", surprise: "Surprise team" };
let data = null, sortBy = "score";

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k === "class") n.className = v; else n.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
  return n;
}

function dayLabel(day) {
  const today = ymd.format(new Date()), tomorrow = ymd.format(new Date(Date.now() + 864e5));
  const text = dayFmt.format(new Date(day + "T12:00:00Z"));
  return day === today ? `Today · ${text}` : day === tomorrow ? `Tomorrow · ${text}` : text;
}

function teamRow(name, logo, record) {
  return el("div", { class: "vs-row" }, logo ? el("img", { src: logo, alt: "", loading: "lazy" }) : null, el("span", {}, name),
            record ? el("span", { class: "rec" }, record) : null);
}

function breakdown(m) {
  const box = el("div", { class: "breakdown", hidden: true });
  const weights = data.weights[m.profile];
  const zeros = [];
  for (const [k, w] of Object.entries(weights)) {
    const b = m.breakdown[k];
    if (!w) continue;
    if (!b || !b.points) { zeros.push(LABELS[k] || k); continue; }
    const on = b.points / w > 0.5;
    box.append(el("div", { class: "row" },
      el("div", { class: "lbl" }, el("span", { class: "name" }, LABELS[k] || k), b.reason ? el("span", { class: "why" }, b.reason) : null),
      el("div", { class: "track", role: "img", "aria-label": `${b.points} of ${w}` },
        el("div", { class: "fill", style: `width:${Math.round(100 * b.points / w)}%` }),
        el("span", { class: "pts" + (on ? " on-fill" : "") }, `${b.points} / ${w}`))));
  }
  if (zeros.length) box.append(el("p", { class: "zero" }, "No points (no data or not applicable): " + zeros.join(", ")));
  box.append(el("p", { class: "extras" }, `Profile: ${m.profile.replace("_", " ")}. Total capped at 100.`));
  return box;
}

function card(m) {
  const cls = "card" + (m.must_watch ? " must" : m.recommended ? " rec" : "");
  const bd = breakdown(m);
  const btn = el("button", { type: "button", "aria-expanded": "false" },
    el("div", { class: "meta" }, timeFmt.format(new Date(m.kickoff_paris)),
      m.competition !== "NBA" ? el("span", {}, m.competition) : null,
      m.must_watch ? el("span", { class: "badge" }, "Must watch") : m.recommended ? el("span", { class: "badge rec" }, "Recommended") : null,
      m.broadcasts && m.broadcasts.length ? el("span", {}, m.broadcasts.join(", ")) : null),
    el("div", { class: "score", "aria-label": `Score ${m.score} out of 100` }, String(m.score)),
    el("div", { class: "teams-col" }, teamRow(m.away, m.away_logo, m.away_record), teamRow(m.home, m.home_logo, m.home_record)),
    m.story ? el("div", { class: "story" }, m.story) : null);
  btn.addEventListener("click", () => { bd.hidden = !bd.hidden; btn.setAttribute("aria-expanded", String(!bd.hidden)); });
  return el("section", { class: cls }, btn, bd);
}

function render() {
  const root = document.getElementById("days");
  root.replaceChildren();
  const list = data.matches.slice();
  if (!list.length) { root.append(el("p", { class: "empty" }, "No NBA games in the next 7 days.")); return; }
  const days = [...new Set(list.map(m => m.day))].sort();
  for (const d of days) {
    const ms = list.filter(m => m.day === d);
    ms.sort(sortBy === "time" ? (a, b) => a.kickoff_paris.localeCompare(b.kickoff_paris)
      : (a, b) => (b.must_watch - a.must_watch) || (b.score - a.score) || a.kickoff_paris.localeCompare(b.kickoff_paris));
    root.append(el("div", { class: "day" }, el("h2", {}, dayLabel(d)), ms.map(card)));
  }
}

document.querySelectorAll(".sort button").forEach(b => b.addEventListener("click", () => {
  sortBy = b.dataset.sort;
  document.querySelectorAll(".sort button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  if (data) render();
}));

fetch(DATA, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
  data = j;
  const t = new Date(j.generated_at);
  document.getElementById("updated").textContent = `Updated ${dayFmt.format(t)}, ${timeFmt.format(t)} Paris time`;
  render();
}).catch(() => {
  document.getElementById("updated").textContent = "";
  document.getElementById("days").append(el("p", { class: "empty" }, "NBA games are not available yet. Check back after the next refresh."));
});
