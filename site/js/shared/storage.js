// Saving and loading: settings kept on this device, and data files fetched from the site.

function load(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function save(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* private mode: keep in memory */ }
  window.eyeballAccount?.changed(key);  // signed in: also save to the account (account.js)
}

async function fetchJson(sources) {
  for (const url of sources) {
    try {
      const r = await fetch(url, { cache: "no-cache" });
      if (r.ok) return await r.json();
    } catch { /* try the next location */ }
  }
  return null;
}
