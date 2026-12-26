// My Feed panel: sliders, presets and quiz.

function saveFeed() {
  save(FEED_KEY, feed);
  document.getElementById("open-feed").classList.toggle("on", Object.keys(feed.mults).length > 0);
  document.getElementById("feed-name").textContent = feed.profile || (Object.keys(feed.mults).length ? "Custom" : "");
  render();
}

function applyMults(mults, profile) {
  feed = { mults: Object.fromEntries(Object.entries(mults).filter(([, v]) => v !== 1)), profile };
  saveFeed();
}

function drawSliders() {
  const box = document.getElementById("feed-sliders");
  box.replaceChildren(...SLIDERS.map(([id, label, hint]) => {
    const value = feed.mults[id] ?? 1;
    const out = el("output", {}, LEVELS[value * 2]);
    const input = el("input", { type: "range", min: "0", max: "2", step: "0.5", "aria-label": label });
    input.value = String(value);
    input.addEventListener("input", () => {
      const v = Number(input.value);
      out.textContent = LEVELS[v * 2];
      const mults = { ...feed.mults, [id]: v };
      applyMults(mults, null);
      markPreset();
    });
    return el("div", { class: "slider" },
      el("div", { class: "slider-head" }, el("strong", {}, label), out),
      input, el("span", { class: "hint" }, hint));
  }));
}

function markPreset() {
  const current = JSON.stringify(feed.mults);
  document.querySelectorAll("#feed-presets .chip").forEach(chip => {
    const p = Object.fromEntries(Object.entries(PRESETS[chip.textContent]).filter(([, v]) => v !== 1));
    chip.setAttribute("aria-pressed", String(JSON.stringify(p) === current && !feed.profile));
  });
}

function startQuiz() {
  const view = document.getElementById("quiz");
  const answers = {};
  document.getElementById("feed-main").hidden = true;
  view.hidden = false;
  const step = i => {
    if (i === QUIZ.length) return finish();
    const { q, a } = QUIZ[i];
    view.replaceChildren(
      el("p", { class: "quiz-step" }, `Question ${i + 1} of ${QUIZ.length}`),
      el("div", { class: "quiz-bar" }, el("div", { style: `width:${(i / QUIZ.length) * 100}%` })),
      el("h3", {}, q),
      ...a.map(([label, set]) => el("button", { type: "button", class: "answer", onclick: () => { Object.assign(answers, set); step(i + 1); } }, label)),
      el("button", { type: "button", class: "link", onclick: endQuiz }, "Cancel"));
  };
  const finish = () => {
    const top = Object.entries(answers).sort((x, y) => y[1] - x[1])[0];
    const profile = top && top[1] > 1 ? PROFILES[top[0]] : "The All-Rounder";
    applyMults(answers, profile);
    const picks = data.matches.map(rescore).sort((x, y) => y.score - x.score).slice(0, 3);
    view.replaceChildren(
      el("p", { class: "quiz-step" }, "Your football profile"),
      el("h3", { class: "profile" }, profile),
      el("p", {}, "Your top picks this week:"),
      el("ol", { class: "picks" }, picks.map(m => el("li", {}, `${m.home} v ${m.away} `, el("span", { class: "quiet" }, `(${m.score})`)))),
      el("button", { type: "button", class: "primary", onclick: () => { endQuiz(); document.getElementById("feed").close(); } }, "See my feed"),
      el("button", { type: "button", class: "link", onclick: endQuiz }, "Fine-tune the sliders"));
  };
  step(0);
}

function endQuiz() {
  document.getElementById("quiz").hidden = true;
  document.getElementById("feed-main").hidden = false;
  drawSliders();
  markPreset();
}

function setupFeed() {
  const dialog = document.getElementById("feed");
  document.getElementById("feed-presets").replaceChildren(...Object.keys(PRESETS).map(name =>
    el("button", { type: "button", class: "chip", "aria-pressed": "false",
      onclick: () => { applyMults({ ...PRESETS[name] }, name === "Balanced" ? null : name); drawSliders(); markPreset(); } }, name)));
  document.getElementById("start-quiz").addEventListener("click", startQuiz);
  document.getElementById("open-feed").addEventListener("click", () => { endQuiz(); dialog.showModal(); });
  document.getElementById("open-feed").classList.toggle("on", Object.keys(feed.mults).length > 0);
  document.getElementById("feed-name").textContent = feed.profile || (Object.keys(feed.mults).length ? "Custom" : "");
}
