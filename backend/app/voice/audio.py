"""Microphone, speech-to-text and text-to-speech (Windows console)."""
import io
import msvcrt
import time

import edge_tts
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

from .config import VoiceSettings
from .logic import Endpointer, pick_voice, speakable

RATE = 16000
FRAME = 480  # 30 ms


def key() -> str | None:
    return msvcrt.getwch() if msvcrt.kbhit() else None


def flush_keys() -> None:
    while key() is not None:
        pass


def _mic(device):
    return sd.InputStream(samplerate=RATE, channels=1, dtype="float32",
                          blocksize=FRAME, device=device)


def _read(stream):
    data = stream.read(FRAME)[0][:, 0].copy()
    return data, float(np.sqrt(np.mean(data**2)))


def calibrate(device) -> float:
    with _mic(device) as stream:
        levels = [_read(stream)[1] for _ in range(34)]
    return max(0.012, float(np.median(levels)) * 3)


def record_push_to_talk(device):
    flush_keys()
    frames = []
    with _mic(device) as stream:
        print("[MIC ON] speak, then press Enter")
        while key() != "\r" and len(frames) < 2000:
            frames.append(_read(stream)[0])
    print("[MIC OFF]")
    return np.concatenate(frames) if frames else None


def record_continuous(device, threshold: float, silence_ms: int):
    """Returns audio, or None if the user pressed q."""
    flush_keys()
    end = Endpointer(threshold, silence_ms=silence_ms)
    with _mic(device) as stream:
        print("[LISTENING] (q to quit)")
        while not end.feed(*_read(stream)):
            if key() == "q":
                return None
    return np.concatenate(end.frames)


class Transcriber:
    def __init__(self, s: VoiceSettings):
        self.language = None if s.language == "auto" else s.language
        self.model = WhisperModel(s.whisper_model, device="cpu", compute_type="int8")

    def __call__(self, audio) -> str:
        def run(language):
            return self.model.transcribe(audio, language=language, vad_filter=True, hotwords="DRAEVIK")

        segments, info = run(self.language)
        # Spoken Hindi is often detected as Urdu; only English and Hindi are wanted.
        if self.language is None and info.language not in ("en", "hi"):
            segments, info = run("hi")
        return " ".join(seg.text.strip() for seg in segments).strip()


async def speak(text: str, s: VoiceSettings) -> None:
    text = speakable(text)
    if not text:
        return
    tts = edge_tts.Communicate(text, pick_voice(text, s.gender),
                               rate=f"{s.rate:+d}%", volume=f"{s.volume:+d}%")
    mp3 = bytearray()
    async for chunk in tts.stream():
        if chunk["type"] == "audio":
            mp3.extend(chunk["data"])
    audio = decode_audio(io.BytesIO(bytes(mp3)), sampling_rate=24000)
    flush_keys()
    print("[SPEAKING] press any key to interrupt")
    sd.play(audio, 24000)
    end = time.monotonic() + len(audio) / 24000 + 0.2
    while time.monotonic() < end:
        if key() is not None:
            break
        time.sleep(0.03)
    sd.stop()
