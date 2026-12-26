// eyeball accounts: optional sign-in so My Feed, My Style, favourites and filters follow you
// to any device. Without an account everything keeps working as before, saved on this device.
//
// Privacy: the Supabase library is only downloaded for people who open the account panel or
// are already signed in, so visitors who never use accounts make no request to Supabase.
// Supabase project: "Eyeball", EU (Ireland). The key below is the publishable key, made to be
// public: row-level security (supabase/schema.sql) limits every user to their own row.

(() => {
  const SUPABASE_URL = "https://rfbzmvrufhyfsgzauite.supabase.co";
  const SUPABASE_KEY = "sb_publishable_U3P7hGZt5QOWvHT6-bwrHA_GF2wh_Tt";
  const LIB = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.119.2/dist/umd/supabase.js";
  const LIB_SRI = "sha384-A97u3Qnt9GZHURO9YJZRe7VQgGUeFzcv6I1oIGnUTxQrCxnpQMwR0/G8F2zt9abZ";
  const SESSION_KEY = "sb-rfbzmvrufhyfsgzauite-auth-token";  // where supabase-js keeps the session

  // What follows you between devices. Not synced: whether you've seen the landing page and
  // which tab is open, which belong to the device.
  const SYNC_KEYS = ["mr.feed", "mr.style", "mr.favourites", "mr.competitions", "mr.country",
    "mr.sort", "mr.hideScores", "mr.myTeam", "eyeball.nba.favs", "eyeball.nfl.favs"];
  const RELOADED = "eyeball.synced";  // sessionStorage: reload at most once after pulling settings

  // Launch switch. While false, the account button only appears for people who opened the site
  // once with ?accounts in the address (remembered on that device) or are already signed in.
  // Turn on once sign-in emails go through our own sender: Supabase's built-in one sends at most
  // 2 emails an hour for the whole site.
  const PUBLIC = true;
  const OPT_IN = "eyeball.accounts";

  let client = null, user = null, pushTimer = null, pendingEmail = "";
  const $ = id => document.getElementById(id);

  const store = {
    get: k => { try { return localStorage.getItem(k); } catch { return null; } },
    set: (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  function loadLib() {
    if (window.supabase?.createClient) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = LIB; s.integrity = LIB_SRI; s.crossOrigin = "anonymous";
      s.onload = resolve; s.onerror = () => reject(new Error("lib"));
      document.head.append(s);
    });
  }

  async function getClient() {
    if (client) return client;
    await loadLib();
    client = window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true, flowType: "implicit" },
    });
    client.auth.onAuthStateChange((event, session) => {
      const was = user?.id;
      user = session?.user || null;
      paint();
      // Defer: supabase-js asks that no other Supabase call runs inside this callback.
      if (user && user.id !== was) setTimeout(pullOrPush, 0);
    });
    return client;
  }

  function collect() {
    const out = {};
    for (const k of SYNC_KEYS) {
      const v = store.get(k);
      if (v != null) out[k] = v;
    }
    return out;
  }

  // First sign-in on a device: if the account already has settings, they win (and the page
  // reloads once to show them); if it has none, this device's settings become the account's.
  async function pullOrPush() {
    if (!user) return;
    setStatus("Syncing…");
    const { data, error } = await client.from("user_settings").select("settings").eq("user_id", user.id).maybeSingle();
    if (error) return setStatus("Couldn't reach your account. Your settings are still saved on this device.");
    if (!data) return push();
    const cloud = data.settings || {};
    let changed = false, addBack = false;
    for (const k of SYNC_KEYS) {
      // Accounts made before NBA favourites existed have no such key: keep this device's and save them up.
      if (k === "eyeball.nba.favs" && !(k in cloud)) { addBack = store.get(k) != null; continue; }
      const v = k in cloud ? cloud[k] : null;
      if (store.get(k) !== v) { store.set(k, v); changed = true; }
    }
    if (addBack) push();
    if (changed && !sessionStorage.getItem(RELOADED)) {
      try { sessionStorage.setItem(RELOADED, "1"); } catch { /* ignore */ }
      location.replace(location.pathname);  // also drops any sign-in token from the address bar
      return;
    }
    setStatus(changed ? "Your account's settings are loaded. Reload the page to see them."
      : "Your settings are saved to your account.");
  }

  async function push() {
    if (!user) return;
    const { error } = await client.from("user_settings")
      .upsert({ user_id: user.id, settings: collect(), updated_at: new Date().toISOString() });
    setStatus(error ? "Couldn't save to your account just now. Saved on this device; we'll retry on your next change."
      : "Your settings are saved to your account.");
  }

  // Called by save() in storage.js after every settings change.
  function changed(key) {
    if (!user || !SYNC_KEYS.includes(key)) return;
    clearTimeout(pushTimer);
    pushTimer = setTimeout(push, 1500);
  }

  function setStatus(text) {
    const s = $("acct-status");
    if (s) s.textContent = text;
  }

  function paint() {
    const btn = $("open-account");
    if (!btn) return;  // the NBA page has no account panel: it only syncs
    btn.classList.toggle("on", !!user);
    btn.setAttribute("aria-label", user ? "Account: signed in" : "Sign in to save your settings");
    const lbl = $("landing-account-label");
    if (lbl) lbl.textContent = user ? "Your account" : "Sign in or sign up";
    $("acct-out").hidden = !!user;
    $("acct-in").hidden = !user;
    if (user) $("acct-email").textContent = user.email || "";
  }

  function showCodeStep(show) {
    $("acct-email-step").hidden = show;
    $("acct-code-step").hidden = !show;
    if (show) $("acct-code").focus();
  }

  async function sendCode(e) {
    e.preventDefault();
    const email = $("acct-email-input").value.trim();
    if (!email) return;
    const btn = $("acct-send");
    btn.disabled = true;
    setStatus("Sending…");
    try {
      const c = await getClient();
      const { error } = await c.auth.signInWithOtp({
        email, options: { shouldCreateUser: true, emailRedirectTo: location.origin + location.pathname },
      });
      if (error) {
        setStatus(error.status === 429
          ? "Too many sign-in emails right now. Please try again in a little while."
          : "Couldn't send the email. Check the address and try again.");
        return;
      }
      pendingEmail = email;
      setStatus(`Email sent to ${email}. It can take a minute; check your spam folder too.`);
      showCodeStep(true);
    } catch {
      setStatus("Couldn't reach the sign-in service. Check your connection.");
    } finally {
      btn.disabled = false;
    }
  }

  async function verifyCode(e) {
    e.preventDefault();
    const token = $("acct-code").value.replace(/\D/g, "");
    if (token.length < 6) return setStatus("Type the code from the email.");
    setStatus("Checking…");
    const { error } = await client.auth.verifyOtp({ email: pendingEmail, token, type: "email" });
    if (error) setStatus("That code didn't work. Check it, or send a new one.");
    // Success arrives through onAuthStateChange.
  }

  async function signOut() {
    await client.auth.signOut({ scope: "local" });
    user = null;
    paint();
    setStatus("Signed out. Your settings stay on this device.");
  }

  let deleteArmed = false;
  async function deleteAccount() {
    const btn = $("acct-delete");
    if (!deleteArmed) {
      deleteArmed = true;
      btn.textContent = "Tap again to delete your account for good";
      setTimeout(() => { deleteArmed = false; btn.textContent = "Delete my account"; }, 6000);
      return;
    }
    btn.disabled = true;
    const { error } = await client.rpc("delete_my_account");
    btn.disabled = false;
    if (error) return setStatus("Couldn't delete your account just now. Please try again.");
    await client.auth.signOut({ scope: "local" });
    user = null;
    paint();
    setStatus("Your account and its saved settings are deleted. Settings on this device are untouched.");
  }

  function enabled() {
    if (PUBLIC) return true;
    if (new URLSearchParams(location.search).has("accounts")) store.set(OPT_IN, "1");
    return store.get(OPT_IN) === "1" || store.get(SESSION_KEY) != null
      || /access_token=|error_description=/.test(location.hash);
  }

  function setup() {
    if (!enabled()) return;  // button stays hidden, nothing loads
    if (!$("open-account")) {  // NBA page: no panel, but a signed-in device still syncs its favourites
      if (store.get(SESSION_KEY)) getClient().catch(() => {});
      return;
    }
    $("open-account").hidden = false;
    $("landing-account").hidden = false;  // the home page offers it too
    const dialog = $("account");
    const openPanel = async () => {
      dialog.showModal();
      try { await getClient(); } catch { setStatus("Couldn't reach the sign-in service. Check your connection."); }
    };
    $("open-account").addEventListener("click", openPanel);
    $("landing-account").addEventListener("click", openPanel);
    $("acct-form").addEventListener("submit", sendCode);
    $("acct-code-form").addEventListener("submit", verifyCode);
    $("acct-back").addEventListener("click", () => { showCodeStep(false); setStatus(""); });
    $("acct-signout").addEventListener("click", signOut);
    $("acct-delete").addEventListener("click", deleteAccount);
    paint();
    // Signed in already, or coming back from the link in the email: start the client now.
    const fromEmail = /access_token=|error_description=/.test(location.hash);
    if (store.get(SESSION_KEY) || fromEmail) getClient().catch(() => {});
  }

  window.eyeballAccount = { changed };
  setup();
})();
