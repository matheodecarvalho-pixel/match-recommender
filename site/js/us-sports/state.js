// NBA and NFL: what the page remembers while it is open. SPORT comes from nba.js or nfl.js.

let data = null, sortBy = "score";
let favs = load(SPORT.favKey, []);
const saveFavs = () => save(SPORT.favKey, favs);
const isFav = m => favs.includes(m.home) || favs.includes(m.away);
// Same rule as the server: favourite boost on top of the score, capped at 100.
const shown = m => Math.min(100, m.score + (isFav(m) ? (data.favourite_boost || 0) : 0));
const gameCount = n => countOf(n, "game", "games");
