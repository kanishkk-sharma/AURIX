"""Endpoints for the dashboard panels. The origin check in main.py covers them."""
import asyncio
import io
import threading

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..tools import registry

router = APIRouter()
_lock = threading.Lock()
_transcriber = None


class MemoryEdit(BaseModel):
    id: int | None = None
    text: str = Field("", max_length=300)
    delete: bool = False


class Toggle(BaseModel):
    name: str = Field("", max_length=40)
    enabled: bool


@router.get("/history")
def history():
    return [{"time": t, "role": r, "text": c} for t, r, c in registry.memory().recent()]


@router.post("/history/clear")
def clear_history(request: Request):
    registry.memory().clear_history()
    request.app.state.sessions.clear()
    return {"ok": True}


@router.get("/memories")
def memories():
    store = registry.memory()
    return {"enabled": store.enabled, "items": [{"id": i, "text": t} for i, t in store.all()]}


@router.post("/memories")
def edit_memory(body: MemoryEdit):
    store = registry.memory()
    try:
        if body.delete and body.id is not None:
            store.delete(body.id)
        elif not body.text.strip():
            raise ValueError("Write something first")
        elif body.id is None:
            store.add(body.text)
        else:
            store.update(body.id, body.text)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return memories()


@router.post("/memories/enabled")
def memory_switch(body: Toggle):
    registry.memory().set_enabled(body.enabled)
    return memories()


@router.get("/activity")
def activity():
    path = registry.DATA / "actions.log"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return lines[::-1][:100]


@router.get("/permissions")
def permissions():
    off = registry.disabled()
    return [{"name": n, "enabled": n not in off} for n in registry.TOOLS]


@router.post("/permissions")
def set_permission(body: Toggle):
    if body.name not in registry.TOOLS:
        raise HTTPException(400, "Unknown action")
    off = registry.disabled()
    off.discard(body.name) if body.enabled else off.add(body.name)
    registry.memory().set_setting("disabled_tools", ",".join(sorted(off)))
    return permissions()


def _transcribe(data: bytes) -> str:
    global _transcriber
    from faster_whisper.audio import decode_audio

    from ..voice.audio import Transcriber
    from ..voice.config import VoiceSettings

    with _lock:  # one model, one recording at a time
        _transcriber = _transcriber or Transcriber(VoiceSettings())
        return _transcriber(decode_audio(io.BytesIO(data), sampling_rate=16000))


@router.post("/voice/transcribe")
async def transcribe(request: Request):
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 5_000_000:
            raise HTTPException(413, "Recording is too long")
    try:
        return {"text": await asyncio.to_thread(_transcribe, bytes(data))}
    except Exception as exc:
        raise HTTPException(400, "Could not transcribe that recording") from exc
