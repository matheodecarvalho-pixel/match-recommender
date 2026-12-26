// My Feed: the sliders, presets, quiz questions and profile names. Text and numbers only.

// Slider id -> label, hint. Stakes are split by the kind of race.
const SLIDERS = [
  ["big_match", "Big matches", "Heavyweight clubs"],
  ["title", "Title races", "Teams fighting for the top, and knockouts"],
  ["europe", "Fight for Europe", "European places, top 8 / top 24"],
  ["relegation", "Relegation battles", "Drama at the bottom"],
  ["entertainment", "Goals", "Teams scoring and conceding a lot"],
  ["form", "Form", "Teams on a roll"],
  ["rivalry", "Rivalries", "Derbies and European classics"],
  ["revenge", "Revenge", "Old clubs and old scores to settle"],
  ["par", "Surprises & slumps", "Teams far above or below their usual place"],
  ["closeness", "Close games", "Evenly matched teams"],
];
const LEVELS = ["Don't care", "A little", "Normal", "A lot", "Can't miss it"];  // 0, 0.5, 1, 1.5, 2
const STAKE_KIND = { stakes_title: "title", stakes_knockout: "title", stakes_europe: "europe", stakes_cutoff: "europe", stakes_relegation: "relegation" };

const PRESETS = {
  "Balanced": {},
  "Big games only": { big_match: 2, rivalry: 1.5, title: 1.5, entertainment: 0.5, form: 0.5, europe: 0.5, relegation: 0, closeness: 0.5 },
  "Goals galore": { entertainment: 2, form: 1.5, closeness: 0.5, big_match: 0.5, europe: 0.5, relegation: 0.5 },
  "Drama at the bottom": { relegation: 2, par: 2, closeness: 1.5, title: 0.5, big_match: 0.5 },
  "Title races": { title: 2, europe: 1.5, big_match: 1, closeness: 1.5, relegation: 0.5 },
};

// Six quick questions; each answer sets a few sliders (later answers win).
const QUIZ = [
  { q: "Saturday night, one match on TV. You pick…", a: [
    ["Two giants, whatever's on the line", { big_match: 2, rivalry: 1.5 }],
    ["A wild 4–3 between two mid-table sides", { entertainment: 2, closeness: 0.5 }],
    ["The bottom two fighting to stay up", { relegation: 2, closeness: 1.5 }],
    ["First v second, one point apart", { title: 2, closeness: 1.5 }],
  ] },
  { q: "Can a 0–0 be a great game?", a: [
    ["Yes, give me a tactical battle", { closeness: 2, entertainment: 0.5 }],
    ["Never. I want goals", { entertainment: 2, closeness: 0.5 }],
    ["Depends who's playing", { big_match: 1.5 }],
  ] },
  { q: "Derbies and rivalries are…", a: [
    ["The best games of the season", { rivalry: 2 }],
    ["A nice bonus", { rivalry: 1 }],
    ["Just another game", { rivalry: 0.5 }],
  ] },
  { q: "A player facing his old club, or a team that knocked yours out last year:", a: [
    ["Spicy. I'm in", { revenge: 2 }],
    ["Fun detail", { revenge: 1 }],
    ["Couldn't care less", { revenge: 0 }],
  ] },
  { q: "Spurs bottom of the table, Brighton up in 3rd…", a: [
    ["I love a giant in crisis or a surprise team", { par: 2 }],
    ["I'd rather watch teams in form", { form: 2, par: 0.5 }],
    ["Doesn't change much for me", { par: 1 }],
  ] },
  { q: "The race for European spots…", a: [
    ["Glued to it", { europe: 2 }],
    ["Only the title matters", { title: 2, europe: 0.5 }],
    ["Not my thing", { europe: 0.5, title: 1 }],
  ] },
];
const PROFILES = {  // strongest slider -> what we call you
  big_match: "The Big-Game Hunter", entertainment: "The Goal Junkie", relegation: "The Drama Seeker",
  title: "The Title Chaser", europe: "The Table Watcher", rivalry: "The Derby Devotee",
  revenge: "The Grudge Keeper", par: "The Crisis Watcher", form: "The Form Reader",
  closeness: "The Purist",
};
