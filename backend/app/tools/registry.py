"""The only actions DRAEVIK can perform. No shell, no arbitrary commands."""
import json
import logging
import os
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError

log = logging.getLogger(__name__)
DATA = Path(__file__).resolve().parents[3] / "data"
APPS = {"notepad": "notepad", "calculator": "calc", "paint": "mspaint",
        "file_explorer": "explorer", "chrome": "chrome", "edge": "msedge"}


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(Args):
    pass


class AppArgs(Args):
    name: Literal["notepad", "calculator", "paint", "file_explorer", "chrome", "edge"]


class UrlArgs(Args):
    url: str = Field(max_length=2000, description="Full https URL")


class VolumeArgs(Args):
    percent: int = Field(ge=0, le=100)


def open_app(a: AppArgs) -> str:
    os.startfile(APPS[a.name])
    return f"Opened {a.name}"


def open_website(a: UrlArgs) -> str:
    u = urlsplit(a.url)
    if u.scheme != "https" or not u.hostname or u.username:
        raise ValueError("Only plain https URLs are allowed")
    webbrowser.open(a.url)
    return f"Opened {u.hostname}"


def set_volume(a: VolumeArgs) -> str:
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()  # this runs in a worker thread
    AudioUtilities.GetSpeakers().EndpointVolume.SetMasterVolumeLevelScalar(a.percent / 100, None)
    return f"Volume set to {a.percent}%"


def take_screenshot(_: NoArgs) -> str:
    from PIL import ImageGrab

    folder = DATA / "screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{datetime.now():%Y%m%d-%H%M%S}.png"
    ImageGrab.grab(all_screens=True).save(path)
    return f"Screenshot saved to {path}"


def system_status(_: NoArgs) -> str:
    from ..system import system_snapshot

    s = system_snapshot()
    gb = 1024**3
    return f"CPU {s.cpu_percent:.0f}%, RAM {s.used_bytes / gb:.1f} of {s.total_bytes / gb:.1f} GB used"


TOOLS = {
    "open_app": (AppArgs, open_app, "Open an approved application"),
    "open_website": (UrlArgs, open_website, "Open a website in the default browser"),
    "set_volume": (VolumeArgs, set_volume, "Set the master volume"),
    "take_screenshot": (NoArgs, take_screenshot, "Save a screenshot on this computer"),
    "system_status": (NoArgs, system_status, "Current CPU and RAM usage"),
}
SCHEMAS = [
    {"type": "function", "function": {"name": n, "description": d,
                                      "parameters": m.model_json_schema()}}
    for n, (m, _, d) in TOOLS.items()
]


def execute(name: str, raw_args: str) -> str:
    """Validate and run one tool call. Always returns a text result."""
    if name not in TOOLS:
        result = f"Failed: unknown tool {name}"
    else:
        model, func, _ = TOOLS[name]
        try:
            result = func(model(**json.loads(raw_args or "{}")))
        except (ValidationError, ValueError, TypeError) as exc:
            result = f"Failed: invalid request ({exc})"
        except Exception:
            log.exception("Tool %s failed", name)
            result = f"Failed: {name} could not run on this computer"
    log.info("action %s %s -> %s", name, raw_args, result)
    DATA.mkdir(exist_ok=True)
    with open(DATA / "actions.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {name} {raw_args!r} {result!r}\n")
    return result


def needs_confirmation(name: str, raw_args: str) -> bool:
    """True for a valid request that would change something."""
    if name not in TOOLS or name == "system_status":
        return False
    try:
        TOOLS[name][0](**json.loads(raw_args or "{}"))
    except (ValidationError, ValueError, TypeError):
        return False  # execute() will report the failure
    return True


def describe(name: str, raw_args: str) -> str:
    values = " ".join(str(v) for v in json.loads(raw_args or "{}").values())
    return f"{name.replace('_', ' ')} {values}".strip()
