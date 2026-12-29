"""Module 4: every request is saved in one SQLite file on this laptop."""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    patient TEXT NOT NULL,
    language TEXT NOT NULL,
    picks TEXT NOT NULL,             -- tile ids, comma separated
    sentence TEXT NOT NULL,
    source TEXT NOT NULL,            -- fixed, template, gemini or ollama
    compose_seconds REAL,            -- first pick to sentence
    urgent INTEGER NOT NULL DEFAULT 0,
    telegram TEXT, esp32 TEXT,       -- delivery result
    repeats INTEGER NOT NULL DEFAULT 0,
    acknowledged_at TEXT, acknowledged_by TEXT
)"""


def now() -> str:
    return datetime.now().isoformat(timespec="milliseconds")


class RequestLog:
    def __init__(self, path: Path = config.DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._open()) as db, db:
            db.execute(SCHEMA)

    def _open(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def add(self, patient, language, picks, sentence, source, compose_seconds=None, urgent=False) -> int:
        with closing(self._open()) as db, db:
            return db.execute(
                "INSERT INTO requests (created_at, patient, language, picks, sentence, source,"
                " compose_seconds, urgent) VALUES (?,?,?,?,?,?,?,?)",
                (now(), patient, language, ",".join(picks), sentence, source,
                 compose_seconds, int(urgent))).lastrowid

    def set_delivery(self, request_id: int, channel: str, result: str):
        if channel not in ("telegram", "esp32"):
            raise ValueError(channel)
        with closing(self._open()) as db, db:
            db.execute(f"UPDATE requests SET {channel}=? WHERE id=?", (result, request_id))

    def count_repeat(self, request_id: int):
        with closing(self._open()) as db, db:
            db.execute("UPDATE requests SET repeats = repeats + 1 WHERE id=?", (request_id,))

    def acknowledge(self, request_id: int, by: str):
        with closing(self._open()) as db, db:
            db.execute("UPDATE requests SET acknowledged_at=?, acknowledged_by=?"
                       " WHERE id=? AND acknowledged_at IS NULL", (now(), by, request_id))

    def all(self) -> list[dict]:
        with closing(self._open()) as db:
            return [dict(r) for r in db.execute("SELECT * FROM requests ORDER BY id DESC")]
