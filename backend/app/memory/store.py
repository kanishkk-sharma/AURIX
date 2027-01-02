"""Local SQLite memory. The database lives in data/ and is never committed."""
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

SECRET = re.compile(r"sk-[A-Za-z0-9_-]{8,}|\d(?:[ -]?\d){8,}|password|पासवर्ड", re.IGNORECASE)


class MemoryStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, text TEXT, updated TEXT)")
        self._run("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, role TEXT, content TEXT, created TEXT)")
        self._run("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")

    def _run(self, sql: str, args: tuple = ()):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA secure_delete = ON")
            cur = db.execute(sql, args)
            return cur.fetchall(), cur.rowcount, cur.lastrowid

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _check(text: str) -> str:
        if SECRET.search(text):
            raise ValueError("Passwords, keys and long numbers are not saved")
        return text.strip()

    @property
    def enabled(self) -> bool:
        return self._run("SELECT value FROM settings WHERE key='enabled'")[0] != [("0",)]

    def set_enabled(self, on: bool) -> None:
        self._run("INSERT OR REPLACE INTO settings VALUES('enabled', ?)", ("1" if on else "0",))

    def add(self, text: str) -> int:
        return self._run("INSERT INTO memories(text, updated) VALUES(?, ?)",
                         (self._check(text), self._now()))[2]

    def all(self) -> list:
        return self._run("SELECT id, text FROM memories ORDER BY id")[0]

    def get(self, memory_id: int) -> str | None:
        rows = self._run("SELECT text FROM memories WHERE id=?", (memory_id,))[0]
        return rows[0][0] if rows else None

    def update(self, memory_id: int, text: str) -> bool:
        return self._run("UPDATE memories SET text=?, updated=? WHERE id=?",
                         (self._check(text), self._now(), memory_id))[1] == 1

    def delete(self, memory_id: int) -> bool:
        return self._run("DELETE FROM memories WHERE id=?", (memory_id,))[1] == 1

    def log(self, role: str, content: str) -> None:
        if not SECRET.search(content):
            self._run("INSERT INTO messages(role, content, created) VALUES(?, ?, ?)",
                      (role, content, self._now()))

    def search_history(self, text: str, limit: int = 8) -> list:
        return self._run(
            "SELECT created, role, content FROM messages WHERE instr(lower(content), lower(?)) > 0"
            " ORDER BY id DESC LIMIT ?", (text, limit))[0]

    def recent(self, limit: int = 100) -> list:
        return self._run("SELECT created, role, content FROM messages ORDER BY id DESC LIMIT ?", (limit,))[0]

    def get_setting(self, key: str) -> str:
        rows = self._run("SELECT value FROM settings WHERE key=?", (key,))[0]
        return rows[0][0] if rows else ""

    def set_setting(self, key: str, value: str) -> None:
        self._run("INSERT OR REPLACE INTO settings VALUES(?, ?)", (key, value))

    def clear_history(self) -> None:
        self._run("DELETE FROM messages")
