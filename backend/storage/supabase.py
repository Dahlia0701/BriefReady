import httpx
from fastapi import HTTPException

from ..config import settings


def _call(user, method: str, path: str, **kwargs):
    headers = {"apikey": settings.supabase_key, "Authorization": f"Bearer {user.token}"} | kwargs.pop("headers", {})
    try:
        reply = httpx.request(method, f"{settings.supabase_url}/rest/v1/{path}", headers=headers, timeout=15, **kwargs)
    except httpx.HTTPError as e:
        raise HTTPException(503, "The database is not answering. Please try again.") from e
    if reply.status_code >= 400:
        raise HTTPException(401 if reply.status_code == 401 else 502, "The database could not complete this. Please try again.")
    return reply.json() if reply.content else None


def save_brief(user, brief_id: str | None, data: dict) -> str | None:
    return _call(user, "POST", "rpc/save_brief", json={"p_id": brief_id, "p_data": data})


def list_briefs(user) -> list[dict]:
    return _call(user, "GET", "briefs", params={"select": "id,title,project_type,confirmed,total,updated_at,preview:extras->>preview,unclear:extras->>unclear", "order": "updated_at.desc", "limit": "100"})


def get_brief(user, brief_id: str) -> dict | None:
    return _call(user, "POST", "rpc/open_brief", json={"p_id": brief_id})


def delete_brief(user, brief_id: str) -> bool:
    rows = _call(user, "DELETE", "briefs", params={"id": f"eq.{brief_id}"}, headers={"Prefer": "return=representation"})
    return bool(rows)


def add_log(user, action: str, status: str) -> None:
    _call(user, "POST", "activity_logs", json={"user_id": user.id, "action": action, "status": status})


def is_admin(user) -> bool:
    rows = _call(user, "GET", "profiles", params={"select": "role", "id": f"eq.{user.id}"})
    return bool(rows) and rows[0]["role"] == "admin"


def list_logs(user) -> list[dict]:
    rows = _call(user, "GET", "activity_logs", params={"select": "action,status,created_at,profiles(name)", "order": "created_at.desc", "limit": "200"})
    return [{"action": r["action"], "status": r["status"], "created_at": r["created_at"], "name": (r.get("profiles") or {}).get("name", "")} for r in rows]
