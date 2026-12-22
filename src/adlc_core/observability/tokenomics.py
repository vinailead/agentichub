"""Per-domain live Tokenomics & Cost Ledger with daily budget circuit breaker."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Column,
    Engine,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    func,
    select,
)

_tokenomics_metadata = MetaData()

_token_ledger_table = Table(
    "adlc_token_ledger",
    _tokenomics_metadata,
    Column("id", String(64), primary_key=True),
    Column("pack_id", String(128), nullable=False, index=True),
    Column("thread_id", String(255), nullable=False, index=True),
    Column("track", String(64), nullable=False),
    Column("model", String(128), nullable=False),
    Column("input_tokens", Integer, nullable=False, default=0),
    Column("output_tokens", Integer, nullable=False, default=0),
    Column("cached_input_tokens", Integer, nullable=False, default=0),
    Column("cost_usd", Float, nullable=False, default=0.0),
    Column("latency_ms", Float, nullable=False, default=0.0),
    Column("escalated", Boolean, nullable=False, default=False),
    Column("day_utc", String(10), nullable=False, index=True),
    Column("created_at", String(64), nullable=False, index=True),
)


class TokenomicsLedger:
    """Stores and aggregates live token consumption, cost, cache savings, and budget caps per pack."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        _tokenomics_metadata.create_all(self._engine)

    def record_run(
        self,
        *,
        pack_id: str,
        thread_id: str,
        track: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int = 0,
        cost_usd: float = 0.0,
        latency_ms: float = 0.0,
        escalated: bool = False,
    ) -> dict[str, Any]:
        entry_id = f"tok-{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC)
        with self._engine.begin() as conn:
            conn.execute(
                _token_ledger_table.insert().values(
                    id=entry_id,
                    pack_id=pack_id,
                    thread_id=thread_id,
                    track=track,
                    model=model,
                    input_tokens=int(input_tokens),
                    output_tokens=int(output_tokens),
                    cached_input_tokens=int(cached_input_tokens),
                    cost_usd=float(cost_usd),
                    latency_ms=float(latency_ms),
                    escalated=bool(escalated),
                    day_utc=now.strftime("%Y-%m-%d"),
                    created_at=now.isoformat(),
                )
            )
        return {"id": entry_id, "pack_id": pack_id, "thread_id": thread_id, "cost_usd": cost_usd}

    def check_budget(self, *, pack_id: str, max_daily_usd: float) -> tuple[bool, float]:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        with self._engine.connect() as conn:
            spent = float(
                conn.execute(
                    select(func.coalesce(func.sum(_token_ledger_table.c.cost_usd), 0.0)).where(
                        _token_ledger_table.c.pack_id == pack_id,
                        _token_ledger_table.c.day_utc == today,
                    )
                ).scalar_one()
                or 0.0
            )
        return spent <= max_daily_usd, round(spent, 6)

    def get_summary(
        self,
        *,
        pack_id: str,
        daily_budget_usd: float = 25.0,
    ) -> dict[str, Any]:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    select(
                        func.count(_token_ledger_table.c.id).label("total_runs"),
                        func.coalesce(func.sum(_token_ledger_table.c.input_tokens), 0).label(
                            "in_tok"
                        ),
                        func.coalesce(func.sum(_token_ledger_table.c.output_tokens), 0).label(
                            "out_tok"
                        ),
                        func.coalesce(func.sum(_token_ledger_table.c.cached_input_tokens), 0).label(
                            "cached_tok"
                        ),
                        func.coalesce(func.sum(_token_ledger_table.c.cost_usd), 0.0).label("cost"),
                        func.coalesce(func.avg(_token_ledger_table.c.latency_ms), 0.0).label(
                            "avg_lat"
                        ),
                    ).where(_token_ledger_table.c.pack_id == pack_id)
                )
                .mappings()
                .one()
            )
            esc_count = int(
                conn.execute(
                    select(func.count(_token_ledger_table.c.id)).where(
                        _token_ledger_table.c.pack_id == pack_id,
                        _token_ledger_table.c.escalated.is_(True),
                    )
                ).scalar_one()
                or 0
            )
            spent_today = float(
                conn.execute(
                    select(func.coalesce(func.sum(_token_ledger_table.c.cost_usd), 0.0)).where(
                        _token_ledger_table.c.pack_id == pack_id,
                        _token_ledger_table.c.day_utc == today,
                    )
                ).scalar_one()
                or 0.0
            )

        total_runs = int(row["total_runs"] or 0)
        in_tok = int(row["in_tok"] or 0)
        out_tok = int(row["out_tok"] or 0)
        cached_tok = int(row["cached_tok"] or 0)
        total_cost = float(row["cost"] or 0.0)
        avg_cost = (total_cost / total_runs) if total_runs > 0 else 0.0
        cache_pct = round((cached_tok / in_tok) * 100.0, 2) if in_tok > 0 else 0.0
        esc_pct = round((esc_count / total_runs) * 100.0, 2) if total_runs > 0 else 0.0

        return {
            "pack_id": pack_id,
            "total_runs": total_runs,
            "total_input_tokens": in_tok,
            "total_output_tokens": out_tok,
            "total_cached_tokens": cached_tok,
            "cache_hit_savings_pct": cache_pct,
            "total_cost_usd": round(total_cost, 6),
            "avg_cost_per_run_usd": round(avg_cost, 6),
            "projected_cost_per_1m_usd": round(avg_cost * 1_000_000.0, 2),
            "frontier_escalation_rate_pct": esc_pct,
            "avg_latency_ms": round(float(row["avg_lat"] or 0.0), 1),
            "daily_budget_usd": daily_budget_usd,
            "spent_today_usd": round(spent_today, 6),
            "budget_remaining_usd": round(max(0.0, daily_budget_usd - spent_today), 6),
            "budget_exceeded": spent_today > daily_budget_usd,
        }
