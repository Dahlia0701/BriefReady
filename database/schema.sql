create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  name text not null default '' check (char_length(name) <= 60),
  role text not null default 'user' check (role in ('user', 'admin')),
  created_at timestamptz not null default now()
);

alter table public.profiles add column if not exists username text unique check (username ~ '^[a-z0-9_]{3,20}$');

create table if not exists public.login_tries (
  username text not null,
  tried_at timestamptz not null default now()
);

create table if not exists public.briefs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  title text not null check (char_length(title) <= 120),
  project_type text not null check (char_length(project_type) <= 20),
  extras jsonb not null default '{}',
  confirmed int not null default 0,
  total int not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.sources (
  brief_id uuid not null references public.briefs (id) on delete cascade,
  id text not null,
  position int not null,
  type text not null check (type in ('text', 'whatsapp', 'image', 'reply')),
  name text not null default '',
  content text not null check (char_length(content) <= 40000),
  messages jsonb not null default '[]',
  primary key (brief_id, id)
);

create table if not exists public.items (
  brief_id uuid not null references public.briefs (id) on delete cascade,
  id text not null,
  position int not null,
  label text not null,
  value text not null default '',
  category text not null,
  key text not null default '',
  concept text not null default '',
  status text not null check (status in ('confirmed', 'unclear', 'missing')),
  excluded boolean not null default false,
  evidence jsonb not null default '[]',
  reason text not null default '',
  code text not null default '',
  added_by_user boolean not null default false,
  edited_by_user boolean not null default false,
  primary key (brief_id, id)
);

create table if not exists public.questions (
  brief_id uuid not null references public.briefs (id) on delete cascade,
  id text not null,
  position int not null,
  item_id text not null default '',
  question text not null,
  reason text not null,
  priority int not null,
  primary key (brief_id, id)
);

create table if not exists public.activity_logs (
  id bigint generated always as identity primary key,
  user_id uuid not null references public.profiles (id) on delete cascade,
  action text not null check (char_length(action) <= 40),
  status text not null default 'ok' check (char_length(status) <= 40),
  created_at timestamptz not null default now()
);

create index if not exists briefs_by_user on public.briefs (user_id, updated_at desc);
create index if not exists logs_by_user on public.activity_logs (user_id, created_at desc);

create or replace function public.new_profile() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, name, username)
  values (new.id, left(coalesce(new.raw_user_meta_data ->> 'name', ''), 60), lower(new.raw_user_meta_data ->> 'username'))
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.new_profile();

update public.profiles p set username = split_part(u.email, '@', 1)
from auth.users u
where u.id = p.id and p.username is null and u.email like '%@users.briefready.invalid';

create extension if not exists pgcrypto with schema extensions;

create or replace function public.username_free(p_username text) returns boolean
language sql stable security definer set search_path = '' as $$
  select not exists (select 1 from public.profiles where username = lower(trim(p_username)))
$$;

create or replace function public.sign_in_email(p_username text, p_password text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_name text := left(lower(trim(p_username)), 20);
  v_email text;
begin
  delete from public.login_tries where tried_at < now() - interval '15 minutes';
  if (select count(*) from public.login_tries where username = v_name) >= 10 then
    return jsonb_build_object('wait', true);
  end if;
  select u.email into v_email
  from public.profiles p join auth.users u on u.id = p.id
  where p.username = v_name
    and case when u.encrypted_password like '$2%' then u.encrypted_password = extensions.crypt(p_password, u.encrypted_password) else false end;
  if v_email is null then
    insert into public.login_tries (username) values (v_name);
    return '{}'::jsonb;
  end if;
  return jsonb_build_object('email', v_email);
end $$;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.profiles where id = (select auth.uid()) and role = 'admin')
$$;

alter table public.profiles enable row level security;
alter table public.briefs enable row level security;
alter table public.sources enable row level security;
alter table public.items enable row level security;
alter table public.questions enable row level security;
alter table public.activity_logs enable row level security;
alter table public.login_tries enable row level security;

revoke all on public.profiles, public.briefs, public.sources, public.items, public.questions, public.activity_logs, public.login_tries from anon, authenticated;
grant select on public.profiles to authenticated;
grant select, insert, update, delete on public.briefs, public.sources, public.items, public.questions to authenticated;
grant select on public.activity_logs to authenticated;
grant insert (user_id, action, status) on public.activity_logs to authenticated;

drop policy if exists "own profile, or all for admin" on public.profiles;
create policy "own profile, or all for admin" on public.profiles for select to authenticated
  using (id = (select auth.uid()) or (select public.is_admin()));

drop policy if exists "own briefs" on public.briefs;
create policy "own briefs" on public.briefs for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

do $$
declare t text;
begin
  foreach t in array array['sources', 'items', 'questions'] loop
    execute format('drop policy if exists "parts of own briefs" on public.%I', t);
    execute format('create policy "parts of own briefs" on public.%I for all to authenticated
      using (exists (select 1 from public.briefs b where b.id = brief_id and b.user_id = (select auth.uid())))
      with check (exists (select 1 from public.briefs b where b.id = brief_id and b.user_id = (select auth.uid())))', t);
  end loop;
end $$;

drop policy if exists "own logs, or all for admin" on public.activity_logs;
create policy "own logs, or all for admin" on public.activity_logs for select to authenticated
  using (user_id = (select auth.uid()) or (select public.is_admin()));
drop policy if exists "write own logs" on public.activity_logs;
create policy "write own logs" on public.activity_logs for insert to authenticated
  with check (user_id = (select auth.uid()));

create or replace function public.save_brief(p_id uuid, p_data jsonb) returns uuid
language plpgsql security invoker set search_path = '' as $$
declare b uuid := p_id;
begin
  if b is null then
    insert into public.briefs (title, project_type) values (p_data ->> 'title', p_data ->> 'project_type') returning id into b;
  else
    perform 1 from public.briefs where id = b and user_id = (select auth.uid()) for update;
    if not found then return null; end if;
    delete from public.sources where brief_id = b;
    delete from public.items where brief_id = b;
    delete from public.questions where brief_id = b;
  end if;

  insert into public.sources (brief_id, id, position, type, name, content, messages)
    select b, x ->> 'id', n, x ->> 'type', x ->> 'name', x ->> 'content', x -> 'messages'
    from jsonb_array_elements(p_data -> 'sources') with ordinality as s (x, n);
  insert into public.items (brief_id, id, position, label, value, category, key, concept, status, excluded, evidence, reason, code, added_by_user, edited_by_user)
    select b, x ->> 'id', n, x ->> 'label', x ->> 'value', x ->> 'category', x ->> 'key', x ->> 'concept', x ->> 'status',
           (x ->> 'excluded')::boolean, x -> 'evidence', x ->> 'reason', x ->> 'code', (x ->> 'added_by_user')::boolean, (x ->> 'edited_by_user')::boolean
    from jsonb_array_elements(p_data -> 'items') with ordinality as s (x, n);
  insert into public.questions (brief_id, id, position, item_id, question, reason, priority)
    select b, x ->> 'id', n, x ->> 'item_id', x ->> 'question', x ->> 'reason', (x ->> 'priority')::int
    from jsonb_array_elements(p_data -> 'questions') with ordinality as s (x, n);

  update public.briefs set
    title = p_data ->> 'title', project_type = p_data ->> 'project_type', updated_at = now(),
    extras = p_data - array['title', 'project_type', 'sources', 'items', 'questions'],
    total = (select count(*) from public.items i where i.brief_id = b),
    confirmed = (select count(*) from public.items i where i.brief_id = b and i.status = 'confirmed')
  where id = b;
  return b;
end $$;

create or replace function public.open_brief(p_id uuid) returns jsonb
language sql stable security invoker set search_path = '' as $$
  select b.extras || jsonb_build_object(
    'title', b.title, 'project_type', b.project_type,
    'sources', coalesce((select jsonb_agg(to_jsonb(s) - array['brief_id', 'position'] order by s.position) from public.sources s where s.brief_id = b.id), '[]'),
    'items', coalesce((select jsonb_agg(to_jsonb(i) - array['brief_id', 'position'] order by i.position) from public.items i where i.brief_id = b.id), '[]'),
    'questions', coalesce((select jsonb_agg(to_jsonb(q) - array['brief_id', 'position'] order by q.position) from public.questions q where q.brief_id = b.id), '[]'))
  from public.briefs b where b.id = p_id
$$;

revoke execute on function public.new_profile() from public, anon, authenticated;
revoke execute on function public.is_admin(), public.save_brief(uuid, jsonb), public.open_brief(uuid) from public, anon;
grant execute on function public.is_admin(), public.save_brief(uuid, jsonb), public.open_brief(uuid) to authenticated;
revoke execute on function public.username_free(text), public.sign_in_email(text, text) from public;
grant execute on function public.username_free(text), public.sign_in_email(text, text) to anon, authenticated;
