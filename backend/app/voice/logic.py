"""Pure functions and state, testable without audio hardware."""
import re
from collections import deque

VOICES = {
    ("en", "female"): "en-IN-NeerjaNeural",
    ("en", "male"): "en-IN-PrabhatNeural",
    ("hi", "female"): "hi-IN-SwaraNeural",
    ("hi", "male"): "hi-IN-MadhurNeural",
}
EXIT_PHRASES = {"stop listening", "goodbye", "bye", "बंद करो", "अलविदा"}


def pick_voice(text: str, gender: str) -> str:
    lang = "hi" if re.search(r"[\u0900-\u097F]", text) else "en"
    return VOICES[lang, gender]


def speakable(text: str) -> str:
    text = re.sub(r"```.*?```", " code omitted. ", text, flags=re.S)
    text = re.sub(r"[*_`#>]|[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", text)
    return " ".join(text.split())


def is_exit(text: str) -> bool:
    return text.lower().strip(" .!?।") in EXIT_PHRASES


class Endpointer:
    """Energy-based voice activity detection over fixed-size frames."""

    def __init__(self, threshold: float, frame_ms: int = 30, silence_ms: int = 900,
                 max_ms: int = 30000):
        self.threshold = threshold
        self.quiet_limit = silence_ms // frame_ms
        self.max_frames = max_ms // frame_ms
        self.pre = deque(maxlen=10)  # keeps the first syllable
        self.frames: list = []
        self.loud = self.quiet = 0
        self.started = False

    def feed(self, frame, level: float) -> bool:
        """Add a frame; True when the utterance has ended."""
        if not self.started:
            self.pre.append(frame)
            self.loud = self.loud + 1 if level >= self.threshold else 0
            if self.loud >= 3:
                self.started = True
                self.frames = list(self.pre)
            return False
        self.frames.append(frame)
        self.quiet = 0 if level >= self.threshold else self.quiet + 1
        return self.quiet >= self.quiet_limit or len(self.frames) >= self.max_frames
