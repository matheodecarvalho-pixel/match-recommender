"use strict";
const DATA = "../nba_matches_ranked.json";
const dayFmt = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Paris" });
const timeFmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris" });
const ymd = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" });
const LABELS = { stakes: "On the line", quality: "Quality", stars: "Stars", closeness: "Closeness", form: "Form",
  rivalry: "Rivalry", style: "Style and pace", former_team: "Return to former team", surprise: "Surprise team" };
let data = null, sortBy = "score";
const FAV_KEY = "eyeball.nba.favs";
let favs = [];
try { favs = JSON.parse(localStorage.getItem(FAV_KEY) || "[]"); } catch (e) { favs = []; }
function saveFavs() {
  try { localStorage.setItem(FAV_KEY, JSON.stringify(favs)); } catch (e) { /* private mode: keep in memory */ }
  if (window.eyeballAccount) window.eyeballAccount.changed(FAV_KEY);  // signed in on this device: also save to the account
}
const isFav = m => favs.includes(m.home) || favs.includes(m.away);
// Same rule as the server: favourite boost on top of the score, capped at 100.
const shown = m => Math.min(100, m.score + (isFav(m) ? (data.favourite_boost || 0) : 0));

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
  const cls = "card" + (m.must_watch ? " must" : m.recommended ? " rec" : "") + (isFav(m) ? " fav" : "");
  const bd = breakdown(m);
  const btn = el("button", { type: "button", "aria-expanded": "false" },
    el("div", { class: "meta" }, timeFmt.format(new Date(m.kickoff_paris)),
      m.competition !== "NBA" ? el("span", {}, m.competition) : null,
      m.must_watch ? el("span", { class: "badge" }, "Must watch") : m.recommended ? el("span", { class: "badge rec" }, "Recommended") : null,
      m.broadcasts && m.broadcasts.length ? el("span", {}, m.broadcasts.join(", ")) : null),
    el("div", { class: "score", "aria-label": `Score ${shown(m)} out of 100` }, String(shown(m))),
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
      : (a, b) => (b.must_watch - a.must_watch) || (shown(b) - shown(a)) || a.kickoff_paris.localeCompare(b.kickoff_paris));
    root.append(el("div", { class: "day" }, el("h2", {}, dayLabel(d)), ms.map(card)));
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
document.getElementById("show-final").addEventListener("change", () => data && renderRecent());

function renderFavs() {
  const n = favs.length;
  document.getElementById("fav-count").textContent = n ? String(n) : "";
  const list = document.getElementById("fav-list");
  list.replaceChildren();
  for (const t of (data.teams || []).slice().sort()) {
    const cb = el("input", { type: "checkbox" });
    cb.checked = favs.includes(t);
    cb.addEventListener("change", () => { favs = cb.checked ? [...favs, t] : favs.filter(x => x !== t); saveFavs(); renderFavs(); render(); renderRecent(); });
    list.append(el("label", {}, cb, t));
  }
}
document.getElementById("open-favs").addEventListener("click", () => data && document.getElementById("favs").showModal());

document.querySelectorAll(".sort button").forEach(b => b.addEventListener("click", () => {
  sortBy = b.dataset.sort;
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
document.getElementById("show-final").addEventListener("change", () => data && renderRecent());

function renderFavs() {
  const n = favs.length;
  document.getElementById("fav-count").textContent = n ? String(n) : "";
  const list = document.getElementById("fav-list");
  list.replaceChildren();
  for (const t of (data.teams || []).slice().sort()) {
    const cb = el("input", { type: "checkbox" });
    cb.checked = favs.includes(t);
    cb.addEventListener("change", () => { favs = cb.checked ? [...favs, t] : favs.filter(x => x !== t); saveFavs(); renderFavs(); render(); renderRecent(); });
    list.append(el("label", {}, cb, t));
  }
}
document.getElementById("open-favs").addEventListener("click", () => data && document.getElementById("favs").showModal());

document.querySelectorAll(".sort button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  if (data) render();
}));

fetch(DATA, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
  data = j;
  const t = new Date(j.generated_at);
  document.getElementById("updated").textContent = `Updated ${dayFmt.format(t)}, ${timeFmt.format(t)} Paris time`;
  render(); renderRecent(); renderFavs();
}).catch(() => {
  document.getElementById("updated").textContent = "";
  document.getElementById("days").append(el("p", { class: "empty" }, "NBA games are not available yet. Check back after the next refresh."));
});
