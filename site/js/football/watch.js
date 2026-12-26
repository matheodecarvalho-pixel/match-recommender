// Where to watch: the TV channel for each match in the visitor's country.

// The time zone never leaves the device: it is only looked up in broadcasters.json.
function deviceCountry() {
  try {
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return tv?.timezones?.[zone] || null;
  } catch { return null; }
}

function watchInfo(m) {
  if (!tv || !country) return null;
  // ESPN lists US channels per match, which beats the competition-wide table.
  if (country === "US" && m.espn?.us_tv?.length) return { channels: m.espn.us_tv, source: "ESPN", perMatch: true };
  const entry = tv.rights?.[m.competition]?.[country];
  if (!entry) return null;
  // Some channels only show the final (M6 has the Champions League final in France).
  // Some clubs sell their own home games (Benfica on BTV); the final can add a free channel (M6).
  const base = entry.home_channels?.[m.home] || entry.channels;
  const channels = m.stage === "FINAL" && entry.final ? [...base, ...entry.final] : base;
  return { ...entry, channels, perMatch: false };
}

function watchLine(m) {
  const w = watchInfo(m);
  return w ? el("div", { class: "watch" }, icon("tv", " sm"), " " + w.channels.join(" · ")) : null;
}

// The channel name is already on the card, so the detail only speaks when there is no listing.
function watchDetail(m) {
  if (!country || watchInfo(m)) return null;
  const name = tv?.countries?.[country] || country;
  return el("p", { class: "watch-detail" }, `No listing for ${m.competition} in ${name}.`);
}

// Where the channel comes from, as a small link at the end of the breakdown.
function watchSource(m) {
  const w = watchInfo(m);
  if (!w) return null;
  return w.source === "ESPN" ? "ESPN" : el("a", { href: w.source, target: "_blank", rel: "noopener" }, "source");
}

function setupCountry() {
  // Two pickers (account panel and page footer) stay in sync.
  const selects = [...document.querySelectorAll("select.country-sel")];
  const auto = deviceCountry();
  country = load(COUNTRY_KEY, null) || auto;
  const names = Object.entries(tv?.countries || {}).sort((a, b) => a[1].localeCompare(b[1]));
  for (const select of selects) {
    select.replaceChildren(
      el("option", { value: "" }, auto ? `Auto (${tv.countries[auto] || auto})` : "Pick a country"),
      ...names.map(([code, name]) => el("option", { value: code }, name)));
    select.value = load(COUNTRY_KEY, null) || "";
    select.addEventListener("change", () => {
      country = select.value || auto;
      save(COUNTRY_KEY, select.value || null);
      for (const other of selects) other.value = select.value;
      render();
    });
  }
}
