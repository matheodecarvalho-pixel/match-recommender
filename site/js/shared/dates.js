// Dates and times, always shown in Paris time.

const dayFmt = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Paris" });
const timeFmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris" });
const isoDayFmt = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" });

// "2026-12-26" in Paris, today or a number of days from now.
const parisDay = (daysAhead = 0) => isoDayFmt.format(new Date(Date.now() + daysAhead * 864e5));

function dayLabel(iso) {
  if (iso === parisDay()) return "Today";
  if (iso === parisDay(1)) return "Tomorrow";
  return dayFmt.format(new Date(iso + "T12:00:00Z"));  // noon UTC: the same date in Paris
}

// "1 match", "3 matches", "2 games": one and many come from the sport.
const countOf = (n, one, many) => `${n} ${n === 1 ? one : many}`;

// Right of the day heading: the date when the heading says Today or Tomorrow, then how many matches.
function dayNote(iso, count) {
  const label = dayLabel(iso);
  return label === "Today" || label === "Tomorrow" ? `${dayFmt.format(new Date(iso + "T12:00:00Z"))}, ${count}` : count;
}

// For the "Best match ..." button: "today", "tomorrow" or "on Saturday".
function whenLabel(iso) {
  const label = dayLabel(iso);
  if (label === "Today" || label === "Tomorrow") return label.toLowerCase();
  return "on " + new Date(iso + "T12:00:00Z").toLocaleDateString("en-GB", { weekday: "long", timeZone: "UTC" });
}
