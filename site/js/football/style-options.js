// My Style: the playing styles, quiz questions and profile names. Text and numbers only.

const STYLE_INFO = {
  possession: ["style-possession", "Possession & control", "Tiki-taka, patient build-up"],
  press: ["style-press", "High press & transition", "Win it high, attack fast"],
  low_block: ["style-low_block", "Low block & counter", "Compact, deep, strike on the break"],
  direct: ["style-direct", "Direct & physical", "Long balls, duels, set pieces"],
  chaos: ["style-chaos", "All-out attack", "Open games, risks at both ends"],
  pragmatic: ["style-pragmatic", "Pragmatic", "Adapt, control risk, manage the game"],
};
const STYLE_LEVELS = ["Avoid", "Not really", "Neutral", "Like", "Love"];  // -1 .. 1
const STYLE_POINTS = 12;   // a match with two teams you love gains up to 12 points
const CLASH_POINTS = 6;    // opposite philosophies meeting
const CLASHES = [["possession", "low_block"], ["possession", "press"], ["press", "low_block"], ["chaos", "pragmatic"]];

const STYLE_QUIZ = [
  { q: "What pace do you enjoy?", a: [
    ["Fast and vertical, end to end", { press: 1, chaos: 1, direct: 0.5, possession: -0.5 }],
    ["Slow, patient build-up", { possession: 1, pragmatic: 0.5, chaos: -0.5 }],
    ["Depends on the game", {}],
  ] },
  { q: "Tiki-taka or counter-attacks?", a: [
    ["Tiki-taka: keep the ball, wear them down", { possession: 1, low_block: -0.5 }],
    ["Counters: sit, wait, strike", { low_block: 1, press: 0.5, possession: -0.5 }],
    ["Both have their charm", {}],
  ] },
  { q: "A team hunting the ball in the opponent's box…", a: [
    ["That's the best thing in football", { press: 1 }],
    ["Fine either way", {}],
    ["I prefer teams that pick their moment", { low_block: 0.5, pragmatic: 0.5, press: -0.5 }],
  ] },
  { q: "A 4–4 with defenders all over the place:", a: [
    ["Yes please", { chaos: 1, pragmatic: -0.5 }],
    ["I'd rather watch a tactical battle", { pragmatic: 1, chaos: -1 }],
    ["Fun once in a while", {}],
  ] },
  { q: "Long balls, duels and set pieces:", a: [
    ["Proper football. Love it", { direct: 1 }],
    ["Not really my thing", { direct: -1 }],
    ["No strong feelings", {}],
  ] },
  { q: "Possession side against a deep block, or press against build-up: a clash of styles…", a: [
    ["That's what makes a game interesting", { __clash: true }],
    ["Doesn't matter to me", { __clash: false }],
  ] },
];
const STYLE_PROFILES = {
  possession: "The Tiki-Taka Purist", press: "The Heavy-Metal Fan", low_block: "The Counter-Attack Connoisseur",
  direct: "The Old-School Romantic", chaos: "The Chaos Lover", pragmatic: "The Chess Player",
};
