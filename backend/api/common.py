import logging
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, UploadFile

from ..config import settings
from ..storage import store

log = logging.getLogger("briefready")
_hits: dict[str, deque] = defaultdict(deque)


def limit_rate(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    who = forwarded or (request.client.host if request.client else "unknown")
    now = time.time()
    if len(_hits) > 5000:
        _hits.clear()
    hits = _hits[who]
    while hits and hits[0] < now - 60:
        hits.popleft()
    if len(hits) >= settings.rate_limit:
        raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
    hits.append(now)


def write_log(user, action: str, status: str = "ok") -> None:
    if user is None:
        return
    try:
        store().add_log(user, action, status)
    except Exception as e:
        log.warning("activity log failed: %s", type(e).__name__)


async def read_upload(file: UploadFile, limit: int) -> bytes:
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"This file is larger than {limit // (1024 * 1024)} MB.")
    if not data:
        raise HTTPException(400, "This file is empty.")
    return data
