from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from .ai.base import ProviderError
from .ai.openai_provider import OpenAIProvider
from .config import Settings
from .core.conversation import ConversationManager

settings = Settings()
manager = ConversationManager(
    OpenAIProvider(settings.openai_api_key.get_secret_value(), settings.openai_model))
app = FastAPI(title="AURIX", version="0.1.0")
# Local use only until authentication exists.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = Field(default=None, max_length=64)

class ChatResponse(BaseModel):
    session_id: str
    reply: str

@app.exception_handler(ProviderError)
async def provider_error(_: Request, e: ProviderError):
    return JSONResponse({"detail": str(e)}, status_code=e.status)

@app.get("/health")
async def health():
    return {"status": "ok", "version": app.version,
            "ai_configured": bool(settings.openai_api_key.get_secret_value())}

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    sid, reply = await manager.chat(req.message, req.session_id)
    return ChatResponse(session_id=sid, reply=reply)
