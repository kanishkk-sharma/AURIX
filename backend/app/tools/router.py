"""Maps a whole utterance to an approved action. Anything else goes to chat."""
import re

APPS = {"notepad": "notepad.exe", "calculator": "calc.exe", "paint": "mspaint.exe",
        "file explorer": "explorer.exe"}
SITES = {"youtube": "https://youtube.com", "google": "https://google.com",
         "github": "https://github.com", "gmail": "https://mail.google.com"}
COMMANDS = {"show network details": ["ipconfig"], "show system information": ["systeminfo"]}

PATTERNS = [
    ("app", rf"(?:open|launch|start) ({'|'.join(APPS)})"),
    ("site", rf"(?:open|go to) ({'|'.join(SITES)})"),
    ("search", r"search (?:google|the web) for (.+)"),
    ("find", r"(?:find|search for) (?:a |the )?file (?:called |named )?(.+)"),
    ("folder", r"(?:create|make) (?:a )?(?:new )?folder (?:called |named )?([\w -]{1,50})"),
    ("volume", r"(?:turn (?:the )?)?volume (up|down)"),
    ("volume", r"(mute|unmute)(?: the)?(?: volume| sound)?"),
    ("screenshot", r"(?:take|capture) (?:a )?screenshot()"),
    ("command", rf"({'|'.join(COMMANDS)})"),
]

def parse(text: str):
    t = " ".join(text.lower().split()).strip(" .!?,")
    t = re.sub(r"^(?:hey aurix[, ]+)?(?:(?:can|could) you )?(?:please )?", "", t)
    t = re.sub(r"[, ]+please$", "", t)
    for name, pattern in PATTERNS:
        if m := re.fullmatch(pattern, t):
            return name, m.group(1)
    return None
