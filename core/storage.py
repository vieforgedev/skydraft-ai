"""SQLite WAL session persistence & tamper-evident SHA-256 audit chain v2.0 (100% stdlib).

M22: Serializes concurrent writes via `threading.Lock` + `PRAGMA busy_timeout=5000`
+ `PRAGMA synchronous=NORMAL` so multi-threaded `ThreadingHTTPServer` traffic never
triggers `sqlite3.OperationalError: database is locked`.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import sqlite3
import threading
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.fearless_engine import FearlessSeriesState

GENESIS_HASH = "0" * 64


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _compute_entry_hash(
    prev_hash: str,
    session_id: str,
    game_number: int,
    action_index: int,
    event_type: str,
    payload_json: str,
) -> str:
    material = f"{prev_hash}|{session_id}|{game_number}|{action_index}|{event_type}|{payload_json}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class WarRoomStore:
    """ACID SQLite WAL storage for Fearless Draft sessions with serialized write lock."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.Lock()
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.execute("PRAGMA foreign_keys=ON;")
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._write_lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    blue_team TEXT NOT NULL,
                    red_team TEXT NOT NULL,
                    format_bo INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_chain (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    game_number INTEGER NOT NULL,
                    action_index INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    UNIQUE(session_id, game_number, action_index, event_type),
                    FOREIGN KEY(session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                );
                """
            )

    def save_session(self, state: FearlessSeriesState) -> None:
        """Create or update a Fearless Draft session atomically under write lock."""
        now = _utc_now_iso()
        state_json = json.dumps(state.to_dict(), ensure_ascii=False, sort_keys=True)
        with self._write_lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (session_id, blue_team, red_team, format_bo, mode, state_json, created_at_utc, updated_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    blue_team = excluded.blue_team,
                    red_team = excluded.red_team,
                    format_bo = excluded.format_bo,
                    mode = excluded.mode,
                    state_json = excluded.state_json,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (
                    state.session_id,
                    state.blue_team,
                    state.red_team,
                    state.format_bo,
                    state.mode,
                    state_json,
                    now,
                    now,
                ),
            )

    def load_session(self, session_id: str) -> FearlessSeriesState | None:
        """Load a persisted FearlessSeriesState or return None if missing."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT state_json FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if row is None:
                return None
            return FearlessSeriesState.from_dict(json.loads(row["state_json"]))

    def list_sessions(self, limit: int = 20) -> list[dict[str, Any]]:
        """List recent War Room sessions ordered by latest update."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT session_id, blue_team, red_team, format_bo, mode, updated_at_utc
                FROM sessions
                ORDER BY updated_at_utc DESC
                LIMIT ?
                """,
                (max(1, min(limit, 100)),),
            ).fetchall()
            return [dict(r) for r in rows]

    def append_audit_event(
        self,
        session_id: str,
        game_number: int,
        action_index: int,
        event_type: str,
        payload: dict[str, Any],
    ) -> tuple[bool, str]:
        """Idempotently append an event to the session's SHA-256 audit chain.

        Returns `(inserted_new, entry_hash)`. Duplicate `(session_id, game_number,
        action_index, event_type)` keys return `(False, existing_hash)` without mutation.
        """
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        now = _utc_now_iso()
        with self._write_lock, self._connect() as conn:
            existing = conn.execute(
                """
                SELECT entry_hash FROM audit_chain
                WHERE session_id = ? AND game_number = ? AND action_index = ? AND event_type = ?
                """,
                (session_id, game_number, action_index, event_type),
            ).fetchone()
            if existing is not None:
                return False, str(existing["entry_hash"])

            last = conn.execute(
                "SELECT entry_hash FROM audit_chain WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            prev_hash = str(last["entry_hash"]) if last is not None else GENESIS_HASH
            entry_hash = _compute_entry_hash(
                prev_hash,
                session_id,
                game_number,
                action_index,
                event_type,
                payload_json,
            )
            conn.execute(
                """
                INSERT INTO audit_chain (
                    session_id, game_number, action_index, event_type,
                    payload_json, prev_hash, entry_hash, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    game_number,
                    action_index,
                    event_type,
                    payload_json,
                    prev_hash,
                    entry_hash,
                    now,
                ),
            )
            return True, entry_hash

    def verify_audit_chain(self, session_id: str) -> tuple[bool, int]:
        """Recompute SHA-256 chain from genesis to prove zero tampering."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT game_number, action_index, event_type, payload_json, prev_hash, entry_hash
                FROM audit_chain
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()
            expected_prev = GENESIS_HASH
            for row in rows:
                if row["prev_hash"] != expected_prev:
                    return False, len(rows)
                recomputed = _compute_entry_hash(
                    expected_prev,
                    session_id,
                    int(row["game_number"]),
                    int(row["action_index"]),
                    str(row["event_type"]),
                    str(row["payload_json"]),
                )
                if recomputed != row["entry_hash"]:
                    return False, len(rows)
                expected_prev = recomputed
            return True, len(rows)
