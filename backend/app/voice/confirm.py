"""Keyboard approval for an action. Voice alone can never approve."""
import time

import httpx

from . import audio


async def confirm(client, session_id: str, s) -> None:
    audio.flush_keys()
    print("[CONFIRM] press Y to run, N to cancel (cancels in 15 s)")
    end = time.monotonic() + 15
    answer = None
    while answer is None and time.monotonic() < end:
        answer = audio.key()
        time.sleep(0.05)
    try:
        r = await client.post("/confirm", json={"session_id": session_id,
                                                "approve": answer in ("y", "Y")})
        r.raise_for_status()
        result = r.json()["result"]
    except httpx.HTTPError as exc:
        print(f"Could not confirm: {exc}")
        return
    print(f"DRAEVIK: {result}")
    await audio.speak(result.split(" to ")[0] if "Screenshot" in result else result, s)
