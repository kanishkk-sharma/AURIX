import pytest
from fastapi.testclient import TestClient

from app.ai.provider import Reply
from app.main import app, get_provider
from app.tools import registry


@pytest.fixture(autouse=True)
def temp_data(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "DATA", tmp_path)


@pytest.fixture
def client():
    with TestClient(app, base_url="http://localhost") as c:
        yield c
    app.dependency_overrides.clear()


def test_rejects_unapproved():
    assert "Failed" in registry.execute("run_shell", "{}")
    assert "Failed" in registry.execute("open_app", '{"name": "cmd"}')
    assert "Failed" in registry.execute("open_website", '{"url": "file:///c:/x"}')
    assert "Failed" in registry.execute("set_volume", '{"percent": 500}')


def test_tool_round_trip(client, monkeypatch):
    ran = []
    monkeypatch.setattr(registry, "execute", lambda n, a: ran.append(n) or "ok")
    call = {"id": "1", "function": {"name": "system_status", "arguments": "{}"}}

    class Fake:
        replies = [Reply("", "f", 2, [call]), Reply("done", "f", 3)]

        async def complete(self, messages, tools=None):
            return self.replies.pop(0)

    fake = Fake()
    app.dependency_overrides[get_provider] = lambda: fake
    body = client.post("/chat", json={"message": "status"}).json()
    assert (body["reply"], body["total_tokens"], ran) == ("done", 5, ["system_status"])


def test_emergency_stop_and_origin(client):
    assert client.post("/automation/stop").json() == {"automation": False}
    assert app.state.automation is False
    blocked = client.post("/automation/stop", headers={"origin": "https://evil.example"})
    assert blocked.status_code == 403


def test_action_waits_for_confirmation(client, monkeypatch):
    ran = []
    monkeypatch.setattr(registry, "execute", lambda n, a: ran.append(n) or "ok")
    call = {"id": "1", "function": {"name": "open_app", "arguments": '{"name": "notepad"}'}}

    class Fake:
        async def complete(self, messages, tools=None):
            return Reply("", "f", 1, [call])

    app.dependency_overrides[get_provider] = Fake
    for approve in (False, True):
        body = client.post("/chat", json={"message": "open notepad"}).json()
        assert body["pending"] == "open app notepad"
        answer = {"session_id": body["session_id"], "approve": approve}
        assert ran == []
        assert client.post("/confirm", json=answer).status_code == 200
        assert client.post("/confirm", json=answer).status_code == 404
    assert ran == ["open_app"]
