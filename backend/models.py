from typing import Literal, Optional

from pydantic import BaseModel, Field

Status = Literal["confirmed", "unclear", "missing"]


class Message(BaseModel):
    speaker: str = Field(max_length=60)
    is_client: bool
    start: int = Field(ge=0)
    end: int = Field(ge=0)


class Source(BaseModel):
    id: str = Field(max_length=20)
    type: Literal["text", "whatsapp", "image", "reply"]
    content: str = Field(max_length=40000)
    messages: list[Message] = Field(default_factory=list, max_length=500)
    name: str = Field(default="", max_length=120)


class Evidence(BaseModel):
    source_id: str = Field(max_length=20)
    quote: str = Field(max_length=2000)
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    speaker: str = Field(default="", max_length=60)


class Item(BaseModel):
    id: str = Field(max_length=20)
    label: str = Field(max_length=200)
    value: str = Field(default="", max_length=2000)
    category: str = Field(default="other", max_length=30)
    key: str = Field(default="", max_length=40)
    concept: str = Field(default="", max_length=40)
    status: Status
    excluded: bool = False
    evidence: list[Evidence] = Field(default_factory=list, max_length=5)
    reason: str = Field(default="", max_length=400)
    code: str = Field(default="", max_length=30)
    added_by_user: bool = False
    edited_by_user: bool = False


class Question(BaseModel):
    id: str = Field(max_length=20)
    item_id: str = Field(default="", max_length=20)
    question: str = Field(max_length=600)
    reason: str = Field(max_length=400)
    priority: int


class Contradiction(BaseModel):
    title: str = Field(max_length=200)
    detail: str = Field(max_length=400)
    question: str = Field(max_length=400)
    must_choose: bool = False
    item_ids: list[str] = Field(default_factory=list, max_length=20)


class Reference(BaseModel):
    name: str = Field(max_length=120)
    note: str = Field(default="", max_length=500)
    description: str = Field(default="", max_length=600)
    relevant: Optional[bool] = None
    moves: bool = False


class Analysis(BaseModel):
    title: str = Field(default="Untitled brief", max_length=120)
    project_type: str = Field(default="website", max_length=20)
    mode: Literal["ai", "basic"] = "basic"
    notice: str = Field(default="", max_length=400)
    sources: list[Source] = Field(default_factory=list, max_length=20)
    items: list[Item] = Field(default_factory=list, max_length=200)
    questions: list[Question] = Field(default_factory=list, max_length=20)
    contradictions: list[Contradiction] = Field(default_factory=list, max_length=20)
    leftovers: list[Evidence] = Field(default_factory=list, max_length=60)
    dismissed: list[str] = Field(default_factory=list, max_length=50)
    rejected: int = 0
    brief_text: str = Field(default="", max_length=20000)


class Candidate(BaseModel):
    label: str
    quote: str
    category: str = "other"
    key: str = ""
    concept: str = ""
    unsure: bool = False
    source_id: str = ""
    start: Optional[int] = None
    end: Optional[int] = None
