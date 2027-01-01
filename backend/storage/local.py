import hashlib
import hmac
import json
import secrets
import sqlite3
import uuid
from contextlib import closing

from ..config import settings

SCHEMA = """
create table if not exists users (id text primary key, name text unique, role text not null default 'user');
create table if not exists sessions (token text primary key, user_id text not null);
create table if not exists briefs (id text primary key, user_id text not null, title text, project_type text,
  confirmed integer, total integer, data text not null, updated_at text not null default (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
create table if not exists logs (id integer primary key, user_id text not null, action text, status text,
  created_at text not null default (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
"""


def _db():
    db = sqlite3.connect(settings.local_db)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    if "password" not in [c["name"] for c in db.execute("pragma table_info(users)")]:
        db.execute("alter table users add column password text")
    if "email" not in [c["name"] for c in db.execute("pragma table_info(users)")]:
        db.execute("alter table users add column email text")
    return db


def _hash(password: str, salt: str) -> str:
    return salt + ":" + hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()


def account(create: bool, username: str, password: str, email: str = "") -> dict | None:
    name, email = username.strip().lower(), email.strip().lower()
    with closing(_db()) as db, db:
        row = db.execute("select * from users where lower(name)=? or email=?", (name, email or name)).fetchone()
        if create:
            if row and row["password"]:
                return None
            user_id = row["id"] if row else str(uuid.uuid4())
            db.execute("insert into users (id,name,role,password,email) values (?,?,?,?,?) on conflict(id) do update set name=excluded.name, password=excluded.password, email=excluded.email",
                       (user_id, name, "admin" if name == "admin" else "user", _hash(password, secrets.token_hex(16)), email))
        else:
            if not row or not row["password"] or not hmac.compare_digest(row["password"], _hash(password, row["password"].split(":")[0])):
                return None
            user_id, name = row["id"], row["name"]
        token = secrets.token_urlsafe(24)
        db.execute("insert into sessions values (?,?)", (token, user_id))
    return {"token": token, "name": name}


def user_for(token: str):
    with closing(_db()) as db:
        return db.execute("select u.* from users u join sessions s on s.user_id=u.id where s.token=?", (token,)).fetchone()


def save_brief(user, brief_id: str | None, data: dict) -> str | None:
    items = data["items"]
    row = (data["title"], data["project_type"], sum(i["status"] == "confirmed" for i in items), len(items), json.dumps(data))
    with closing(_db()) as db, db:
        if brief_id:
            done = db.execute("update briefs set title=?, project_type=?, confirmed=?, total=?, data=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') where id=? and user_id=?", (*row, brief_id, user.id))
            return brief_id if done.rowcount else None
        brief_id = str(uuid.uuid4())
        db.execute("insert into briefs (id,user_id,title,project_type,confirmed,total,data) values (?,?,?,?,?,?,?)", (brief_id, user.id, *row))
        return brief_id


def list_briefs(user) -> list[dict]:
    with closing(_db()) as db:
        return [dict(r) for r in db.execute("select id,title,project_type,confirmed,total,updated_at,json_extract(data,'$.preview') as preview,json_extract(data,'$.unclear') as unclear from briefs where user_id=? order by updated_at desc limit 100", (user.id,))]


def get_brief(user, brief_id: str) -> dict | None:
    with closing(_db()) as db:
        row = db.execute("select data from briefs where id=? and user_id=?", (brief_id, user.id)).fetchone()
        return json.loads(row["data"]) if row else None


def delete_brief(user, brief_id: str) -> bool:
    with closing(_db()) as db, db:
        return db.execute("delete from briefs where id=? and user_id=?", (brief_id, user.id)).rowcount > 0


def add_log(user, action: str, status: str) -> None:
    with closing(_db()) as db, db:
        db.execute("insert into logs (user_id,action,status) values (?,?,?)", (user.id, action, status))


def is_admin(user) -> bool:
    with closing(_db()) as db:
        row = db.execute("select role from users where id=?", (user.id,)).fetchone()
        return bool(row) and row["role"] == "admin"


def list_logs(user) -> list[dict]:
    where, args = ("", ()) if is_admin(user) else ("where l.user_id=?", (user.id,))
    with closing(_db()) as db:
        return [dict(r) for r in db.execute(f"select l.action,l.status,l.created_at,u.name from logs l join users u on u.id=l.user_id {where} order by l.id desc limit 200", args)]
