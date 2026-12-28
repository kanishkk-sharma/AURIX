import re

def clean_for_speech(text: str) -> str:
    text = text.split("\nSources:")[0]
    text = re.sub(r"```.*?```", " (code shown on screen) ", text, flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "a link", text)
    text = re.sub(r"[*_`#>]", "", text)
    return " ".join(text.split())

def pick_voice(text: str, default: str, hindi: str = "hi-IN-SwaraNeural") -> str:
    return hindi if re.search(r"[\u0900-\u097F]", text) else default

class Endpointer:
    """Energy-based end-of-speech detection over 30 ms blocks."""
    def __init__(self, silence_blocks=33, calibrate=10, floor=0.01, ceiling=0.05):
        self.silence_blocks, self.calibrate = silence_blocks, calibrate
        self.floor, self.ceiling = floor, ceiling
        self.noise, self.loud, self.quiet, self.started = [], 0, 0, False

    def feed(self, level: float) -> str:
        if len(self.noise) < self.calibrate:
            self.noise.append(level)
            return "wait"
        threshold = min(self.ceiling, max(self.floor, 3 * sum(self.noise) / len(self.noise)))
        if not self.started:
            self.loud = self.loud + 1 if level > threshold else 0
            self.started = self.loud >= 3
            return "speech" if self.started else "wait"
        self.quiet = 0 if level > threshold else self.quiet + 1
        return "done" if self.quiet >= self.silence_blocks else "speech"
