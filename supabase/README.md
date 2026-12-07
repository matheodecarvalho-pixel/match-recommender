# Accounts (Supabase)

Optional sign-in so a visitor's settings (My Feed, My Style, favourite teams, competition filters,
country, sort, spoiler toggle, my team) follow them across devices. Without an account the site
works exactly as before: settings stay in the browser's localStorage.

## What is set up (7 Dec 2026)
- Project **Eyeball** (`rfbzmvrufhyfsgzauite`), free plan, region eu-west-1 (Ireland).
- `schema.sql` has been run: table `public.user_settings` (one JSON row per user), row-level
  security with four policies (each user reads and writes only their own row), no access for
  signed-out visitors, and `delete_my_account()` for in-site account deletion.
- Auth: email sign-in on, sign-ups open. Site URL `https://www.eyeball.observer`, redirect
  allow-list `https://www.eyeball.observer/**`.
- The site uses only the **publishable** key (public by design). The secret key is never used
  in this repo and must never be.

## How the site uses it (`site/account.js`)
- The supabase-js library (pinned 2.119.2, with an integrity hash) is only downloaded when someone
  opens the 👤 panel or is already signed in.
- First sign-in on a device: if the account has saved settings they replace this device's
  (one page reload); if not, this device's settings are uploaded. After that, every change is
  uploaded 1.5 s later. Last write wins.
- Launch switch: `PUBLIC = false` in `account.js`. While false, the 👤 button only shows for
  someone who opened the site once with `?accounts` in the address.

## Before turning `PUBLIC` on
Supabase's built-in email sender allows **2 emails per hour for the whole project** and its
templates can't be edited. For real users, either:
1. **Custom SMTP** (e.g. Resend's free tier, 100 emails/day): needs a Resend account and a few DNS
   records on eyeball.observer at Cloudflare to verify the domain; then Supabase › Authentication ›
   Emails › SMTP Settings. Also lets the email include a 6-digit code (`{{ .Token }}`), which
   works when the link opens in another browser (common on phones).
2. **Sign in with Google**: no email sending at all. Needs an OAuth client in Google Cloud Console
   (free), then Supabase › Authentication › Sign In / Providers › Google. `account.js` would need
   a "Continue with Google" button (small change).

Also fill in the contact email in `site/privacy.html` before launch, and update that page if
analytics is turned on.
