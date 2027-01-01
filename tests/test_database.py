import json
import os
import subprocess

import pytest

from backend.config import ROOT
from backend.models import Analysis

URL = os.getenv("TEST_PG_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_PG_URL is not set")
A, B, ADMIN = (f"00000000-0000-0000-0000-00000000000{n}" for n in "123")
STUB = """
drop schema if exists public cascade; create schema public; grant usage on schema public to public;
drop schema if exists auth cascade; create schema auth;
do $$ begin create role anon; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
grant usage on schema auth to anon, authenticated;
create table auth.users (id uuid primary key, email text, raw_user_meta_data jsonb, encrypted_password text);
create schema if not exists extensions; grant usage on schema extensions to public;
drop extension if exists pgcrypto; create extension pgcrypto with schema extensions;
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('test.uid', true), '')::uuid $$;
alter default privileges in schema public grant all on tables to anon, authenticated;
"""


def sql(text, user=None, role="authenticated"):
    if user is not None:
        text = f"set role {role}; set test.uid = '{user}'; {text}"
    done = subprocess.run(["psql", URL, "-qAtX", "-v", "ON_ERROR_STOP=1"], input=text, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else f"ERROR {done.stderr}"


@pytest.fixture(scope="module", autouse=True)
def database():
    schema = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    for step in (STUB, schema, schema):
        assert "ERROR" not in sql(step), sql(step)
    out = sql(f"""insert into auth.users values ('{A}','a@x.com','{{"name":"Asha","role":"admin"}}'),('{B}','b@x.com','{{}}'),('{ADMIN}','c@x.com',null);
                  update public.profiles set role='admin' where id='{ADMIN}';""")
    assert "ERROR" not in out, out


def save(read, user, brief="null"):
    data = json.dumps(read("Website for my bakery with a blog. We don't need login.").model_dump(mode="json")).replace("'", "''")
    return sql(f"select public.save_brief({brief}, '{data}'::jsonb);", user)


def test_save_open_and_update(read):
    one = save(read, A)
    assert save(read, A, f"'{one}'") == one
    opened = Analysis.model_validate(json.loads(sql(f"select public.open_brief('{one}');", A)))
    want = read("Website for my bakery with a blog. We don't need login.")
    assert opened.items == want.items and opened.sources == want.sources and opened.questions == want.questions
    assert sql(f"select total > 0 and confirmed > 0 from briefs where id='{one}';", A) == "t"


def test_other_people_cannot_reach_a_brief(read):
    one = save(read, A)
    for other in (B, ADMIN):
        assert sql(f"select public.open_brief('{one}');", other) == ""
        assert save(read, other, f"'{one}'") == ""
        assert sql(f"select count(*) from briefs where id='{one}'; select count(*) from sources where brief_id='{one}'; select count(*) from items where brief_id='{one}';", other) == "0\n0\n0"
        assert sql(f"with d as (delete from briefs where id='{one}' returning 1) select count(*) from d;", other) == "0"
        assert "ERROR" in sql(f"insert into sources (brief_id,id,position,type,content) values ('{one}','x',9,'text','x');", other)
        assert "ERROR" in sql(f"insert into briefs (user_id,title,project_type) values ('{A}','x','x');", other)


def test_nobody_can_make_themselves_admin():
    assert sql(f"select role from profiles where id='{A}';", A) == "user"
    assert "ERROR" in sql("update profiles set role='admin';", A)
    assert "ERROR" in sql(f"insert into profiles (id,role) values (gen_random_uuid(),'admin');", A)


def test_logs():
    for who in (A, B):
        assert "ERROR" not in sql(f"insert into activity_logs (user_id,action,status) values ('{who}','save','ok');", who)
    assert sql("select count(distinct user_id) from activity_logs;", A) == "1"
    assert sql("select count(distinct user_id) from activity_logs;", ADMIN) == "2"
    assert "ERROR" in sql(f"insert into activity_logs (user_id,action,status) values ('{B}','fake','ok');", A)
    assert "ERROR" in sql("delete from activity_logs;", A) and "ERROR" in sql("update activity_logs set action='x';", ADMIN)


def test_visitors_without_login_get_nothing():
    for table in ("profiles", "briefs", "sources", "items", "questions", "activity_logs", "login_tries"):
        assert "ERROR" in sql(f"select * from {table};", "", "anon")
    assert "ERROR" in sql("select public.is_admin();", "", "anon")


def new_user(number, email, username, password="right-pass-1"):
    return sql(f"""insert into auth.users values ('00000000-0000-0000-0000-0000000000{number}', '{email}', '{{"name":"{username}","username":"{username}"}}',
                   extensions.crypt('{password}', extensions.gen_salt('bf', 4)));""")


def ask(username, password):
    return json.loads(sql(f"select public.sign_in_email('{username}', '{password}');", "", "anon"))


def test_username_gives_the_email_only_with_the_right_password():
    assert "ERROR" not in new_user(21, "meera@x.com", "Meera_1")
    assert sql("select public.username_free('MEERA_1'), public.username_free('nobody');", "", "anon") == "f|t"
    assert ask("meera_1", "right-pass-1") == {"email": "meera@x.com"} == ask(" MEERA_1 ", "right-pass-1")
    assert ask("meera_1", "wrong") == {} == ask("nobody", "right-pass-1")
    assert "ERROR" in new_user(22, "other@x.com", "meera_1")
    assert "ERROR" in sql("select * from login_tries;", A)


def test_username_sign_in_stops_after_ten_wrong_tries():
    new_user(23, "dev@x.com", "dev_user")
    assert all(ask("dev_user", "wrong") == {} for _ in range(10))
    assert ask("dev_user", "right-pass-1") == {"wait": True}
    sql("update public.login_tries set tried_at = now() - interval '16 minutes';")
    assert ask("dev_user", "right-pass-1") == {"email": "dev@x.com"}


def test_older_username_accounts_keep_working():
    sql(f"""insert into auth.users values ('00000000-0000-0000-0000-000000000024', 'old_name@users.briefready.invalid', '{{"name":"old_name"}}', extensions.crypt('right-pass-1', extensions.gen_salt('bf', 4)));""")
    assert "ERROR" not in sql((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    assert ask("old_name", "right-pass-1") == {"email": "old_name@users.briefready.invalid"}
