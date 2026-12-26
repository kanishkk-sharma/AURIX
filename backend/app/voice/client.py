import argparse, asyncio, msvcrt, time
import edge_tts, httpx, miniaudio
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from .speech_utils import Endpointer, clean_for_speech, pick_voice

RATE, BLOCK = 16000, 480

def key() -> str:
    return msvcrt.getwch().lower() if msvcrt.kbhit() else ""

def record(continuous: bool):
    """Return (audio or None, command key). The mic is open only inside this function."""
    blocks, end = [], Endpointer()
    print("[MIC ON] " + ("listening (C = stop, Q = quit)" if continuous else "Space = send"))
    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK) as mic:
        began = time.monotonic()
        while time.monotonic() - began < 30 or (continuous and not end.started):
            data = mic.read(BLOCK)[0][:, 0].copy()
            blocks.append(data)
            k = key()
            if k in ("c", "q") and continuous:
                return None, k
            if not continuous:
                if k == " ":
                    break
                continue
            state = end.feed(float(np.sqrt(np.mean(data ** 2))))
            if state == "done":
                break
            if state == "wait":
                blocks = blocks[-20:]  # short pre-roll only
    print("[MIC OFF]")
    return np.concatenate(blocks), ""

async def synthesize(text, args) -> bytes:
    tts = edge_tts.Communicate(text, pick_voice(text, args.voice),
                               rate=f"{args.speed:+d}%", volume=f"{args.volume:+d}%")
    return b"".join([c["data"] async for c in tts.stream() if c["type"] == "audio"])

def speak(text, args):
    mp3 = asyncio.run(asyncio.wait_for(synthesize(text, args), 30))
    pcm = miniaudio.decode(mp3, nchannels=1, sample_rate=24000)
    sd.play(np.array(pcm.samples, dtype=np.int16), 24000)
    print("(Space = interrupt)")
    while sd.get_stream().active:
        if key() == " ":
            sd.stop()
            break
        time.sleep(0.05)

def main():
    p = argparse.ArgumentParser(description="AURIX voice client")
    p.add_argument("--voice", default="en-IN-NeerjaNeural")
    p.add_argument("--speed", type=int, default=0, help="percent, e.g. 15 or -10")
    p.add_argument("--volume", type=int, default=0, help="percent, -100 to 0 lowers it")
    p.add_argument("--language", choices=["en", "hi"], help="default: auto-detect")
    p.add_argument("--model", default="small")
    p.add_argument("--url", default="http://127.0.0.1:8000")
    args = p.parse_args()

    print("Loading speech model (first run downloads it)...")
    whisper = WhisperModel(args.model, device="cpu", compute_type="int8")
    session, continuous = None, False
    with httpx.Client(base_url=args.url, timeout=60) as http:
        while True:
            if not continuous:
                print("\nSpace = talk | C = continuous | Q = quit")
                while (k := key()) not in (" ", "c", "q"):
                    time.sleep(0.05)
                if k == "q":
                    return
                continuous = k == "c"
            try:
                audio, command = record(continuous)
                if command == "q":
                    return
                if command == "c":
                    continuous = False
                    continue
                segments, _ = whisper.transcribe(audio, language=args.language, vad_filter=True)
                text = " ".join(s.text.strip() for s in segments).strip()
                if not text:
                    print("I didn't catch that.")
                    continue
                print("You:", text)
                r = http.post("/chat", json={"message": text[:4000], "session_id": session})
                if r.is_error:
                    print("Error:", r.json().get("detail", r.status_code))
                    continuous = False
                    continue
                session, reply = r.json()["session_id"], r.json()["reply"]
                print("AURIX:", reply)
                speak(clean_for_speech(reply), args)
            except Exception as e:  # keep the client alive and report the cause
                print(f"Problem: {type(e).__name__}: {e}")
                continuous = False

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
