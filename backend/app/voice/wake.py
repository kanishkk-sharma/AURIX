from pathlib import Path

CUSTOM = "models/hey_aurix.onnx"

class WakeDetector:
    """Fires after `patience` consecutive 80 ms frames score above the threshold."""
    def __init__(self, model, threshold=0.5, patience=2):
        self.model, self.threshold, self.patience, self.hits = model, threshold, patience, 0

    def feed(self, frame) -> bool:
        score = max(self.model.predict(frame).values())
        self.hits = self.hits + 1 if score >= self.threshold else 0
        return self.hits >= self.patience

    def reset(self):
        self.hits = 0
        self.model.reset()

def load_detector(path=None, threshold=0.5):
    from openwakeword.model import Model
    from openwakeword.utils import download_models
    if path and not Path(path).is_file():
        raise FileNotFoundError(f"Wake model not found: {path}")
    name = path or (CUSTOM if Path(CUSTOM).is_file() else "hey_jarvis")
    download_models(["hey_jarvis"])  # also fetches the shared feature models
    phrase = "Hey Jarvis (test stand-in)" if name == "hey_jarvis" else Path(name).stem
    return WakeDetector(Model(wakeword_models=[name], inference_framework="onnx"), threshold), phrase
