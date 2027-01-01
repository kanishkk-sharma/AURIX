"""Wake phrase matching, testable without audio hardware."""
import re

# Includes the spellings Whisper tends to produce for the name.
NAME = r"(?:[dt]h?r[aeiy]{1,2}v[aei]{1,2}(?:ck|kh|k|c)|(?:द्र|ड्र|ट्र)\S*(?:क|ख))"
WAKE = re.compile(
    rf"^\s*(?:(?:hey|hi|okay|ok|हे|हाय|हाई)\W+)?{NAME}(?![a-z])|^\s*(?:i am|i'm|i’m) home\b",
    re.IGNORECASE,
)


def match_wake(text: str) -> str | None:
    """Words after the wake phrase ('' if none), or None if not woken."""
    m = WAKE.search(text)
    return None if m is None else text[m.end():].strip(" ,.!?।")
