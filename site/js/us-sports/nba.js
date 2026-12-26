// Everything that is different about the NBA page. The rest is shared with the NFL (same folder).

const SPORT = {
  name: "NBA",
  data: "../nba_matches_ranked.json",
  favKey: "eyeball.nba.favs",
  start: "tip-off",
  signals: { stakes: "On the line", quality: "Quality", stars: "Stars", closeness: "Closeness", form: "Form",
    rivalry: "Rivalry", style: "Style and pace", former_team: "Return to former team", surprise: "Surprise team" },
  espn: "https://site.api.espn.com/apis/site/v2/sports/basketball/nba",
  liveHours: 4,  // how long after tip-off a game can still be on
};
