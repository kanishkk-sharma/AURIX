"""Two-step approval for commands sent from the phone."""
import secrets, time
from ..tools.router import parse
from . import prefs

REMOTE = {"app", "site", "search", "folder", "volume", "screenshot"}

class Pending:
    def __init__(self, ttl=60, clock=time.monotonic, load=prefs.load):
        self.items, self.ttl, self.clock, self.load = {}, ttl, clock, load

    def _check(self, name):
        p = self.load()
        if not p.get("remote"):
            raise PermissionError("Remote commands are turned off on the laptop.")
        if name not in p["allowed"]:
            raise PermissionError("That action is blocked on the laptop.")

    def propose(self, text):
        action = parse(text)
        if not action or action[0] not in REMOTE:
            raise ValueError("That isn't an approved remote command.")
        self._check(action[0])
        now = self.clock()
        self.items = {k: v for k, v in self.items.items() if v[1] > now}
        key = secrets.token_urlsafe(12)
        self.items[key] = (action, now + self.ttl)
        return key, f"{action[0]} {action[1]}".strip()

    def take(self, key):
        item = self.items.pop(key, None)  # single use
        if not item or item[1] <= self.clock():
            raise ValueError("That request expired. Send it again.")
        self._check(item[0][0])  # permissions may have changed
        return item[0]
