// My Style panel: style sliders and quiz.

function saveStyle() {
  save(STYLE_KEY, myStyle);
  const on = Object.values(myStyle.prefs).some(v => v) || myStyle.clash;
  document.getElementById("open-style").classList.toggle("on", on);
  document.getElementById("style-name").textContent = myStyle.profile || (on ? "Custom" : "");
  render();
}

function drawStyleSliders() {
  const box = document.getElementById("style-sliders");
  box.replaceChildren(...Object.entries(STYLE_INFO).map(([id, [name, label, hint]]) => {
    const value = myStyle.prefs[id] ?? 0;
    const out = el("output", {}, STYLE_LEVELS[(value + 1) * 2]);
    const input = el("input", { type: "range", min: "-1", max: "1", step: "0.5", "aria-label": label });
    input.value = String(value);
    input.addEventListener("input", () => {
      const v = Number(input.value);
      out.textContent = STYLE_LEVELS[(v + 1) * 2];
      myStyle = { ...myStyle, prefs: { ...myStyle.prefs, [id]: v }, profile: null };
      saveStyle();
    });
    return el("div", { class: "slider" },
      el("div", { class: "slider-head" }, el("strong", {}, icon(name), ` ${label}`), out),
      input, el("span", { class: "hint" }, hint));
  }));
  const clash = document.getElementById("style-clash");
  clash.checked = !!myStyle.clash;
}

function startStyleQuiz() {
  const view = document.getElementById("style-quiz");
  const prefs = {};
  let clash = false;
  document.getElementById("style-main").hidden = true;
  view.hidden = false;
  const step = i => {
    if (i === STYLE_QUIZ.length) return finish();
    const { q, a } = STYLE_QUIZ[i];
    view.replaceChildren(
      el("p", { class: "quiz-step" }, `Question ${i + 1} of ${STYLE_QUIZ.length}`),
      el("div", { class: "quiz-bar" }, el("div", { style: `width:${(i / STYLE_QUIZ.length) * 100}%` })),
      el("h3", {}, q),
      ...a.map(([label, delta]) => el("button", { type: "button", class: "answer", onclick: () => {
        for (const [k, v] of Object.entries(delta)) {
          if (k === "__clash") clash = v;
          else prefs[k] = Math.max(-1, Math.min(1, (prefs[k] ?? 0) + v));
        }
        step(i + 1);
      } }, label)),
      el("button", { type: "button", class: "link", onclick: endStyleQuiz }, "Cancel"));
  };
  const finish = () => {
    const top = Object.entries(prefs).sort((x, y) => y[1] - x[1])[0];
    const profile = top && top[1] > 0 ? STYLE_PROFILES[top[0]] : "The Open Mind";
    myStyle = { prefs, clash, profile };
    saveStyle();
    const loved = Object.entries(prefs).filter(([, v]) => v > 0).sort((x, y) => y[1] - x[1]).map(([k]) => STYLE_INFO[k][1]);
    const picks = data.matches.map(rescore).filter(m => m.styleBonus.points > 0).sort((x, y) => y.score - x.score).slice(0, 3);
    view.replaceChildren(
      el("p", { class: "quiz-step" }, "Your football style"),
      el("h3", { class: "profile" }, profile),
      loved.length ? el("p", {}, "You enjoy: " + loved.join(", ")) : null,
      picks.length ? el("p", {}, "Matches in your style this week:") : null,
      picks.length ? el("ol", { class: "picks" }, picks.map(m => el("li", {}, `${m.home} v ${m.away} `, el("span", { class: "quiet" }, `(${m.score})`)))) : null,
      el("button", { type: "button", class: "primary", onclick: () => { endStyleQuiz(); document.getElementById("mystyle").close(); } }, "See my matches"),
      el("button", { type: "button", class: "link", onclick: endStyleQuiz }, "Fine-tune my style"));
  };
  step(0);
}

function endStyleQuiz() {
  document.getElementById("style-quiz").hidden = true;
  document.getElementById("style-main").hidden = false;
  drawStyleSliders();
}

function setupStyle() {
  const dialog = document.getElementById("mystyle");
  document.getElementById("start-style-quiz").addEventListener("click", startStyleQuiz);
  document.getElementById("open-style").addEventListener("click", () => { endStyleQuiz(); dialog.showModal(); });
  document.getElementById("style-clash").addEventListener("change", e => { myStyle = { ...myStyle, clash: e.target.checked }; saveStyle(); });
  document.getElementById("style-reset").addEventListener("click", () => { myStyle = { prefs: {}, clash: false, profile: null }; saveStyle(); drawStyleSliders(); });
  const on = Object.values(myStyle.prefs).some(v => v) || myStyle.clash;
  document.getElementById("open-style").classList.toggle("on", on);
  document.getElementById("style-name").textContent = myStyle.profile || (on ? "Custom" : "");
}
