import httpx
import pytest

from backend.ai import gemini
from backend.config import settings
from backend.models import Item
from backend.rules.pipeline import finalise
from tests.conftest import get
from tests.test_rules import BAKERY


def fake(monkeypatch, points):
    settings.gemini_key = "test"
    monkeypatch.setattr(gemini, "_call", lambda parts, schema: {"points": points})


def point(label, quote, **kw):
    return {"label": label, "quote": quote, "category": "feature", "decision": "features", "unsure": False} | kw


def test_invented_points_are_thrown_away(read, monkeypatch):
    fake(monkeypatch, [point("Website", "a website"), point("Payment gateway", "online payments"), "junk", {"label": "x"}])
    a = read("I need a website for my shop. Handle spare parts warranty claims.")
    assert a.mode == "ai" and a.rejected == 1 and get(a, "payments") is None


def test_ai_cannot_turn_a_refusal_into_a_feature(read, monkeypatch):
    fake(monkeypatch, [point("Login", "login")])
    assert get(read("A website. We don't need login. Handle warranty claims."), "login").excluded


def test_unsure_ai_point_is_not_confirmed(read, monkeypatch):
    fake(monkeypatch, [point("Warranty claims", "warranty claims", unsure=True)])
    item = next(i for i in read("A website. Customers handle warranty claims there.").items if i.label == "Warranty claims")
    assert item.status == "unclear"


def test_ai_failure_uses_basic_mode(read, monkeypatch):
    settings.gemini_key = "test"
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectTimeout("slow")))
    a = read("I need a website with a blog. Customers handle warranty claims there.")
    assert a.mode == "basic" and "could not be reached" in a.notice and "warranty" in a.leftovers[0].quote and get(a, "blog").status == "confirmed"


def test_request_shape_and_older_format(monkeypatch):
    settings.gemini_key = "secret"
    sent = []

    def post(url, headers, json, timeout):
        sent.append((url, headers, json))
        if "responseFormat" in json["generationConfig"]:
            return httpx.Response(400, request=httpx.Request("POST", url))
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"candidates": [{"content": {"parts": [{"text": '{"points": []}'}]}}]})
    monkeypatch.setattr(httpx, "post", post)
    assert gemini.extract("hello", "website") == ([], "")
    assert len(sent) == 2 and "secret" not in sent[0][0] and sent[0][1]["x-goog-api-key"] == "secret"


def test_gemini_is_not_called_when_our_rules_sorted_everything(read, monkeypatch):
    settings.gemini_key = "test"
    monkeypatch.setattr(gemini, "_call", lambda *a: pytest.fail("Gemini was called"))
    a = read(BAKERY)
    assert a.mode == "basic" and a.notice == "" and a.leftovers == []


def test_only_the_leftover_sentence_is_sent(read, monkeypatch):
    settings.gemini_key, sent = "test", []
    monkeypatch.setattr(gemini, "_call", lambda parts, schema: sent.append(parts[1]["text"]) or {"points": [point("Warranty claims", "handle warranty claims")]})
    a = read("I need a website with a gallery. Customers handle warranty claims there.")
    assert "warranty" in sent[0] and "gallery" not in sent[0]
    assert a.leftovers == [] and next(i for i in a.items if i.label == "Warranty claims").status == "confirmed"


def test_always_mode_sends_the_whole_message(read, monkeypatch):
    settings.gemini_key, settings.gemini_use, sent = "test", "always", []
    monkeypatch.setattr(gemini, "_call", lambda parts, schema: sent.append(parts[1]["text"]) or {"points": []})
    read(BAKERY)
    assert "bakery" in sent[0]


def test_leftover_becomes_a_point(read):
    a = read("I need a website. Customers handle warranty claims there.")
    e = a.leftovers[0]
    a.items.append(Item(id="", label="Warranty", value=e.quote, status="unclear", evidence=[e], code="unsorted"))
    a = finalise(a)
    assert a.leftovers == [] and any("warranty" in q.question for q in a.questions)
