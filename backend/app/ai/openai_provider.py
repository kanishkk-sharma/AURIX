import logging
import openai
from .base import ProviderError

log = logging.getLogger("aurix")

class OpenAIProvider:
    def __init__(self, api_key: str, model: str, timeout: float = 30):
        self._client = openai.AsyncOpenAI(api_key=api_key, timeout=timeout) if api_key else None
        self._model = model

    async def generate(self, system, messages):
        if self._client is None:
            raise ProviderError("OPENAI_API_KEY is not set in backend/.env", 503)
        try:
            r = await self._client.responses.create(
                model=self._model, instructions=system, input=messages, store=False)
        except openai.AuthenticationError:
            raise ProviderError("OpenAI rejected the API key.", 503)
        except openai.RateLimitError:
            raise ProviderError("OpenAI rate limit or no API credit.", 429)
        except openai.NotFoundError:
            raise ProviderError("Model not available. Check OPENAI_MODEL.", 503)
        except openai.APIError as e:
            log.warning("OpenAI error: %s", type(e).__name__)
            raise ProviderError("The AI service is unavailable. Try again.")
        if not r.output_text:
            raise ProviderError("The AI returned an empty reply.")
        return r.output_text
