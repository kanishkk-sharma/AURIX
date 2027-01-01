from fastapi.testclient import TestClient
from app import main
from app.ai.base import ProviderError

from app.memory.store import MemoryStore

client = TestClient(main.app)
main.manager.store = MemoryStore(":memory:")

class Fake:
    async def generate(self, system, messages): return "hello"

class Down:
    async def generate(self, system, messages): raise ProviderError("down", 503)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_chat(monkeypatch):
    monkeypatch.setattr(main.manager, "provider", Fake())
    assert client.post("/chat", json={"message": "hi"}).json()["reply"] == "hello"

def test_errors(monkeypatch):
    monkeypatch.setattr(main.manager, "provider", Down())
    assert client.post("/chat", json={"message": "hi"}).status_code == 503
    assert client.post("/chat", json={"message": ""}).status_code == 422
