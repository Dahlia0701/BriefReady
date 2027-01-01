import pytest
from fastapi.testclient import TestClient

from backend.config import settings
from backend.main import app

client = TestClient(app)
TEXT = "I need a website with a contact form by 15 March. Call 98765 43210."


def login(name):
    done = client.post("/api/local-account", json={"create": True, "username": name, "email": f"{name}@mail.in", "password": "test-pass-1"})
    return {"Authorization": "Bearer " + done.json()["token"]}


def analysis(headers=None):
    return client.post("/api/analyze", json={"text": TEXT}, headers=headers or {}).json()


def test_guest_can_analyse_but_not_save():
    a = analysis()
    assert "[phone]" in a["sources"][0]["content"] and "98765" not in str(a)
    assert client.post("/api/briefs", json=a).status_code == 401
    assert client.get("/api/briefs").status_code == 401 and client.get("/api/logs").status_code == 401


def test_users_cannot_reach_each_others_briefs():
    asha, ravi, admin = login("asha"), login("ravi"), login("admin")
    a = analysis(asha)
    saved = client.post("/api/briefs", json=a, headers=asha).json()["id"]
    assert client.get(f"/api/briefs/{saved}", headers=asha).json()["items"] == a["items"]
    for other in (ravi, admin):
        assert client.get(f"/api/briefs/{saved}", headers=other).status_code == 404
        assert client.put(f"/api/briefs/{saved}", json=a, headers=other).status_code == 404
        assert client.delete(f"/api/briefs/{saved}", headers=other).status_code == 404
        assert client.get("/api/briefs", headers=other).json() == []
    assert client.delete(f"/api/briefs/{saved}", headers=asha).status_code == 200


def test_logs_have_no_client_text_and_admin_sees_all():
    asha, admin = login("asha"), login("admin")
    analysis(asha)
    mine = client.get("/api/logs", headers=asha).json()
    assert not mine["admin"] and [r["action"] for r in mine["rows"]] == ["analysis"]
    assert "contact" not in str(mine) and "website" not in str(mine)
    everyone = client.get("/api/logs", headers=admin).json()
    assert everyone["admin"] and everyone["rows"][0]["name"] == "asha"


def test_changed_quote_cannot_be_saved():
    asha, a = login("asha"), analysis()
    a["items"][0]["evidence"][0]["quote"] = "online shop"
    assert client.post("/api/briefs", json=a, headers=asha).status_code == 400


def test_confirmed_point_without_proof_cannot_be_saved():
    asha, a = login("asha"), analysis()
    a["items"][0]["evidence"] = []
    assert client.post("/api/briefs", json=a, headers=asha).status_code == 400
    a["items"][0]["added_by_user"] = True
    assert client.post("/api/briefs", json=a, headers=asha).status_code == 200


def test_reply_and_refresh():
    a = analysis()
    done = client.post("/api/reply", json={"analysis": a, "reply": "Budget is 20k"}).json()
    assert done["changes"][0]["label"] == "Budget"
    a["project_type"] = "app"
    assert any(i["key"] == "platform" for i in client.post("/api/refresh", json=a).json()["items"])


@pytest.mark.parametrize("body", [{"text": ""}, {"text": "hi"}, {"chat": [{"speaker": "A", "text": "hi"}]}, {"text": "x" * 12001}])
def test_bad_input_gives_a_clear_error(body):
    assert client.post("/api/analyze", json=body).status_code in (400, 422)


def test_chat_flow():
    chat = b"31/12/26, 10:31 - Meera: I need a website\n31/12/26, 10:32 - Ankit: ok"
    got = client.post("/api/import/whatsapp", files={"file": ("c.txt", chat)}).json()
    rows = [{"speaker": r["speaker"], "text": r["text"]} for r in got["rows"]]
    assert client.post("/api/analyze", json={"chat": rows, "clients": ["Meera"]}).json()["items"][0]["concept"] == "website"
    assert client.post("/api/import/whatsapp", files={"file": ("c.txt", b"nothing")}).status_code == 400


def test_local_sign_in_is_off_online():
    settings.local_mode = False
    assert client.post("/api/local-account", json={"create": True, "username": "admin", "email": "admin@mail.in", "password": "test-pass-1"}).status_code == 404


def test_config_never_sends_the_ai_key():
    settings.gemini_key = "top-secret"
    assert "top-secret" not in client.get("/api/config").text


def test_rate_limit():
    settings.rate_limit = 2
    codes = [client.post("/api/analyze", json={"text": TEXT}, headers={"x-forwarded-for": "9.9.9.9"}).status_code for _ in range(3)]
    settings.rate_limit = 1000
    assert codes == [200, 200, 429]


def test_username_and_password():
    def enter(create, username, password, email="asha.p@mail.in"):
        return client.post("/api/local-account", json={"create": create, "username": username, "email": email if create else "", "password": password})
    assert enter(True, "Asha_1", "correct-horse").json()["name"] == "asha_1"
    assert enter(True, "asha_1", "another-pass").status_code == 409
    assert enter(False, "ASHA_1", "correct-horse").status_code == 200
    assert enter(False, "Asha.P@mail.in", "correct-horse").json()["name"] == "asha_1"
    assert enter(True, "asha_2", "correct-horse").status_code == 409
    assert enter(True, "asha_3", "correct-horse", "not-an-email").status_code == 422
    assert enter(False, "asha_1", "wrong-horse").status_code == 401
    assert enter(False, "nobody", "correct-horse").status_code == 401
    assert enter(True, "a b", "correct-horse").status_code == 422 and enter(True, "ravi", "short").status_code == 422
    assert b"correct-horse" not in open(settings.local_db, "rb").read()


def test_history_belongs_to_the_account():
    asha = login("asha")
    saved = client.post("/api/briefs", json=analysis(asha), headers=asha).json()["id"]
    again = client.post("/api/local-account", json={"username": "asha", "password": "test-pass-1"}).json()["token"]
    rows = client.get("/api/briefs", headers={"Authorization": f"Bearer {again}"}).json()
    assert [r["id"] for r in rows] == [saved] and rows[0]["preview"].startswith("I need a website") and rows[0]["unclear"] >= 0


def test_automatic_saves_do_not_flood_the_log():
    asha, a = login("asha"), analysis()
    saved = client.post("/api/briefs", json=a, headers=asha).json()["id"]
    for _ in range(4):
        client.put(f"/api/briefs/{saved}", json=a, headers=asha)
    assert [r["action"] for r in client.get("/api/logs", headers=asha).json()["rows"]] == ["edit", "save"]
