from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any


class Cache:
    def __init__(self, path: str | Path, clock: Callable[[], float] = time.time) -> None:
        self.path = Path(path)
        self._clock = clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS cache ("
                "key TEXT PRIMARY KEY, payload TEXT NOT NULL, "
                "fetched_at REAL NOT NULL, ttl INTEGER NOT NULL)"
            )

    def set(self, key: str, payload: dict[str, Any], ttl: int) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "INSERT INTO cache(key, payload, fetched_at, ttl) VALUES(?, ?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET payload=excluded.payload, "
                "fetched_at=excluded.fetched_at, ttl=excluded.ttl",
                (key, json.dumps(payload), self._clock(), int(ttl)),
            )

    def get(self, key: str) -> tuple[dict[str, Any], bool] | None:
        with sqlite3.connect(self.path) as conn:
            row = conn.execute(
                "SELECT payload, fetched_at, ttl FROM cache WHERE key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        payload, fetched_at, ttl = row
        fresh = (self._clock() - fetched_at) < ttl
        return json.loads(payload), fresh

    def delete(self, key: str) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute("DELETE FROM cache WHERE key = ?", (key,))
