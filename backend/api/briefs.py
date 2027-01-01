import time
from textwrap import shorten
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from ..auth.users import User, required_user
from ..models import Analysis
from ..rules.pipeline import evidence_is_real
from ..storage import store
from .common import write_log

router = APIRouter(prefix="/api")
_edits: dict[tuple[str, str], float] = {}


def _save(user: User, brief_id: str | None, body: Analysis) -> dict:
    if not evidence_is_real(body):
        raise HTTPException(400, "This brief has a quote that is not in the client's message, so it was not saved.")
    data = body.model_dump(mode="json")
    data["preview"] = shorten(body.sources[0].content, 160, placeholder="…") if body.sources else ""
    data["unclear"] = sum(i.status == "unclear" for i in body.items)
    saved = store().save_brief(user, brief_id, data)
    if not saved:
        raise HTTPException(404, "This brief was not found.")
    if not brief_id:
        write_log(user, "save")
    elif _edits.get((user.id, brief_id), 0) < time.time() - 600:
        if len(_edits) > 2000:
            _edits.clear()
        _edits[(user.id, brief_id)] = time.time()
        write_log(user, "edit")
    return {"id": saved}


@router.get("/briefs")
def list_briefs(user: User = Depends(required_user)) -> list[dict]:
    return store().list_briefs(user)


@router.post("/briefs")
def create_brief(body: Analysis, user: User = Depends(required_user)) -> dict:
    return _save(user, None, body)


@router.get("/briefs/{brief_id}")
def open_brief(brief_id: UUID, user: User = Depends(required_user)) -> Analysis:
    data = store().get_brief(user, str(brief_id))
    if not data:
        raise HTTPException(404, "This brief was not found.")
    return Analysis.model_validate(data)


@router.put("/briefs/{brief_id}")
def update_brief(brief_id: UUID, body: Analysis, user: User = Depends(required_user)) -> dict:
    return _save(user, str(brief_id), body)


@router.delete("/briefs/{brief_id}")
def delete_brief(brief_id: UUID, user: User = Depends(required_user)) -> dict:
    if not store().delete_brief(user, str(brief_id)):
        raise HTTPException(404, "This brief was not found.")
    write_log(user, "delete")
    return {"ok": True}


@router.get("/logs")
def logs(user: User = Depends(required_user)) -> dict:
    return {"admin": store().is_admin(user), "rows": store().list_logs(user)}


@router.post("/logs/sign-in")
def log_sign_in(user: User = Depends(required_user)) -> dict:
    write_log(user, "sign in")
    return {"ok": True}
