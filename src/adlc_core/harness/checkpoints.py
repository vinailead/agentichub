"""SQLite and SQLAlchemy (PostgreSQL/Supabase) durable checkpoint and HITL interrupt stores."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import Column, Engine, MetaData, String, Table, Text, select

from adlc_core.schemas import HITLInterrupt, RiskTier


class CheckpointStore(Protocol):
    """Port for durable workflow checkpoint and TIER_2 HITL interrupt storage."""

    def save_checkpoint(
        self,
        thread_id: str,
        pack_id: str,
        current_node: str,
        status: str,
        state: dict[str, Any],
    ) -> None: ...

    def load_checkpoint(self, thread_id: str) -> dict[str, Any] | None: ...

    def save_interrupt(self, interrupt: HITLInterrupt) -> None: ...

    def get_interrupt(self, thread_id: str) -> HITLInterrupt | None: ...

    def list_pending_interrupts(self) -> list[HITLInterrupt]: ...

    def resolve_interrupt(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        review_note: str = "",
    ) -> HITLInterrupt | None: ...

    def close(self) -> None: ...


_checkpoint_metadata = MetaData()

_checkpoints_table = Table(
    "adlc_checkpoints",
    _checkpoint_metadata,
    Column("thread_id", String(255), primary_key=True),
    Column("pack_id", String(128), nullable=False),
    Column("current_node", String(128), nullable=False),
    Column("status", String(64), nullable=False),
    Column("state_json", Text, nullable=False),
    Column("updated_at", String(64), nullable=False),
)

_hitl_interrupts_table = Table(
    "adlc_hitl_interrupts",
    _checkpoint_metadata,
    Column("thread_id", String(255), primary_key=True),
    Column("node_name", String(128), nullable=False),
    Column("risk_tier", String(32), nullable=False),
    Column("reason", Text, nullable=False),
    Column("proposed_action_json", Text, nullable=False),
    Column("status", String(64), nullable=False),
    Column("reviewer", String(255), nullable=True),
    Column("review_note", Text, nullable=True),
    Column("created_at", String(64), nullable=False),
    Column("resolved_at", String(64), nullable=True),
)


class DatabaseCheckpointStore:
    """SQLAlchemy-backed checkpoint store shared across packs on PostgreSQL/Supabase or SQLite."""

    def __init__(self, engine: Engine, *, owns_engine: bool = False) -> None:
        self._engine = engine
        self._owns_engine = owns_engine
        _checkpoint_metadata.create_all(self._engine)

    def save_checkpoint(
        self,
        thread_id: str,
        pack_id: str,
        current_node: str,
        status: str,
        state: dict[str, Any],
    ) -> None:
        now = datetime.now(UTC).isoformat()
        payload = {
            "pack_id": pack_id,
            "current_node": current_node,
            "status": status,
            "state_json": json.dumps(state, default=str),
            "updated_at": now,
        }
        with self._engine.begin() as conn:
            existing = conn.execute(
                select(_checkpoints_table.c.thread_id).where(
                    _checkpoints_table.c.thread_id == thread_id
                )
            ).first()
            if existing is None:
                conn.execute(_checkpoints_table.insert().values(thread_id=thread_id, **payload))
            else:
                conn.execute(
                    _checkpoints_table.update()
                    .where(_checkpoints_table.c.thread_id == thread_id)
                    .values(**payload)
                )

    def load_checkpoint(self, thread_id: str) -> dict[str, Any] | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    select(_checkpoints_table).where(_checkpoints_table.c.thread_id == thread_id)
                )
                .mappings()
                .first()
            )
        if not row:
            return None
        return {
            "thread_id": row["thread_id"],
            "pack_id": row["pack_id"],
            "current_node": row["current_node"],
            "status": row["status"],
            "state": json.loads(row["state_json"]),
            "updated_at": row["updated_at"],
        }

    def save_interrupt(self, interrupt: HITLInterrupt) -> None:
        payload = {
            "node_name": interrupt.node_name,
            "risk_tier": interrupt.risk_tier.value,
            "reason": interrupt.reason,
            "proposed_action_json": json.dumps(interrupt.proposed_action, default=str),
            "status": interrupt.status,
            "reviewer": interrupt.reviewer,
            "review_note": interrupt.review_note,
            "resolved_at": interrupt.resolved_at,
        }
        with self._engine.begin() as conn:
            existing = conn.execute(
                select(_hitl_interrupts_table.c.thread_id).where(
                    _hitl_interrupts_table.c.thread_id == interrupt.thread_id
                )
            ).first()
            if existing is None:
                conn.execute(
                    _hitl_interrupts_table.insert().values(
                        thread_id=interrupt.thread_id,
                        created_at=interrupt.created_at,
                        **payload,
                    )
                )
            else:
                conn.execute(
                    _hitl_interrupts_table.update()
                    .where(_hitl_interrupts_table.c.thread_id == interrupt.thread_id)
                    .values(**payload)
                )

    def get_interrupt(self, thread_id: str) -> HITLInterrupt | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    select(_hitl_interrupts_table).where(
                        _hitl_interrupts_table.c.thread_id == thread_id
                    )
                )
                .mappings()
                .first()
            )
        return self._mapping_to_interrupt(row) if row else None

    def list_pending_interrupts(self) -> list[HITLInterrupt]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    select(_hitl_interrupts_table)
                    .where(_hitl_interrupts_table.c.status == "pending")
                    .order_by(_hitl_interrupts_table.c.created_at.desc())
                )
                .mappings()
                .all()
            )
        return [self._mapping_to_interrupt(r) for r in rows]

    def resolve_interrupt(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        review_note: str = "",
    ) -> HITLInterrupt | None:
        with self._engine.begin() as conn:
            existing = conn.execute(
                select(_hitl_interrupts_table.c.thread_id).where(
                    _hitl_interrupts_table.c.thread_id == thread_id
                )
            ).first()
            if existing is None:
                return None
            status = "approved" if approved else "rejected"
            now = datetime.now(UTC).isoformat()
            conn.execute(
                _hitl_interrupts_table.update()
                .where(_hitl_interrupts_table.c.thread_id == thread_id)
                .values(
                    status=status,
                    reviewer=reviewer,
                    review_note=review_note,
                    resolved_at=now,
                )
            )
            updated = (
                conn.execute(
                    select(_hitl_interrupts_table).where(
                        _hitl_interrupts_table.c.thread_id == thread_id
                    )
                )
                .mappings()
                .first()
            )
        return self._mapping_to_interrupt(updated) if updated else None

    def _mapping_to_interrupt(self, row: Any) -> HITLInterrupt:
        return HITLInterrupt(
            thread_id=row["thread_id"],
            node_name=row["node_name"],
            risk_tier=RiskTier(row["risk_tier"]),
            reason=row["reason"],
            proposed_action=json.loads(row["proposed_action_json"]),
            status=row["status"],
            reviewer=row["reviewer"],
            review_note=row["review_note"],
            created_at=row["created_at"],
            resolved_at=row["resolved_at"],
        )

    def close(self) -> None:
        if self._owns_engine:
            self._engine.dispose()


class SQLiteCheckpointStore:
    """Persists workflow state checkpoints and TIER_2 HITL interrupts for pause/resume."""

    def __init__(self, db_path: str | Path = ".adlc_state/checkpoints.sqlite") -> None:
        self._is_memory = str(db_path) == ":memory:"
        self.db_path = Path(db_path)
        if not self._is_memory:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            if not self._is_memory:
                self._conn.execute("PRAGMA journal_mode=WAL;")
                self._conn.execute("PRAGMA busy_timeout=5000;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS checkpoints (
                    thread_id TEXT PRIMARY KEY,
                    pack_id TEXT NOT NULL,
                    current_node TEXT NOT NULL,
                    status TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS hitl_interrupts (
                    thread_id TEXT PRIMARY KEY,
                    node_name TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    proposed_action_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer TEXT,
                    review_note TEXT,
                    created_at TEXT NOT NULL,
                    resolved_at TEXT
                );
                """
            )
            self._conn.commit()

    def save_checkpoint(
        self,
        thread_id: str,
        pack_id: str,
        current_node: str,
        status: str,
        state: dict[str, Any],
    ) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO checkpoints (thread_id, pack_id, current_node, status, state_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET
                    current_node=excluded.current_node,
                    status=excluded.status,
                    state_json=excluded.state_json,
                    updated_at=excluded.updated_at
                """,
                (thread_id, pack_id, current_node, status, json.dumps(state, default=str), now),
            )
            self._conn.commit()

    def load_checkpoint(self, thread_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM checkpoints WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        if not row:
            return None
        return {
            "thread_id": row["thread_id"],
            "pack_id": row["pack_id"],
            "current_node": row["current_node"],
            "status": row["status"],
            "state": json.loads(row["state_json"]),
            "updated_at": row["updated_at"],
        }

    def save_interrupt(self, interrupt: HITLInterrupt) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO hitl_interrupts (
                    thread_id, node_name, risk_tier, reason, proposed_action_json,
                    status, reviewer, review_note, created_at, resolved_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET
                    node_name=excluded.node_name,
                    risk_tier=excluded.risk_tier,
                    reason=excluded.reason,
                    proposed_action_json=excluded.proposed_action_json,
                    status=excluded.status,
                    reviewer=excluded.reviewer,
                    review_note=excluded.review_note,
                    resolved_at=excluded.resolved_at
                """,
                (
                    interrupt.thread_id,
                    interrupt.node_name,
                    interrupt.risk_tier.value,
                    interrupt.reason,
                    json.dumps(interrupt.proposed_action, default=str),
                    interrupt.status,
                    interrupt.reviewer,
                    interrupt.review_note,
                    interrupt.created_at,
                    interrupt.resolved_at,
                ),
            )
            self._conn.commit()

    def get_interrupt(self, thread_id: str) -> HITLInterrupt | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM hitl_interrupts WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        return self._row_to_interrupt(row) if row else None

    def list_pending_interrupts(self) -> list[HITLInterrupt]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM hitl_interrupts WHERE status = 'pending' ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_interrupt(r) for r in rows]

    def resolve_interrupt(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        review_note: str = "",
    ) -> HITLInterrupt | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM hitl_interrupts WHERE thread_id = ?", (thread_id,)
            ).fetchone()
            if not row:
                return None
            status = "approved" if approved else "rejected"
            now = datetime.now(UTC).isoformat()
            self._conn.execute(
                """
                UPDATE hitl_interrupts
                SET status = ?, reviewer = ?, review_note = ?, resolved_at = ?
                WHERE thread_id = ?
                """,
                (status, reviewer, review_note, now, thread_id),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM hitl_interrupts WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        return self._row_to_interrupt(updated) if updated else None

    def _row_to_interrupt(self, row: sqlite3.Row) -> HITLInterrupt:
        return HITLInterrupt(
            thread_id=row["thread_id"],
            node_name=row["node_name"],
            risk_tier=RiskTier(row["risk_tier"]),
            reason=row["reason"],
            proposed_action=json.loads(row["proposed_action_json"]),
            status=row["status"],
            reviewer=row["reviewer"],
            review_note=row["review_note"],
            created_at=row["created_at"],
            resolved_at=row["resolved_at"],
        )

    def close(self) -> None:
        with self._lock:
            self._conn.close()
