import time
from dataclasses import dataclass

import httpx
from fastapi import Header, HTTPException

from ..config import settings
from ..storage import local

_cache: dict[str, tuple[float, "User"]] = {}


@dataclass
class User:
    id: str
    token: str
    name: str = ""


def current_user(authorization: str = Header(default="")) -> User | None:
    token = authorization.removeprefix("Bearer ").strip()
    if not token or settings.accounts == "off":
        return None
    if settings.accounts == "local":
        row = local.user_for(token)
        if not row:
            raise HTTPException(401, "Please sign in again.")
        return User(id=row["id"], token=token, name=row["name"])

    now = time.time()
    if token in _cache and _cache[token][0] > now:
        return _cache[token][1]
    try:
        reply = httpx.get(f"{settings.supabase_url}/auth/v1/user", timeout=10,
                          headers={"apikey": settings.supabase_key, "Authorization": f"Bearer {token}"})
    except httpx.HTTPError as e:
        raise HTTPException(503, "The login service is not answering. Please try again.") from e
    if reply.status_code != 200:
        raise HTTPException(401, "Please sign in again.")
    data = reply.json()
    user = User(id=data["id"], token=token, name=(data.get("user_metadata") or {}).get("name", ""))
    if len(_cache) > 500:
        _cache.clear()
    _cache[token] = (now + 60, user)
    return user


def required_user(authorization: str = Header(default="")) -> User:
    user = current_user(authorization)
    if user is None:
        raise HTTPException(401, "Please sign in first.")
    return user
