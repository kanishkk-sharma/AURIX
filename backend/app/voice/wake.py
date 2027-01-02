"""Hands-free mode: sleep until called, converse, go back to sleep."""
import asyncio
import sys
import time
import winsound
from typing import Literal

import httpx
import numpy as np
from faster_whisper import WhisperModel

from . import audio
from .config import VoiceSettings
from .confirm import confirm
from .logic import Endpointer, is_exit
from .wake_logic import match_wake


class WakeSettings(VoiceSettings):
    wake_engine: Literal["whisper", "openwakeword"] = "whisper"
    wake_model: str = "small"
    oww_model: str = "hey_jarvis"  # or a path to your own .onnx
    oww_threshold: float = 0.5
    idle_seconds: int = 8
    mic: int | None = None


class Control(Exception):
    """'q' or 'm' pressed while the microphone was open."""


def check_keys() -> None:
    k = audio.key()
    if k in ("q", "m"):
        raise Control(k)


def listen(s, threshold: float, wait_seconds: int | None):
    """One utterance, or None if nobody speaks within wait_seconds."""
    end = Endpointer(threshold, silence_ms=s.silence_ms)
    deadline = wait_seconds and time.monotonic() + wait_seconds
    with audio._mic(s.mic) as stream:
        while not end.feed(*audio._read(stream)):
            check_keys()
            if deadline and not end.started and time.monotonic() > deadline:
                return None
    return np.concatenate(end.frames)


class WhisperWake:
    def __init__(self, s):
        self.s = s
        self.model = WhisperModel(s.wake_model, device="cpu", compute_type="int8")

    def wait(self, threshold):
        """Blocks until woken. Returns audio that also holds a request, else None."""
        while True:
            sound = listen(self.s, threshold, None)
            segments, _ = self.model.transcribe(
                sound, language="en", hotwords="DRAEVIK", vad_filter=True
            )
            rest = match_wake(" ".join(x.text.strip() for x in segments))
            if rest is not None:
                return sound if rest else None


class OpenWakeWord:
    def __init__(self, s):
        from openwakeword.model import Model
        from openwakeword.utils import download_models

        download_models()
        self.s = s
        self.model = Model(wakeword_models=[s.oww_model], inference_framework="onnx")

    def wait(self, threshold):
        self.model.reset()
        with audio.sd.InputStream(samplerate=16000, channels=1, dtype="int16",
                                  blocksize=1280, device=self.s.mic) as stream:
            while True:
                check_keys()
                frame = stream.read(1280)[0][:, 0]
                if max(self.model.predict(frame).values()) >= self.s.oww_threshold:
                    return None


async def converse(s, client, transcribe, threshold, sound, session):
    """Chat until silence or an exit phrase. Returns the session id."""
    while True:
        if sound is None:
            print("[LISTENING]")
            sound = listen(s, threshold, s.idle_seconds)
            if sound is None:
                return session
        print("[THINKING]")
        text = transcribe(sound)
        sound = None
        if not text:
            continue
        print(f"You: {text}")
        if is_exit(text):
            return session
        try:
            r = await client.post("/chat", json={"message": text[:8000], "session_id": session})
            r.raise_for_status()
            data = r.json()
        except httpx.HTTPError as exc:
            print(f"Server error: {exc}. Is the DRAEVIK server running?")
            return session
        session = data["session_id"]
        print(f"DRAEVIK: {data['reply']}")
        for url in data.get("sources", []):
            print(f"  source: {url}")
        try:
            await audio.speak(data["reply"], s)
        except Exception as exc:
            print(f"Could not speak the reply: {exc}")
        if data.get("pending"):
            await confirm(client, session, s)


def muted() -> bool:
    """Microphone stays closed until 'm' (True = quit)."""
    print("[MUTED] microphone closed. m = unmute, q = quit")
    while True:
        k = audio.key()
        if k in ("m", "q"):
            return k == "q"
        time.sleep(0.05)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    s = WakeSettings()
    print("Loading speech models...")
    transcribe = audio.Transcriber(s)
    wake = WhisperWake(s) if s.wake_engine == "whisper" else OpenWakeWord(s)
    print("Measuring room noise, stay quiet...")
    threshold = audio.calibrate(s.mic)
    session = None
    async with httpx.AsyncClient(base_url=s.server, timeout=120) as client:
        while True:
            try:
                print("[SLEEPING] waiting for the wake phrase. m = mute, q = quit")
                sound = wake.wait(threshold)
                winsound.Beep(880, 150)
                session = await converse(s, client, transcribe, threshold, sound, session)
            except Control as c:
                if str(c) == "q" or muted():
                    return


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
