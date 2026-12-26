// Starts the football page. Loaded last, once every other file is in.

async function fetchData() {
  const found = await fetchJson(SOURCES);
  if (!found) throw new Error("matches_ranked.json not found");
  return found;
}

// A tab left open (or restored by the phone) keeps the page it had. When it comes back into view,
// check for a newer daily update and reload if there is one.
function watchForUpdates(shown) {
  let last = 0;
  document.addEventListener("visibilitychange", async () => {
    if (document.visibilityState !== "visible" || Date.now() - last < 60e3) return;
    last = Date.now();
    try {
      const r = await fetch(SOURCES[0], { cache: "no-cache" });
      if (r.ok && (await r.json()).generated_at !== shown) location.reload();
    } catch { /* offline: keep what is on screen */ }
  });
}

showLanding(!load(LANDING_KEY, false));  // before the data arrives, so nothing flashes

Promise.all([fetchData(), fetchJson(TV_SOURCES)]).then(([d, t]) => {
  data = d;
  window.RING_BANDS = d.ring_bands || null;
  tv = t;
  Object.assign(crests, d.crests || {});
  Object.assign(teamStyles, d.styles || {});
  setupCountry();
  const when = new Date(d.generated_at);
  const today = parisDay();
  const upcoming = d.matches.filter(m => m.day >= today).length;
  document.getElementById("updated").textContent =
    `${upcoming} match${upcoming === 1 ? "" : "es"} in the next ${d.window_days} days · updated ${dayFmt.format(when)}, ${timeFmt.format(when)}`;
  renderChips();
  setupFavourites();
  setupFeed();
  setupStyle();
  setupTabs();
  setupShell();
  render();
  setupBest();
  pollLive();
  watchForUpdates(d.generated_at);
}).catch(() => {
  // Offline, or the site is mid-deploy: say so plainly and offer a retry instead of a blank page.
  document.getElementById("updated").textContent = "Couldn't load this week's matches.";
  document.getElementById("days").replaceChildren(el("div", { class: "empty" },
    el("p", {}, "Check your connection, then try again. If it keeps failing, the site is being updated: give it a minute."),
    el("button", { type: "button", class: "primary retry", onclick: () => location.reload() }, "Try again")));
});
