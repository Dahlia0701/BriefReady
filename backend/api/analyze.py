from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth.users import User, current_user
from ..importers import whatsapp
from ..models import Analysis, Reference, Source
from ..privacy.masking import mask
from ..rules import explain, pipeline
from .common import limit_rate, write_log

router = APIRouter(prefix="/api")


class ChatRow(BaseModel):
    speaker: str = Field(max_length=60)
    text: str = Field(max_length=8000)


class AnalyzeRequest(BaseModel):
    text: str = Field(default="", max_length=12000)
    chat: list[ChatRow] = Field(default_factory=list, max_length=5000)
    clients: list[str] = Field(default_factory=list, max_length=20)
    references: list[Reference] = Field(default_factory=list, max_length=5)
    project_type: str = Field(default="", max_length=20)


class ReplyRequest(BaseModel):
    analysis: Analysis
    reply: str = Field(min_length=1, max_length=8000)


@router.post("/analyze", dependencies=[Depends(limit_rate)])
def analyze(body: AnalyzeRequest, user: User | None = Depends(current_user)) -> Analysis:
    notice = ""
    if body.chat:
        if not body.clients:
            raise HTTPException(400, "Please choose who the client is in this chat.")
        rows = [{"speaker": r.speaker, "text": mask(r.text)[0]} for r in body.chat]
        if not any(r["speaker"] in body.clients for r in rows):
            raise HTTPException(400, "The chosen client has no messages in this chat.")
        source, notice = whatsapp.to_source(rows, body.clients)
    else:
        text, hidden = mask(body.text.strip())
        if len(text) < 5:
            raise HTTPException(400, "Please paste the client's message first.")
        source = Source(id="s1", type="text", content=text, name="Client message")
        if hidden:
            notice = f"{hidden} phone number or email was hidden before the text was read." if hidden == 1 else f"{hidden} phone numbers or emails were hidden before the text was read."
    result = pipeline.analyse([source], body.references, body.project_type)
    result.notice = " ".join(n for n in (result.notice, notice) if n)
    write_log(user, "analysis", result.mode)
    return result


@router.post("/reply", dependencies=[Depends(limit_rate)])
def reply(body: ReplyRequest, user: User | None = Depends(current_user)) -> dict:
    if not pipeline.evidence_is_real(body.analysis):
        raise HTTPException(400, "This brief has a quote that is not in the client's message.")
    result, changes = pipeline.merge_reply(body.analysis, body.reply.strip())
    write_log(user, "client reply", result.mode)
    return {"analysis": result, "changes": changes}


@router.post("/refresh")
def refresh(analysis: Analysis) -> Analysis:
    return pipeline.finalise(analysis)


class ExplainRequest(BaseModel):
    analysis: Analysis
    item_id: str = Field(max_length=20)


class TryRequest(BaseModel):
    text: str = Field(min_length=5, max_length=12000)
    quote: str = Field(min_length=2, max_length=300)
    label: str = Field(min_length=2, max_length=60)


@router.post("/explain")
def explain_point(body: ExplainRequest) -> dict:
    a = body.analysis
    result = explain.trace_item(a.items, a.sources, body.item_id, a.project_type)
    if result is None:
        raise HTTPException(404, "This point could not be checked again.")
    return result


@router.post("/try")
def try_quote(body: TryRequest) -> dict:
    return explain.trace(Source(id="t", type="text", content=mask(body.text)[0]), body.quote.strip(), body.label.strip())
