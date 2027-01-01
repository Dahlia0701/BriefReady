import httpx
import pytest
from fastapi.testclient import TestClient

from backend.auth import users
from backend.config import settings
from backend.main import app

client = TestClient(app)
ID = "11111111-1111-1111-1111-111111111111"


@pytest.fixture
def calls(monkeypatch):
    settings.supabase_url, settings.supabase_key = "https://x.supabase.co", "anon"
    users._cache.clear()
    seen = []

    def answer(method, url, **kw):
        seen.append((method, url, kw))
        good = kw["headers"]["Authorization"] == "Bearer good"
        body = {"id": ID, "user_metadata": {"name": "Asha"}} if "/auth/" in url else ID if "rpc" in url else []
        return httpx.Response(200 if good else 401, json=body, request=httpx.Request(method, url))
    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    return seen


def test_bad_token_is_refused(calls):
    assert client.get("/api/briefs", headers={"Authorization": "Bearer bad"}).status_code == 401


def test_every_database_call_uses_the_users_own_token(calls):
    me = {"Authorization": "Bearer good"}
    a = client.post("/api/analyze", json={"text": "I need a website"}, headers=me).json()
    assert client.post("/api/briefs", json=a, headers=me).json() == {"id": ID}
    assert client.get("/api/logs", headers=me).json() == {"admin": False, "rows": []}
    assert all(c[2]["headers"]["Authorization"] == "Bearer good" and c[2]["headers"]["apikey"] == "anon" for c in calls)
    log = next(c for c in calls if c[1].endswith("activity_logs") and c[0] == "POST")
    assert log[2]["json"] == {"user_id": ID, "action": "analysis", "status": "basic"}
