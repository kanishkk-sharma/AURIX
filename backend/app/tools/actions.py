import ctypes, logging, os, subprocess, webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus
from ..security.prefs import allowed
from .router import APPS, COMMANDS, SITES, parse

DATA = Path(__file__).resolve().parents[3] / "data"
FOLDERS = ["Desktop", "Documents", "Downloads"]

def find_files(query: str, limit=5, scan_limit=20000):
    found, scanned = [], 0
    for folder in FOLDERS:
        for root, dirs, files in os.walk(Path.home() / folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
            for f in files:
                scanned += 1
                if query in f.lower():
                    found.append(Path(root) / f)
                if len(found) >= limit or scanned >= scan_limit:
                    return found
    return found

def execute(name: str, arg: str) -> str:
    if not allowed(name):
        raise PermissionError(name)
    if name == "app":
        os.startfile(APPS[arg]); return f"Opening {arg}."
    if name == "site":
        webbrowser.open(SITES[arg]); return f"Opening {arg}."
    if name == "search":
        webbrowser.open("https://google.com/search?q=" + quote_plus(arg))
        return "Here are the search results."
    if name == "find":
        found = find_files(arg)
        for p in found: print("  ", p)
        return f"I found {len(found)} matching files." if found else "I found no matching file."
    if name == "folder":
        (Path.home() / "Documents" / "AURIX" / arg.strip()).mkdir(parents=True, exist_ok=True)
        return f"Folder {arg} is ready in Documents, AURIX."
    if name == "volume":
        code, presses = {"up": (0xAF, 5), "down": (0xAE, 5)}.get(arg, (0xAD, 1))
        for _ in range(presses):
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
            ctypes.windll.user32.keybd_event(code, 0, 2, 0)
        return "Toggled mute." if presses == 1 else f"Volume {arg}."
    if name == "screenshot":
        from PIL import ImageGrab
        DATA.mkdir(exist_ok=True)
        path = DATA / f"screenshot-{datetime.now():%Y%m%d-%H%M%S}.png"
        ImageGrab.grab().save(path)
        return "Screenshot saved in the data folder."
    if name == "command":
        print(subprocess.run(COMMANDS[arg], capture_output=True, text=True,
                             errors="replace", timeout=30, shell=False).stdout)
        return "The details are on screen."
    raise ValueError("Unknown action")

def handle(text: str, confirm) -> str | None:
    action = parse(text)
    if not action:
        return None
    name, arg = action
    DATA.mkdir(exist_ok=True)
    logging.basicConfig(filename=DATA / "actions.log", format="%(asctime)s %(message)s")
    log = logging.getLogger("actions"); log.setLevel(logging.INFO)
    if name == "command" and not confirm(f"Run '{arg}'?"):
        log.info("declined %s %r", name, arg)
        return "Cancelled."
    try:
        result = execute(name, arg)
        log.info("ok %s %r", name, arg)
    except PermissionError:
        log.info("blocked %s %r", name, arg)
        result = "That action is blocked."
    except Exception as e:
        log.info("failed %s %r %s", name, arg, type(e).__name__)
        result = "I couldn't do that."
    return result
