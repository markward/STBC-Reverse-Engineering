"""The function inventory — Project Utopia's single source of truth.

One row per real function in stbc.exe. Every Phase 0 tool writes into this;
every Phase 2 agent reads its next task out of it. The aggregate match_pct
across non-excluded rows IS the project's progress number.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS functions (
    addr       INTEGER PRIMARY KEY,   -- virtual address in stbc.exe
    name       TEXT NOT NULL,         -- best known name (FUN_* until identified)
    size       INTEGER,               -- bytes, NULL if unknown
    bucket     TEXT NOT NULL,         -- crt|python|swig|netimmerse|tg|gamespy|game|unknown
    module     TEXT,                  -- link-order module (NiMain, NiDirect3D, ...)
    obj_id     INTEGER,               -- reconstructed .obj index (see linkorder.py)
    cls        TEXT,                  -- owning C++ class, if known
    method     TEXT,                  -- method name, if known
    status     TEXT NOT NULL DEFAULT 'todo',
               -- todo|in_progress|matched|excluded|not_ours
    match_pct  REAL NOT NULL DEFAULT 0.0,
    notes      TEXT
);
CREATE INDEX IF NOT EXISTS idx_bucket ON functions(bucket);
CREATE INDEX IF NOT EXISTS idx_status ON functions(status);
CREATE INDEX IF NOT EXISTS idx_obj    ON functions(obj_id);
"""


class Inventory:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def create_schema(self) -> None:
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def upsert_function(
        self,
        addr: int,
        name: str,
        size: int | None = None,
        bucket: str = "unknown",
        module: str | None = None,
        obj_id: int | None = None,
        cls: str | None = None,
        method: str | None = None,
        status: str = "todo",
        match_pct: float = 0.0,
        notes: str | None = None,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO functions
                (addr, name, size, bucket, module, obj_id, cls, method, status, match_pct, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(addr) DO UPDATE SET
                name      = excluded.name,
                size      = COALESCE(excluded.size, functions.size),
                bucket    = excluded.bucket,
                module    = COALESCE(excluded.module, functions.module),
                obj_id    = COALESCE(excluded.obj_id, functions.obj_id),
                cls       = COALESCE(excluded.cls, functions.cls),
                method    = COALESCE(excluded.method, functions.method),
                status    = excluded.status,
                match_pct = excluded.match_pct,
                notes     = COALESCE(excluded.notes, functions.notes)
            """,
            (addr, name, size, bucket, module, obj_id, cls, method, status, match_pct, notes),
        )
        self.conn.commit()

    def get(self, addr: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM functions WHERE addr = ?", (addr,)).fetchone()

    def all(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM functions ORDER BY addr").fetchall()

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM functions").fetchone()[0]

    def count_by_bucket(self) -> dict[str, int]:
        rows = self.conn.execute(
            "SELECT bucket, COUNT(*) c FROM functions GROUP BY bucket"
        ).fetchall()
        return {r["bucket"]: r["c"] for r in rows}

    def progress(self) -> float:
        """Aggregate match % across functions we owe (excludes not_ours/excluded)."""
        row = self.conn.execute(
            "SELECT AVG(match_pct) FROM functions WHERE status NOT IN ('not_ours','excluded')"
        ).fetchone()
        return row[0] or 0.0
