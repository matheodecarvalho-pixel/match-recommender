-- eyeball accounts: one row of settings per signed-in user.
-- Run once in the Supabase SQL editor (project "Eyeball", eu-west-1). Safe to re-run.
-- The site only ever uses the public (anon / publishable) key; row-level security below is
-- what stops one user from reading or changing anyone else's row.

create table if not exists public.user_settings (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  settings   jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  -- My Feed, My Style, favourites and filters are a few KB at most.
  constraint settings_size check (octet_length(settings::text) < 20000)
);

alter table public.user_settings enable row level security;

drop policy if exists "read own settings"   on public.user_settings;
drop policy if exists "insert own settings" on public.user_settings;
drop policy if exists "update own settings" on public.user_settings;
drop policy if exists "delete own settings" on public.user_settings;

create policy "read own settings" on public.user_settings
  for select to authenticated using ((select auth.uid()) = user_id);
create policy "insert own settings" on public.user_settings
  for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "update own settings" on public.user_settings
  for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "delete own settings" on public.user_settings
  for delete to authenticated using ((select auth.uid()) = user_id);

-- Nobody signed out can touch the table at all.
revoke all on public.user_settings from anon;

-- "Delete my account" in the site (GDPR right to erasure): removes the user and, by cascade,
-- their settings. Runs as the table owner but only ever deletes the caller's own user.
create or replace function public.delete_my_account()
returns void
language sql
security definer
set search_path = ''
as $$
  delete from auth.users where id = auth.uid();
$$;

revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
