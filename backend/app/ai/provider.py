import asyncio
import logging
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from ..config import Settings

log = logging.getLogger(__name__)
Message = dict[str, str]


class ProviderError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class Reply:
    text: str
    model: str
    total_tokens: int
    tool_calls: list = field(default_factory=list)


class AIProvider(Protocol):
    async def complete(self, messages: list, tools: list | None = None) -> Reply: ...


class OpenAICompatibleProvider:
    """Chat Completions over HTTP (OpenAI and compatible servers)."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client

    async def complete(self, messages: list, tools: list | None = None) -> Reply:
        s = self.settings
        key = s.openai_api_key.get_secret_value()
        if not key or not s.openai_model:
            raise ProviderError("Set OPENAI_API_KEY and OPENAI_MODEL in backend/.env", 503)

        url = f"{s.openai_base_url.rstrip('/')}/chat/completions"
        payload = {"model": s.openai_model, "messages": messages}
        if tools:
            payload["tools"] = tools
            # Some models reject function tools on this endpoint while reasoning.
            if s.tool_reasoning_effort:
                payload["reasoning_effort"] = s.tool_reasoning_effort
        for attempt in range(s.max_retries + 1):
            last = attempt == s.max_retries
            try:
                r = await self.client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}"},
                    json=payload,
                    timeout=s.request_timeout,
                )
            except httpx.HTTPError as exc:
                if last:
                    raise ProviderError("Could not reach the AI provider") from exc
            else:
                if r.status_code == 200:
                    return self._parse(r)
                retryable = r.status_code == 429 or r.status_code >= 500
                if last or not retryable:
                    log.warning("Provider returned HTTP %s", r.status_code)
                    raise ProviderError(
                        f"AI provider returned HTTP {r.status_code}",
                        429 if r.status_code == 429 else 502,
                    )
            await asyncio.sleep(2**attempt)
        raise AssertionError("unreachable")

    def _parse(self, r: httpx.Response) -> Reply:
        try:
            data = r.json()
            message = data["choices"][0]["message"]
            calls = message.get("tool_calls") or []
            text = message.get("content") or ""
            if not isinstance(text, str) or not (text or calls):
                raise ValueError("empty reply")
            model = data.get("model", self.settings.openai_model)
            tokens = (data.get("usage") or {}).get("total_tokens", 0)
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError("Unexpected response from the AI provider") from exc
        log.info("model=%s total_tokens=%s", model, tokens)
        return Reply(text, model, tokens, calls)
