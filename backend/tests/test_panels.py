from fastapi.testclient import TestClient

from app.main import app
from app.tools import registry


def test_memory_panel():
    with TestClient(app, base_url="http://localhost") as c:
        item = c.post("/memories", json={"text": "likes tea"}).json()["items"][0]
        assert c.post("/memories", json={"id": item["id"], "delete": True}).json()["items"] == []
        assert c.post("/memories", json={"text": "password abc"}).status_code == 400


def test_permission_blocks_action():
    with TestClient(app, base_url="http://localhost") as c:
        c.post("/permissions", json={"name": "open_app", "enabled": False})
        assert c.post("/permissions", json={"name": "shell", "enabled": True}).status_code == 400
    assert not registry.needs_confirmation("open_app", '{"name": "notepad"}')
    assert "turned off" in registry.execute("open_app", '{"name": "notepad"}')
