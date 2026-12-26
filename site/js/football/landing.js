// Home page, and the buttons that lead in and out of it.

const LANDING_KEY = "mr.seenLanding";

function showLanding(show) {
  document.getElementById("landing").hidden = !show;
  document.getElementById("app").hidden = show;
  window.scrollTo(0, 0);
}

function setupShell() {
  const enter = () => { save(LANDING_KEY, true); showLanding(false); };
  document.getElementById("enter").addEventListener("click", enter);
  document.getElementById("go-football").addEventListener("click", e => { e.preventDefault(); enter(); });
  document.getElementById("enter-quiz").addEventListener("click", () => {
    enter();
    endQuiz();
    document.getElementById("feed").showModal();
    startQuiz();
  });
  document.getElementById("home").addEventListener("click", () => showLanding(true));
  const comps = document.getElementById("comps");
  document.getElementById("open-comps").addEventListener("click", () => comps.showModal());
  const setAll = hide => {
    hidden = new Set(hide ? [...new Set(data.matches.map(m => m.competition))] : []);
    save(COMP_KEY, [...hidden]);
    renderChips();
    render();
  };
  document.getElementById("comps-all").addEventListener("click", () => setAll(false));
  document.getElementById("comps-none").addEventListener("click", () => setAll(true));
}
