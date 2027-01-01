import pytest
from fastapi.testclient import TestClient

from backend.importers import whatsapp
from backend.main import app
from backend.rules.explain import trace_item
from backend.rules.pipeline import analyse
from tests.test_imports import ANDROID
from tests.test_rules import BAKERY

client = TestClient(app)


@pytest.mark.parametrize("label,quote,status,excluded", [
    ("Contact form", "contact form", "confirmed", False), ("Online shop", "online shop", "rejected", False),
    ("Login", "login", "confirmed", True), ("Blog", "a blog", "unclear", False), ("Online shop", "website for my bakery", "unclear", False)])
def test_try_a_quote(label, quote, status, excluded):
    r = client.post("/api/try", json={"text": BAKERY, "label": label, "quote": quote}).json()
    assert (r["status"], r["excluded"]) == (status, excluded)


def test_the_word_that_changed_the_meaning_is_shown():
    r = client.post("/api/try", json={"text": BAKERY, "label": "Blog", "quote": "a blog"}).json()
    step = next(s for s in r["steps"] if s["name"] == "What does the sentence mean?")
    a, b = step["spans"][1]
    assert r["text"][a:b] == "maybe"


def test_every_point_can_be_explained_and_agrees_with_its_label(read):
    chat = analyse([whatsapp.to_source(whatsapp.parse(ANDROID), ["Meera"])[0]], [])
    for a in (read(BAKERY), chat, read("Finish by 10 April. The deadline is 12 April. We don't have a logo.")):
        for item in a.items:
            r = trace_item(a.items, a.sources, item.id, a.project_type)
            assert r["status"] == item.status and r["steps"]
            checks = [s["ok"] for s in r["steps"]]
            assert all(checks) == (item.status == "confirmed"), (item.label, checks)
            for s in r["steps"]:
                assert all(0 <= x <= y <= len(r["text"]) for x, y in s["spans"] + s["windows"])
