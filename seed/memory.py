"""SQLite-backed seed agent memory."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CHROMA_PATH = str(Path(tempfile.gettempdir()) / "mekong-seed-chroma")
SQLITE_PATH = str(Path(tempfile.gettempdir()) / "mekong-seed-memory.db")


class SeedMemory:
    def __init__(self) -> None:
        self.path = Path(SQLITE_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def remember(self, agent_id: str, content: str, metadata: dict[str, Any] | None = None) -> str:
        doc_id = str(uuid.uuid4())
        meta = dict(metadata or {})
        meta.setdefault("agent_id", agent_id)
        self._conn.execute(
            "INSERT INTO memories (id, agent_id, content, metadata, created_at) VALUES (?, ?, ?, ?, ?)",
            (doc_id, agent_id, content, json.dumps(meta), datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()
        return doc_id

    def get_recent(self, agent_id: str, limit: int = 5) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM memories WHERE agent_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (agent_id, limit),
        ).fetchall()
        return [
            {"id": row["id"], "content": row["content"], "metadata": json.loads(row["metadata"])}
            for row in rows
        ]

    def recall(self, agent_id: str, query: str, limit: int = 5) -> list[dict[str, Any]]:
        return self.get_recent(agent_id, limit)

    def clear_agent_memory(self, agent_id: str) -> None:
        self._conn.execute("DELETE FROM memories WHERE agent_id = ?", (agent_id,))
        self._conn.commit()


_MEMORY: SeedMemory | None = None


def get_memory() -> SeedMemory:
    global _MEMORY
    if _MEMORY is None:
        _MEMORY = SeedMemory()
    return _MEMORY
