"""Domain-isolated episodic memory store (`MemoryStore` port) for SQLite and PostgreSQL/Supabase."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any, Protocol, runtime_checkable

from sqlalchemy import Column, Engine, MetaData, String, Table, Text, desc, select

_memory_metadata = MetaData()

_memory_episodes_table = Table(
    "adlc_memory_episodes",
    _memory_metadata,
    Column("id", String(64), primary_key=True),
    Column("pack_id", String(128), nullable=False, index=True),
    Column("entity_id", String(128), nullable=False, index=True),
    Column("thread_id", String(255), nullable=False, index=True),
    Column("summary", Text, nullable=False),
    Column("outcome", String(64), nullable=False),
    Column("metadata_json", Text, nullable=False),
    Column("created_at", String(64), nullable=False, index=True),
)


@runtime_checkable
class MemoryStore(Protocol):
    """Port for cross-thread episodic memory strictly partitioned by (pack_id, entity_id)."""

    def record_episode(
        self,
        *,
        pack_id: str,
        entity_id: str,
        thread_id: str,
        summary: str,
        outcome: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]: ...

    def recall_entity(
        self,
        *,
        pack_id: str,
        entity_id: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]: ...


class DatabaseMemoryStore:
    """SQLAlchemy-backed episodic memory store shared across packs on Postgres/Supabase or SQLite."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        _memory_metadata.create_all(self._engine)

    def record_episode(
        self,
        *,
        pack_id: str,
        entity_id: str,
        thread_id: str,
        summary: str,
        outcome: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        episode_id = f"mem-{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC).isoformat()
        meta = metadata or {}
        with self._engine.begin() as conn:
            conn.execute(
                _memory_episodes_table.insert().values(
                    id=episode_id,
                    pack_id=pack_id,
                    entity_id=entity_id,
                    thread_id=thread_id,
                    summary=summary,
                    outcome=outcome,
                    metadata_json=json.dumps(meta, default=str),
                    created_at=now,
                )
            )
        return {
            "id": episode_id,
            "pack_id": pack_id,
            "entity_id": entity_id,
            "thread_id": thread_id,
            "summary": summary,
            "outcome": outcome,
            "metadata": meta,
            "created_at": now,
        }

    def recall_entity(
        self,
        *,
        pack_id: str,
        entity_id: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    select(_memory_episodes_table)
                    .where(
                        _memory_episodes_table.c.pack_id == pack_id,
                        _memory_episodes_table.c.entity_id == entity_id,
                    )
                    .order_by(desc(_memory_episodes_table.c.created_at))
                    .limit(limit)
                )
                .mappings()
                .all()
            )
        return [
            {
                "id": str(r["id"]),
                "pack_id": str(r["pack_id"]),
                "entity_id": str(r["entity_id"]),
                "thread_id": str(r["thread_id"]),
                "summary": str(r["summary"]),
                "outcome": str(r["outcome"]),
                "metadata": json.loads(str(r["metadata_json"])),
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]
