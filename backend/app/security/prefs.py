"""Settings and action permissions, shared by the server and the voice client."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[3] / "data" / "settings.json"
ACTIONS = ["app", "site", "search", "find", "folder", "volume", "screenshot", "command", "save_note"]
DEFAULTS = {"voice": "en-IN-NeerjaNeural", "speed": 0, "volume": 0, "language": "",
            "allowed": ACTIONS, "remote": False}

def load(path: Path = PATH) -> dict:
    if not path.exists():
        return dict(DEFAULTS)
    try:
        return {**DEFAULTS, **json.loads(path.read_text(encoding="utf-8"))}
    except (ValueError, TypeError, OSError):
        return {**DEFAULTS, "allowed": []}  # unreadable file: allow nothing

def save(data: dict, path: Path = PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

def allowed(action: str, path: Path = PATH) -> bool:
    return action in load(path)["allowed"]
