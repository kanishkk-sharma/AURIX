"""The only actions DRAEVIK can perform. No shell, no arbitrary commands."""
import json
import logging
import os
import re
import subprocess
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..memory.store import MemoryStore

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
    return f"Screenshot saved\n{path}"


def system_status(_: NoArgs) -> str:
    from ..system import system_snapshot

    s = system_snapshot()
    gb = 1024**3
    return f"CPU {s.cpu_percent:.0f}%, RAM {s.used_bytes / gb:.1f} of {s.total_bytes / gb:.1f} GB used"


CLOSABLE = {"notepad": "notepad.exe", "calculator": "CalculatorApp.exe",
            "paint": "mspaint.exe", "chrome": "chrome.exe", "edge": "msedge.exe"}
SCRIPTS = Path(__file__).resolve().parents[3] / "approved_scripts"
RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10))}


class CloseArgs(Args):
    name: Literal["notepad", "calculator", "paint", "chrome", "edge"]


class FindArgs(Args):
    text: str = Field(min_length=2, max_length=60, description="Part of the file name")


class FolderArgs(Args):
    parent: Literal["documents", "downloads"]
    name: str = Field(min_length=1, max_length=60)


class ScriptArgs(Args):
    name: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$", description="Script name without extension")


def roots() -> dict:
    home = Path.home()
    cloud = home / "OneDrive" / "Documents"
    return {"documents": cloud if cloud.is_dir() else home / "Documents",
            "downloads": home / "Downloads"}


def close_app(a: CloseArgs) -> str:
    # No /F: the app is asked to close, so it can still protect unsaved work.
    done = subprocess.run(["taskkill", "/IM", CLOSABLE[a.name]], capture_output=True, timeout=10)
    if done.returncode:
        return f"Failed: {a.name} is not running or did not accept the request"
    return f"Asked {a.name} to close"


def find_files(a: FindArgs) -> str:
    wanted, found, deadline = a.text.casefold(), [], time.monotonic() + 5
    for root in roots().values():
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            found += [os.path.join(folder, f) for f in files if wanted in f.casefold()]
            if len(found) >= 10 or time.monotonic() > deadline:
                break
    return "\n".join([f"Found {len(found[:10])} files", *found[:10]])


def create_folder(a: FolderArgs) -> str:
    name = a.name.strip()
    if (not name or name.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
            or name.split(".")[0].lower() in RESERVED):
        raise ValueError("That folder name is not allowed")
    path = roots()[a.parent] / name
    if path.exists():
        raise ValueError("It already exists")
    path.mkdir()
    return f"Folder created\n{path}"


def run_script(a: ScriptArgs) -> str:
    path = SCRIPTS / f"{a.name}.ps1"
    if not path.is_file():
        raise ValueError("No approved script has that name")
    done = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(path)],
        capture_output=True, text=True, errors="replace", timeout=60)
    return f"Script finished with exit code {done.returncode}\n{done.stdout[-1000:]}"


MEMORY_TOOLS = {"remember", "update_memory", "forget", "search_history"}


def memory() -> MemoryStore:
    return MemoryStore(DATA / "draevik.db")


class TextArgs(Args):
    text: str = Field(min_length=2, max_length=300)


class UpdateArgs(TextArgs):
    id: int


class IdArgs(Args):
    id: int


def remember(a: TextArgs) -> str:
    memory().add(a.text)
    return "Saved to memory"


def update_memory(a: UpdateArgs) -> str:
    return "Memory updated" if memory().update(a.id, a.text) else "Failed: no such memory"


def forget(a: IdArgs) -> str:
    return "Memory deleted" if memory().delete(a.id) else "Failed: no such memory"


def search_history(a: TextArgs) -> str:
    rows = memory().search_history(a.text)
    return "\n".join(f"{t} {role}: {c[:200]}" for t, role, c in rows) or "Nothing found"


TOOLS = {
    "remember": (TextArgs, remember, "Save a fact or preference the user asked you to remember"),
    "update_memory": (UpdateArgs, update_memory, "Change a saved memory by id"),
    "forget": (IdArgs, forget, "Delete a saved memory by id"),
    "search_history": (TextArgs, search_history, "Find a word or phrase in past conversations"),
    "close_app": (CloseArgs, close_app, "Close an approved application"),
    "find_files": (FindArgs, find_files, "Search file names in Documents and Downloads"),
    "create_folder": (FolderArgs, create_folder, "Create a folder in Documents or Downloads"),
    "run_script": (ScriptArgs, run_script, "Run a script the user placed in the approved folder"),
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
            if name in MEMORY_TOOLS and not memory().enabled:
                raise ValueError("Memory is switched off")
            result = func(model(**json.loads(raw_args or "{}")))
        except (ValidationError, ValueError, TypeError) as exc:
            result = f"Failed: invalid request ({exc})"
        except Exception:
            log.exception("Tool %s failed", name)
            result = f"Failed: {name} could not run on this computer"
    hidden = name in MEMORY_TOOLS  # deleted memories must not survive in logs
    logged_args = "(hidden)" if hidden else raw_args
    logged = "(hidden)" if hidden and not result.startswith("Failed") else result
    log.info("action %s %s -> %s", name, logged_args, logged)
    DATA.mkdir(exist_ok=True)
    with open(DATA / "actions.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {name} {logged_args!r} {logged!r}\n")
    return result


def needs_confirmation(name: str, raw_args: str) -> bool:
    """True for a valid request that would change something."""
    if name not in TOOLS or name in ("system_status", "search_history"):
        return False
    try:
        TOOLS[name][0](**json.loads(raw_args or "{}"))
    except (ValidationError, ValueError, TypeError):
        return False  # execute() will report the failure
    return True


def describe(name: str, raw_args: str) -> str:
    if name == "forget":
        i = json.loads(raw_args)["id"]
        return f"forget memory {i}: {memory().get(i)}"
    values = " ".join(str(v) for v in json.loads(raw_args or "{}").values())
    return f"{name.replace('_', ' ')} {values}".strip()
