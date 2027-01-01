import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai.provider import OpenAICompatibleProvider, ProviderError, Reply
from app.config import Settings
from app.main import app, get_provider


class Fake:
    def __init__(self):
        self.seen = []

    async def complete(self, messages, tools=None):
        self.seen.append(messages)
        return Reply("hello", "fake", 3)


@pytest.fixture
def client():
    with TestClient(app, base_url="http://localhost") as c:
        yield c
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_chat_keeps_context(client):
    fake = Fake()
    app.dependency_overrides[get_provider] = lambda: fake
    first = client.post("/chat", json={"message": "hi"}).json()
    client.post("/chat", json={"message": "again", "session_id": first["session_id"]})
    assert [m["role"] for m in fake.seen[1]] == ["system", "user", "assistant", "user"]


def test_rejects_empty_and_foreign_host(client):
    assert client.post("/chat", json={"message": ""}).status_code == 422
    assert client.get("/health", headers={"host": "evil.example"}).status_code == 400


def run(handler, **kw):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            s = Settings(_env_file=None, openai_api_key="k", openai_model="m", **kw)
            return await OpenAICompatibleProvider(s, c).complete([])

    return asyncio.run(go())


def test_provider_parses_reply():
    body = {"choices": [{"message": {"content": "yo"}}], "usage": {"total_tokens": 5}}
    assert run(lambda r: httpx.Response(200, json=body)).total_tokens == 5


@pytest.mark.parametrize("code,expected", [(401, 502), (429, 429)])
def test_provider_errors(code, expected):
    with pytest.raises(ProviderError) as e:
        run(lambda r: httpx.Response(code), max_retries=0)
    assert e.value.status_code == expected


def test_provider_bad_body():
    with pytest.raises(ProviderError):
        run(lambda r: httpx.Response(200, json={}))
