import base64
import json
import logging

import httpx

from ..config import settings
from ..models import Candidate
from .prompts import EXTRACT_PROMPT, EXTRACT_SCHEMA, IMAGE_PROMPT, IMAGE_SCHEMA

log = logging.getLogger("briefready.ai")
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CATEGORIES = {"deliverable", "feature", "constraint", "date", "responsibility", "budget", "style", "other"}
KEYS = {"pages", "features", "content_owner", "branding", "hosting", "deadline", "done", "budget", "platform",
        "usage", "formats", "length", "venue", "guests"}
FALLBACK_NOTICE = "Gemini could not be reached. The sentences it was needed for are listed under \u201cNot sorted yet\u201d."


def _call(parts: list[dict], schema: dict) -> dict:
    problem: Exception = RuntimeError("no model configured")
    for model in settings.gemini_models:
        for config in ({"responseFormat": {"text": {"mimeType": "application/json", "schema": schema}}},
                       {"responseMimeType": "application/json"}):
            try:
                reply = httpx.post(URL.format(model=model), headers={"x-goog-api-key": settings.gemini_key},
                                   json={"contents": [{"parts": parts}], "generationConfig": config},
                                   timeout=settings.ai_timeout)
                reply.raise_for_status()
                parts_out = reply.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts_out if not p.get("thought"))
                data = json.loads(text)
                if not isinstance(data, dict):
                    raise ValueError("expected a JSON object")
                return data
            except httpx.HTTPStatusError as e:
                problem = e
                if e.response.status_code != 400:
                    break
            except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as e:
                problem = e
                break
    raise problem


def _failed(e: Exception) -> None:
    code = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else ""
    log.warning("AI call failed: %s %s", type(e).__name__, code)


def extract(text: str, project_type: str) -> tuple[list[Candidate] | None, str]:
    if not settings.gemini_key:
        return None, ""
    try:
        data = _call([{"text": EXTRACT_PROMPT.format(project_type=project_type)},
                      {"text": "<client_message>\n" + text.replace("</client_message>", "") + "\n</client_message>"}], EXTRACT_SCHEMA)
    except Exception as e:
        _failed(e)
        return None, FALLBACK_NOTICE
    points = []
    for p in data.get("points") or []:
        if not isinstance(p, dict) or not str(p.get("label") or "").strip() or not str(p.get("quote") or "").strip():
            continue
        points.append(Candidate(
            label=str(p["label"]).strip()[:120], quote=str(p["quote"]).strip()[:1500],
            category=p.get("category") if p.get("category") in CATEGORIES else "other",
            key=p.get("decision") if p.get("decision") in KEYS else "",
            unsure=bool(p.get("unsure"))))
    return points[:60], ""


def read_image(data: bytes, mime: str, request_text: str, note: str) -> dict | None:
    if not settings.gemini_key:
        return None
    try:
        return _call([{"text": IMAGE_PROMPT},
                      {"text": f"<request>\n{request_text[:3000]}\n</request>\n<note>\n{note[:500]}\n</note>"},
                      {"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}}], IMAGE_SCHEMA)
    except Exception as e:
        _failed(e)
        return None
