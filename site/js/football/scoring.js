// Re-scores each match on this device with My Feed, My Style and favourites. The base score comes from the pipeline.

// Favourites from scoring.json plus the ones picked on this device.
function isFavourite(team) {
  return favourites.has(team) || data.favourites.includes(team);
}

// Re-score with this device's favourites: the base score and bonus come from the pipeline.
// Points from My Style: average of how much you like each team's style, plus a clash bonus.
function styleBonus(m) {
  const styles = [teamStyles[m.home]?.style, teamStyles[m.away]?.style].filter(Boolean);
  if (!styles.length) return { points: 0, text: "" };
  const avg = styles.reduce((t, st) => t + (myStyle.prefs[st] ?? 0), 0) / styles.length;
  let points = Math.round(STYLE_POINTS * avg), text = "";
  const clash = myStyle.clash && styles.length === 2 &&
    CLASHES.some(([a, b]) => (styles[0] === a && styles[1] === b) || (styles[0] === b && styles[1] === a));
  if (clash) points += CLASH_POINTS;
  if (points) text = `${points > 0 ? "+" : ""}${points} My Style` + (clash ? " (clash of styles)" : "");
  return { points, text, clash };
}

function mult(signal, b) {
  const key = signal === "stakes" ? (STAKE_KIND[b.kind] || "title") : signal;
  return feed.mults[key] ?? 1;
}

// Re-score with this device's My Feed sliders. Weights are renormalised so the scale stays
// 0-100: turning everything up doesn't inflate scores, it changes which matches rise.
function rescore(m) {
  let raw = 0, w = 0, wm = 0;
  const parts = {};
  for (const [name, b] of Object.entries(m.breakdown)) {
    const weight = data.weights[name] || 0, k = mult(name, b);
    parts[name] = k;
    raw += b.points * k; w += weight; wm += weight * k;
  }
  const base = wm > 0 ? raw * (w / wm) : 0;
  const fav = isFavourite(m.home) || isFavourite(m.away);
  const boost = fav ? data.favourite_boost : 0;
  const sb = styleBonus(m);
  const score = Math.max(0, Math.min(100, Math.round(100 * (base + m.competition_bonus + (m.stage_bonus || 0)) / data.scale_reference) + boost + sb.points));
  const must = score >= data.must_watch_threshold || (m.tier1_rivalry && (feed.mults.rivalry ?? 1) > 0);
  const rec = !must && score >= data.recommended_threshold;
  return { ...m, score, boost, fav, must, rec, parts, personalBase: Math.round(base * 10) / 10, styleBonus: sb };
}
