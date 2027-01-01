"""The only server meant to be reachable from the phone. Token required."""
import base64, time
from functools import lru_cache
from io import BytesIO
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .ai.base import ProviderError
from .main import ChatRequest, ChatResponse, chat, manager, provider_error, settings
from .security.auth import token_ok
from .security.remote import Pending
from .tools.actions import DATA, execute

def require_token(authorization: str = Header("")):
    if not token_ok(authorization, settings.aurix_mobile_token.get_secret_value()):
        raise HTTPException(401, "Wrong or missing access token.")

app = FastAPI(title="AURIX mobile", docs_url=None, redoc_url=None, openapi_url=None,
              dependencies=[Depends(require_token)])
app.add_exception_handler(ProviderError, provider_error)

@app.get("/health")
async def health():
    return {"status": "ok"}

app.post("/chat", response_model=ChatResponse)(chat)

pending = Pending()

class Command(BaseModel):
    text: str = Field(min_length=1, max_length=200)

def audit(line: str):
    DATA.mkdir(exist_ok=True)
    with (DATA / "actions.log").open("a", encoding="utf-8") as f:
        f.write(f"{time.ctime()} remote {line}\n")

@app.post("/command")
def propose(command: Command):
    try:
        key, description = pending.propose(command.text)
    except (ValueError, PermissionError) as e:
        raise HTTPException(400, str(e))
    return {"id": key, "description": description}

@app.post("/command/{key}/confirm")
def confirm(key: str):
    try:
        name, arg = pending.take(key)
        result = execute(name, arg)
    except (ValueError, PermissionError) as e:
        raise HTTPException(400, str(e) or "Blocked.")
    except Exception as e:
        audit(f"failed {type(e).__name__}")
        raise HTTPException(500, "The laptop couldn't do that.")
    audit(f"ok {name} {arg!r}")
    return {"result": result}

class Audio(BaseModel):
    data: str = Field(min_length=1, max_length=8_000_000)

class Photo(BaseModel):
    data: str = Field(min_length=1, max_length=8_000_000)
    prompt: str = Field(min_length=1, max_length=1000)

@lru_cache
def whisper():
    from faster_whisper import WhisperModel
    return WhisperModel("small", device="cpu", compute_type="int8")

@app.post("/transcribe")
def transcribe(audio: Audio):
    try:
        segments, _ = whisper().transcribe(BytesIO(base64.b64decode(audio.data, validate=True)), vad_filter=True)
        return {"text": " ".join(s.text.strip() for s in segments).strip()}
    except Exception:
        raise HTTPException(400, "Couldn't transcribe that recording.")

@app.post("/vision")
async def vision(photo: Photo):
    return {"reply": await manager.provider.describe(photo.prompt, photo.data)}
