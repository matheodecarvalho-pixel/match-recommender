// The "Live now" button: shows how many games are on.

function paintLiveButton(n, one, many) {
  const btn = document.getElementById("live-btn"), badge = btn.querySelector(".live-n");
  badge.hidden = !n; badge.textContent = n ? String(n) : "";
  btn.classList.toggle("has-live", n > 0);
  btn.setAttribute("aria-label", n ? `Live now, ${countOf(n, one, many)}` : "Live now, none at the moment");
}
