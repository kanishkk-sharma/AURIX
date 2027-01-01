
import argparse
import asyncio
import ctypes
import msvcrt
import re
import time
import winsound

import edge_tts
import httpx
import miniaudio
import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly
from faster_whisper import WhisperModel

from ..security import prefs
from ..agents.executor import run_plan
from ..tools.actions import DATA, execute, handle
from .wake import load_detector
from .speech_utils import Endpointer, clean_for_speech, pick_voice


# Audio configuration
RATE = 16000
CAPTURE_RATE = 48000
INPUT_DEVICE = 9

# 30 ms at 48 kHz = 1440 samples
# After downsampling: 480 samples at 16 kHz
BLOCK = 1440

# 80 ms at 48 kHz = 3840 samples
# After downsampling: 1280 samples at 16 kHz
WAKE_BLOCK = 3840


def key() -> str:
    return msvcrt.getwch().lower() if msvcrt.kbhit() else ""


def standby(detector, phrase) -> str:
    """Wait locally for the wake phrase. Audio is neither stored nor sent."""
    detector.reset()

    print(f"\n[STANDBY, MIC ON] say '{phrase}' | M = mute | Q = quit")

    with sd.InputStream(
        device=INPUT_DEVICE,
        samplerate=CAPTURE_RATE,
        channels=2,
        dtype="float32",
        blocksize=WAKE_BLOCK
    ) as mic:

        while True:
            raw = mic.read(WAKE_BLOCK)[0][:, 0]

            # Convert 48 kHz audio to 16 kHz
            frame = resample_poly(raw, 1, 3)

            # Convert float32 audio to int16 for OpenWakeWord
            frame = np.clip(
                frame * 32768,
                -32768,
                32767
            ).astype(np.int16)

            if detector.feed(frame):
                return "wake"

            k = key()

            if k in ("m", "q"):
                return k


def record(continuous: bool, wait_limit: float = 0):
    """Return (audio or None, command key). The mic is open only inside this function."""

    blocks, end = [], Endpointer()

    print(
        "[MIC ON] " +
        ("listening (C = stop, Q = quit)" if continuous else "Space = send")
    )

    with sd.InputStream(
        device=INPUT_DEVICE,
        samplerate=CAPTURE_RATE,
        channels=2,
        dtype="float32",
        blocksize=BLOCK
    ) as mic:

        began = time.monotonic()

        while time.monotonic() - began < 30 or (
            continuous and not end.started
        ):

            raw = mic.read(BLOCK)[0][:, 0]

            # Convert 48 kHz audio to 16 kHz
            data = resample_poly(raw, 1, 3).astype(np.float32)

            blocks.append(data)

            k = key()

            if k in ("c", "q") and continuous:
                return None, k

            if not continuous:
                if k == " ":
                    break
                continue

            state = end.feed(
                float(np.sqrt(np.mean(data ** 2)))
            )

            if state == "done":
                break

            if (
                state == "wait"
                and wait_limit
                and time.monotonic() - began > wait_limit
            ):
                return None, "timeout"

            if state == "wait":
                blocks = blocks[-20:]

    print("[MIC OFF]")

    return np.concatenate(blocks), ""


async def synthesize(text, args) -> bytes:
    tts = edge_tts.Communicate(
        text,
        pick_voice(text, args.voice),
        rate=f"{args.speed:+d}%",
        volume=f"{args.volume:+d}%"
    )

    return b"".join([
        c["data"]
        async for c in tts.stream()
        if c["type"] == "audio"
    ])


def speak(text, args):
    mp3 = asyncio.run(
        asyncio.wait_for(synthesize(text, args), 30)
    )

    pcm = miniaudio.decode(
        mp3,
        nchannels=1,
        sample_rate=24000
    )

    sd.play(
        np.array(pcm.samples, dtype=np.int16),
        24000
    )

    print("(Space = interrupt)")

    while sd.get_stream().active:
        if key() == " ":
            sd.stop()
            break

        time.sleep(0.05)


def stop_pressed() -> bool:
    """Ctrl+Alt+X, detected even when another window has focus."""

    return all(
        ctypes.windll.user32.GetAsyncKeyState(k) & 0x8000
        for k in (0x11, 0x12, 0x58)
    )


def agent(goal, http) -> str:

    def post(path, text):
        r = http.post(
            path,
            json={"text": text[:1000]}
        )

        r.raise_for_status()

        return r.json()

    def report(line):
        print(line)

        DATA.mkdir(exist_ok=True)

        with (DATA / "actions.log").open(
            "a",
            encoding="utf-8"
        ) as f:

            if line.startswith("Step"):
                f.write(
                    f"{time.ctime()} agent {line}\n"
                )

    steps = post("/agent/plan", goal)["steps"]

    if not steps:
        return "I can't do that with my approved tools."

    print("Plan:")

    for n, s in enumerate(steps, 1):
        print(f"  {n}. {s['tool']} {s['arg']}")

    if not confirm(
        "Run this plan? Hold Ctrl+Alt+X to stop between steps."
    ):
        return "Cancelled."

    return run_plan(
        steps,
        execute,
        lambda t: post("/agent/ask", t)["text"],
        stop_pressed,
        report
    )


def confirm(question: str) -> bool:

    print(
        question,
        "Press Y to confirm, any other key to cancel."
    )

    while key():
        pass

    end = time.monotonic() + 30

    while time.monotonic() < end:

        if k := key():
            return k == "y"

        time.sleep(0.05)

    return False


def main():

    p = argparse.ArgumentParser(
        description="AURIX voice client"
    )

    p.add_argument(
        "--voice",
        default="en-IN-NeerjaNeural"
    )

    p.add_argument(
        "--speed",
        type=int,
        default=0,
        help="percent, e.g. 15 or -10"
    )

    p.add_argument(
        "--volume",
        type=int,
        default=0,
        help="percent, -100 to 0 lowers it"
    )

    p.add_argument(
        "--language",
        choices=["en", "hi"],
        help="default: auto-detect"
    )

    p.add_argument(
        "--model",
        default="small"
    )

    p.add_argument(
        "--url",
        default="http://127.0.0.1:8000"
    )

    p.add_argument(
        "--wake-model",
        help="path to a .onnx wake word model"
    )

    p.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="higher = fewer false wakes"
    )

    saved = prefs.load()

    p.set_defaults(
        voice=saved["voice"],
        speed=saved["speed"],
        volume=saved["volume"],
        language=saved["language"] or None
    )

    args = p.parse_args()

    print("Loading speech model (first run downloads it)...")

    whisper = WhisperModel(
        args.model,
        device="cpu",
        compute_type="int8"
    )

    session, continuous, wake, detector = (
        None,
        False,
        False,
        None
    )

    with httpx.Client(
        base_url=args.url,
        timeout=150
    ) as http:

        while True:

            if not continuous and not wake:

                print(
                    "\nSpace = talk | C = continuous | W = wake word | Q = quit"
                )

                while (
                    k := key()
                ) not in (" ", "c", "w", "q"):

                    time.sleep(0.05)

                if k == "q":
                    return

                continuous = k == "c"
                wake = k == "w"

            try:

                if wake:

                    if detector is None:
                        detector, phrase = load_detector(
                            args.wake_model,
                            args.threshold
                        )

                    command = standby(
                        detector,
                        phrase
                    )

                    if command == "q":
                        return

                    if command == "m":
                        wake = False
                        print("Wake word off. Mic closed.")
                        continue

                    winsound.Beep(880, 150)

                    audio, command = record(
                        True,
                        wait_limit=6
                    )

                else:

                    audio, command = record(continuous)

                if command == "q":
                    return

                if command == "c":
                    continuous = wake = False
                    continue

                if command == "timeout":
                    print("Nothing heard.")
                    continue

                # AUDIO DIAGNOSTICS
                print("\n--- AUDIO DIAGNOSTICS ---")

                if audio is None or len(audio) == 0:
                    print("[ERROR] No audio was captured.")
                    print("------------------------\n")
                    continue

                duration = len(audio) / RATE
                rms = float(np.sqrt(np.mean(audio ** 2)))
                peak = float(np.max(np.abs(audio)))

                print(f"Samples: {len(audio)}")
                print(f"Duration: {duration:.2f} seconds")
                print(f"RMS: {rms:.5f}")
                print(f"Peak: {peak:.5f}")
                print("------------------------\n")

                segments, info = whisper.transcribe(
                    audio,
                    language="en",
                    task="transcribe",
                    beam_size=5,
                    condition_on_previous_text=False,
                    vad_filter=False
                )

                segments = list(segments)

                print(
                    f"[WHISPER] Language: {info.language} | "
                    f"Probability: {info.language_probability:.3f}"
                )

                for i, segment in enumerate(segments, start=1):
                    print(
                        f"[WHISPER SEGMENT {i}] "
                        f"{segment.text.strip()} | "
                        f"No-speech: {segment.no_speech_prob:.3f} | "
                        f"Log-prob: {segment.avg_logprob:.3f} | "
                        f"Compression: {segment.compression_ratio:.3f}"
                    )

                text = " ".join(
                    segment.text.strip()
                    for segment in segments
                ).strip()

                if not text:
                    print("[AURIX] I couldn't hear that clearly. Please repeat.")
                    continue

                print("You:", text)

                goal = re.fullmatch(
                    r"(?:agent|plan)[,:.]? (.+)",
                    text,
                    re.I
                )

                if done := (
                    agent(goal[1], http)
                    if goal
                    else handle(text, confirm)
                ):

                    print("[SPEAKING] AURIX:", done)

                    speak(done, args)

                    continue

                r = http.post(
                    "/chat",
                    json={
                        "message": text[:4000],
                        "session_id": session
                    }
                )

                if r.is_error:

                    print(
                        "Error:",
                        r.json().get(
                            "detail",
                            r.status_code
                        )
                    )

                    continuous = wake = False

                    continue

                session = r.json()["session_id"]
                reply = r.json()["reply"]

                print("[SPEAKING] AURIX:", reply)

                speak(
                    clean_for_speech(reply),
                    args
                )

            except Exception as e:

                print(
                    f"Problem: {type(e).__name__}: {e}"
                )

                continuous = wake = False


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        pass
