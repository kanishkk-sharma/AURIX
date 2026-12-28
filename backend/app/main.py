from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Literal
from .security import prefs
from .security.status import system_status
from .agents.planner import PROMPT, validate
from .ai.base import ProviderError
from .ai.factory import build_provider
from .config import Settings
from .core.conversation import ConversationManager
from .memory.store import MemoryStore

settings = Settings()
manager = ConversationManager(
    build_provider(settings),
    store=MemoryStore(Path(__file__).resolve().parents[2] / "data" / "aurix.db"))
app = FastAPI(title="AURIX", version="1.0.0-rc1")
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
            "provider": settings.ai_provider}

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    sid, reply = await manager.chat(req.message, req.session_id)
    return ChatResponse(session_id=sid, reply=reply)

class Memory(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

@app.get("/memories")
def list_memories():
    return manager.store.all()

@app.post("/memories", status_code=201)
def add_memory(m: Memory):
    return {"id": manager.store.add(m.text), "text": m.text}

@app.put("/memories/{mid}")
def edit_memory(mid: int, m: Memory):
    if not manager.store.update(mid, m.text):
        raise HTTPException(404, "Not found")
    manager.sessions.clear()
    return {"id": mid, "text": m.text}

@app.delete("/memories/{mid}", status_code=204)
def delete_memory(mid: int):
    if not manager.store.delete(mid):
        raise HTTPException(404, "Not found")
    manager.sessions.clear()

@app.get("/history")
def history():
    return manager.store.history()

@app.delete("/history", status_code=204)
def clear_history():
    manager.store.clear_history()
    manager.sessions.clear()

class Goal(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

@app.post("/agent/plan")
async def agent_plan(goal: Goal):
    raw = await manager.provider.generate(PROMPT, [{"role": "user", "content": goal.text}])
    try:
        return {"steps": validate(raw)}
    except ValueError as e:
        raise HTTPException(422, str(e))

@app.post("/agent/ask")
async def agent_ask(goal: Goal):
    system = "Complete this task in plain text. You have no tools."
    return {"text": await manager.provider.generate(system, [{"role": "user", "content": goal.text}])}

class Preferences(BaseModel):
    voice: str = Field(pattern=r"^[a-z]{2}-[A-Z]{2}-\w+Neural$")
    speed: int = Field(ge=-50, le=100)
    volume: int = Field(ge=-100, le=0)
    language: Literal["", "en", "hi"]
    allowed: list[Literal[tuple(prefs.ACTIONS)]]
    remote: bool = False

@app.get("/settings")
def get_settings():
    return prefs.load()

@app.put("/settings")
def put_settings(p: Preferences):
    prefs.save(p.model_dump())
    return p

@app.get("/status")
def status():
    return {**system_status(), "provider": settings.ai_provider, "version": app.version}
