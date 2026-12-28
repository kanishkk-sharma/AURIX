import re, sqlite3, threading
from pathlib import Path

STOP = set("the and for are was you your what that this with have from about can how".split())

def words(text):
    return {w for w in re.findall(r"\w{3,}", text.lower()) if w not in STOP}

class MemoryStore:
    """Local, unencrypted SQLite storage."""
    def __init__(self, path):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        self._run("PRAGMA secure_delete=ON")
        self._run("CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, text TEXT NOT NULL)")
        self._run("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, session TEXT, "
                  "role TEXT, content TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)")

    def _run(self, sql, args=()):
        with self.lock, self.db:
            cur = self.db.execute(sql, args)
            return cur.fetchall(), cur.lastrowid, cur.rowcount

    def add(self, text):
        return self._run("INSERT INTO memories(text) VALUES(?)", (text,))[1]

    def all(self):
        return [{"id": i, "text": t} for i, t in self._run("SELECT id,text FROM memories ORDER BY id")[0]]

    def update(self, mid, text):
        return self._run("UPDATE memories SET text=? WHERE id=?", (text, mid))[2] > 0

    def delete(self, mid):
        return self._run("DELETE FROM memories WHERE id=?", (mid,))[2] > 0

    def log(self, session, role, content):
        self._run("INSERT INTO messages(session,role,content) VALUES(?,?,?)", (session, role, content))

    def history(self, limit=100):
        rows = self._run("SELECT session,role,content,at FROM messages ORDER BY id DESC LIMIT ?", (limit,))[0]
        return [dict(zip(("session", "role", "content", "at"), r)) for r in reversed(rows)]

    def clear_history(self):
        self._run("DELETE FROM messages")

    def context(self, query, session):
        q = words(query)
        notes = sorted(self.all(), key=lambda m: -len(q & words(m["text"])))[:20]
        rows = self._run("SELECT content FROM messages WHERE role='user' AND session!=? "
                         "ORDER BY id DESC LIMIT 500", (session,))[0]
        past = sorted((c for (c,) in rows if q & words(c)), key=lambda c: -len(q & words(c)))[:3]
        lines = [f"- saved: {m['text']}" for m in notes] + [f"- said earlier: {c[:300]}" for c in past]
        return "\n".join(lines)

    def command(self, text):
        """Handle explicit memory requests locally. Returns a reply, or None."""
        t = text.strip().rstrip(".!?")
        match = lambda p: re.fullmatch(p, t, re.I | re.S)
        if m := match(r"(?:please )?remember (?:that )?(.+)"):
            return f"Saved as memory {self.add(m[1])}."
        if match(r"(?:what do you remember|show (?:my )?memories)(?: about me)?"):
            return "\n".join(f"{m['id']}. {m['text']}" for m in self.all()) or "No saved memories."
        if m := match(r"(?:forget|delete) memory (?:number )?(\d{1,9})"):
            return "Deleted." if self.delete(int(m[1])) else "No memory has that number."
        if m := match(r"(?:edit|change|update) memory (?:number )?(\d{1,9}) to (.+)"):
            return "Updated." if self.update(int(m[1]), m[2]) else "No memory has that number."
        if match(r"clear (?:my )?history"):
            return "Say 'confirm clear history' to delete all past conversations."
        if match(r"confirm clear (?:my )?history"):
            self.clear_history()
            return "History cleared."
        return None
