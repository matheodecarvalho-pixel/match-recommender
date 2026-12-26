// Live scores: asks ESPN's public feed every 30 seconds, straight from the browser.

const ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer";
const LIVE_POLL_MS = 30000;

const live = new Map();      // espn id -> {state, clock, home, away, homeScore, awayScore, events}
const summaries = new Map(); // espn id -> {at, stats}

// ESPN groups games by US Eastern date.
const etDate = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" });
const ymd = d => etDate.format(d).replaceAll("-", "");

// Matches worth asking ESPN about now: from 10 minutes before kickoff to 3 hours after.
function liveCandidates() {
  const now = Date.now();
  return data.matches.filter(m => {
    if (!m.espn) return false;
    const k = new Date(m.kickoff_paris).getTime();
    return now >= k - 10 * 60e3 && now <= k + 3 * 3600e3;
  });
}

function readEvent(e) {
  const comp = e.competitions[0];
  const side = {};
  for (const c of comp.competitors) side[c.homeAway] = c;
  const teamSide = id => (side.home.team.id === id ? "home" : "away");
  const events = (comp.details || []).filter(d => !d.shootout && (d.scoringPlay || d.redCard)).map(d => ({
    minute: d.clock?.displayValue || "",
    side: teamSide(d.team?.id),
    kind: d.redCard ? "red" : d.ownGoal ? "own goal" : d.penaltyKick ? "pen" : "goal",
    who: (d.athletesInvolved || []).map(a => a.displayName || a.shortName).filter(Boolean).join(", "),
  }));
  return {
    state: e.status.type.state, clock: e.status.type.shortDetail,
    homeScore: side.home.score, awayScore: side.away.score,
    homeId: side.home.team.id, events,
  };
}

// Runs for as long as the page is open: every 30 s it asks ESPN about the games around kickoff.
// When none is near (or the tab is hidden) it asks nothing and just checks again later, so a page
// opened at 18:00 still picks up the 21:00 games.
// The Live now button shows how many matches are on, and the list follows when one starts or ends.
let liveSig = "";
function syncLiveButton() {
  const btn = document.getElementById("live-btn");
  if (!btn || !data) return;
  const n = data.matches.filter(isLiveNow).length;
  paintLiveButton(n, "match", "matches");
  btn.hidden = view !== "week";
  const sig = data.matches.filter(isLiveNow).map(m => m.id).join();
  if (sig !== liveSig) { liveSig = sig; if (sortBy === "live" && view === "week") render(); }
}

async function pollLive() {
  const wanted = document.hidden ? []
    : liveCandidates().filter(m => live.get(m.espn.id)?.state !== "post");
  const boards = new Set(wanted.map(m => `${m.espn.league}|${ymd(new Date(m.kickoff_paris))}`));
  await Promise.all([...boards].map(async key => {
    const [league, date] = key.split("|");
    try {
      const r = await fetch(`${ESPN}/${league}/scoreboard?dates=${date}`);
      if (!r.ok) return;
      for (const e of (await r.json()).events || []) live.set(e.id, readEvent(e));
    } catch { /* offline or feed down: keep the last known state */ }
  }));
  if (wanted.length) document.querySelectorAll("[data-espn]").forEach(paintLive);
  syncLiveButton();
  setTimeout(pollLive, LIVE_POLL_MS);
}

function paintLive(node) {
  const info = live.get(node.dataset.espn);
  const strip = node.querySelector(".live");
  const mid = node.querySelector(".versus:not(.compact) .vs-mid");
  if (!info || info.state === "pre") {
    strip.hidden = true;
    if (mid) { mid.textContent = "v"; mid.classList.remove("scored"); mid.setAttribute("aria-hidden", "true"); }
    return;
  }
  // Live tag and clock centred on top; the score takes the place of the "v" between the teams.
  strip.hidden = false;
  strip.classList.toggle("on", info.state === "in");
  strip.replaceChildren(el("span", { class: "live-tag" }, info.state === "in" ? `LIVE ${info.clock}` : info.clock));
  if (mid) {
    mid.textContent = `${info.homeScore} – ${info.awayScore}`;
    mid.classList.add("scored");
    mid.removeAttribute("aria-hidden");
  }
  const centre = node.querySelector(".centre");
  if (centre && !centre.hidden) paintCentre(node);
}

const isLiveNow = m => !!m.espn && live.get(m.espn.id)?.state === "in";

async function ensureEvent(m) {
  // A past game's goals and cards come from that day's ESPN scoreboard.
  if (!m.espn || live.has(m.espn.id)) return;
  try {
    const r = await fetch(`${ESPN}/${m.espn.league}/scoreboard?dates=${ymd(new Date(m.kickoff_paris))}`);
    if (r.ok) for (const e of (await r.json()).events || []) live.set(e.id, readEvent(e));
  } catch { /* offline: the panel says so */ }
}
