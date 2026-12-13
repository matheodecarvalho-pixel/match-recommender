"use strict";
// Live scores for NBA and NFL cards, read straight from ESPN's public scoreboard in the browser
// (the same approach as the football page). Nothing is stored; if ESPN is unreachable the cards stay as they are.
// Pages set window.EYEBALL_LIVE = { site: <ESPN sport URL>, hours: <how long after tip-off a game can still be on> }.
(function () {
  const cfg = window.EYEBALL_LIVE;
  if (!cfg) return;
  const POLL_MS = 30000;
  const info = new Map();   // espn event id -> { state, detail, home, away, situation }

  // ESPN groups games by US Eastern date.
  const etDate = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" });
  const ymd = d => etDate.format(d).replaceAll("-", "");
  const cards = () => [...document.querySelectorAll("[data-game][data-kickoff]")];

  // Games worth asking about now: from 10 minutes before tip-off to `hours` after, and not finished yet.
  function wanted() {
    const now = Date.now();
    return cards().filter(c => {
      const k = new Date(c.dataset.kickoff).getTime();
      return now >= k - 10 * 60e3 && now <= k + cfg.hours * 3600e3 && info.get(c.dataset.game)?.state !== "post";
    });
  }

  function read(e) {
    const comp = (e.competitions || [])[0];
    if (!comp || !e.status || !e.status.type) return null;
    const side = {};
    for (const c of comp.competitors || []) side[c.homeAway] = c;
    if (!side.home || !side.away) return null;
    const sit = comp.situation && comp.situation.downDistanceText;
    return { state: e.status.type.state, detail: e.status.type.shortDetail || "",
      home: side.home.score, away: side.away.score, situation: sit || "" };
  }

  function paint(card) {
    const g = info.get(card.dataset.game);
    const strip = card.querySelector(".live");
    const mid = card.querySelector(".vs-mid");
    if (!strip || !mid) return;
    if (!g || g.state === "pre" || g.home == null || g.away == null) {
      strip.hidden = true; mid.textContent = "@"; mid.classList.remove("scored"); mid.setAttribute("aria-hidden", "true");
      return;
    }
    const inPlay = g.state === "in";
    strip.hidden = false;
    strip.classList.toggle("on", inPlay);
    const tag = document.createElement("span");
    tag.className = "live-tag";
    tag.textContent = inPlay ? `LIVE ${g.detail}` : g.detail;   // after the game ESPN says "Final" (or "Final/OT")
    strip.replaceChildren(tag);
    if (inPlay && g.situation) { const s = document.createElement("span"); s.className = "live-sit"; s.textContent = g.situation; strip.append(s); }
    // Away team is on the left, home on the right, so the score reads away – home.
    mid.textContent = `${g.away} – ${g.home}`;
    mid.classList.add("scored");
    mid.removeAttribute("aria-hidden");
    card.dataset.livePainted = g.state + g.home + g.away + g.detail;
  }
  const paintAll = () => cards().forEach(paint);

  // Which games are on now, for the Live now button and list.
  let sig = "";
  window.EyeballLive = { isLive: id => info.get(String(id))?.state === "in", isOver: id => info.get(String(id))?.state === "post" };
  function announce() {
    const ids = [...info].filter(([, v]) => v.state === "in").map(([k]) => k).sort();
    if (ids.join() === sig) return;
    sig = ids.join();
    document.dispatchEvent(new CustomEvent("eyeball:live", { detail: { count: ids.length } }));
  }

  let timer = null, started = false;
  const later = ms => { clearTimeout(timer); timer = setTimeout(poll, ms); };

  async function poll() {
    const asked = document.hidden ? [] : wanted();
    const days = new Set(asked.map(c => ymd(new Date(c.dataset.kickoff))));
    await Promise.all([...days].map(async day => {
      try {
        const r = await fetch(`${cfg.site}/scoreboard?dates=${day}`);
        if (!r.ok) return;
        for (const e of (await r.json()).events || []) { const v = read(e); if (v) info.set(String(e.id), v); }
      } catch { /* offline or feed down: keep what we last saw */ }
    }));
    if (asked.length) paintAll();
    announce();
    later(POLL_MS);
  }

  // Cards are rebuilt when you sort or change favourites: give the new ones their live state at once.
  let pending = false;
  new MutationObserver(() => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      if (!started && cards().length) { started = true; later(0); }   // first cards are on the page: ask ESPN now, not in 30 s
      cards().filter(c => !c.dataset.livePainted && info.has(c.dataset.game)).forEach(paint); });
  }).observe(document.body, { childList: true, subtree: true });

  document.addEventListener("visibilitychange", () => { if (!document.hidden) paintAll(); });
})();
