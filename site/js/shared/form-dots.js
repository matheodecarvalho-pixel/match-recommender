// Last 5 results as dots, oldest on the left: green win, grey draw, red loss.
// words: how the sport names each result, for example { W: "Win", D: "Draw", L: "Loss" }.

function formBar(results, words) {
  if (!results?.length) return null;
  const label = "Form, oldest first: " + results.map(([r, s, opp]) => `${words[r]} ${s} v ${opp}`).join(", ");
  return el("span", { class: "form-bar", role: "img", "aria-label": label },
    results.map(([r, s, opp]) => el("span", { class: "dot " + r, title: `${words[r]} ${s} v ${opp}` })));
}
