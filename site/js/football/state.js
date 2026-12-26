// Football: what the page remembers while it is open, and the names its settings are saved under.
// Loaded before every other football file.

const SOURCES = ["matches_ranked.json", "../output/matches_ranked.json"];

const FEED_KEY = "mr.feed";

const STYLE_KEY = "mr.style";

const TV_SOURCES = ["broadcasters.json", "../data/broadcasters.json"];
const COUNTRY_KEY = "mr.country";
const FAV_KEY = "mr.favourites";
const COMP_KEY = "mr.competitions";

let data = null;
let feed = load(FEED_KEY, { mults: {}, profile: null });  // slider multipliers, quiz profile
let myStyle = load(STYLE_KEY, { prefs: {}, clash: false, profile: null });  // style -> -1..1
const teamStyles = {};  // team -> {style, confidence}
let tv = null;        // broadcasters.json: rights per competition and country
let country = null;   // ISO code: picked by hand, else from the device time zone
let favourites = new Set(load(FAV_KEY, []));
let hidden = new Set(load(COMP_KEY, []));  // competitions switched off

const RESULTS_SOURCES = ["results.json", "../output/results.json"];
const VIEW_KEY = "mr.view";
const SPOILER_KEY = "mr.hideScores";
const PAGE = 60;
let view = load(VIEW_KEY, "week");
const SORT_KEY = "mr.sort";

let sortBy = load(SORT_KEY, "score");  // "score" (best first) or "time" (kickoff order)
let results = null;
let shown = PAGE;
let hideScores = load(SPOILER_KEY, false);
