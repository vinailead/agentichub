"""Database engine, WAL SQLite hardening, and session factory configuration."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from packs.banking.db.models import Base

DEFAULT_SQLITE_URL = "sqlite:///.adlc_state/sentinel_banking.sqlite"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip() or DEFAULT_SQLITE_URL


def create_db_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_database_url()
    is_sqlite = url.startswith("sqlite")
    is_memory = ":memory:" in url

    kwargs: dict[str, Any] = {"future": True}
    if is_sqlite:
        if not is_memory:
            raw_path = url.removeprefix("sqlite:///")
            if raw_path:
                Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        kwargs["connect_args"] = {"check_same_thread": False}
        if is_memory:
            kwargs["poolclass"] = StaticPool

    engine = create_engine(url, **kwargs)

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            if not is_memory:
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
