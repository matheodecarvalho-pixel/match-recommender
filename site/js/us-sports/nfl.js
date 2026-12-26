// Everything that is different about the NFL page. The rest is shared with the NBA (same folder).

const SPORT = {
  name: "NFL",
  data: "../nfl_matches_ranked.json",
  favKey: "eyeball.nfl.favs",
  start: "kick-off",
  signals: { stakes: "On the line", quality: "Quality", stars: "Star players", closeness: "Closeness", form: "Form",
    rivalry: "Rivalry", style: "Scoring" },
  espn: "https://site.api.espn.com/apis/site/v2/sports/football/nfl",
  liveHours: 5,  // how long after kick-off a game can still be on
};
