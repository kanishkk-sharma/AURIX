import argparse
import asyncio
import sys

import httpx

from . import audio
from .config import VoiceSettings
from .confirm import confirm
from .logic import is_exit


async def main() -> None:
    p = argparse.ArgumentParser(description="DRAEVIK voice client")
    p.add_argument("--continuous", action="store_true")
    p.add_argument("--gender", choices=["female", "male"])
    p.add_argument("--rate", type=int)
    p.add_argument("--language", choices=["auto", "en", "hi"])
    p.add_argument("--mic", type=int, help="device number")
    args = vars(p.parse_args())
    continuous, mic = args.pop("continuous"), args.pop("mic")
    s = VoiceSettings(**{k: v for k, v in args.items() if v is not None})

    sys.stdout.reconfigure(encoding="utf-8")
    print("Loading speech model (first run downloads it)...")
    transcribe = audio.Transcriber(s)
    if continuous:
        print("Measuring room noise, stay quiet...")
        threshold = audio.calibrate(mic)
    session = None

    async with httpx.AsyncClient(base_url=s.server, timeout=120) as client:
        while True:
            if continuous:
                sound = audio.record_continuous(mic, threshold, s.silence_ms)
                if sound is None:
                    return
            else:
                if input("\nPress Enter to talk (q + Enter quits) ").strip() == "q":
                    return
                sound = audio.record_push_to_talk(mic)
            text = transcribe(sound) if sound is not None else ""
            if not text:
                print("I didn't catch that.")
                continue
            print(f"You: {text}")
            if is_exit(text):
                return
            try:
                r = await client.post("/chat", json={"message": text[:8000], "session_id": session})
                r.raise_for_status()
                data = r.json()
            except httpx.HTTPError as exc:
                print(f"Server error: {exc}. Is the DRAEVIK server running?")
                continue
            session = data["session_id"]
            print(f"DRAEVIK: {data['reply']}")
            for url in data.get("sources", []):
                print(f"  source: {url}")
            try:
                await audio.speak(data["reply"], s)
            except Exception as exc:  # speech failure must not end the conversation
                print(f"Could not speak the reply: {exc}")
            if data.get("pending"):
                await confirm(client, session, s)


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
