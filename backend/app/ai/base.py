from typing import Protocol

class ProviderError(Exception):
    """A safe, user-facing AI provider failure."""
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status

class LLMProvider(Protocol):
    async def generate(self, system: str, messages: list[dict[str, str]]) -> str: ...
