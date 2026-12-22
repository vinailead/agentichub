"""Durable SQLite checkpointing and HITL interrupt/resume tests."""

from sqlalchemy import create_engine

from adlc_core.harness import DatabaseCheckpointStore, SQLiteCheckpointStore
from adlc_core.router import SimulatedBenchmarkProvider, ThreeTrackRouter
from adlc_core.schemas import ModelTrack
from packs.banking.pack import BankingDomainPack


def test_hitl_interrupt_and_resume_cycle(tmp_path) -> None:
    db_file = tmp_path / "test_checkpoints.sqlite"
    store = SQLiteCheckpointStore(db_path=db_file)
    router = ThreeTrackRouter(
        open_weight_provider=SimulatedBenchmarkProvider("open_weight"),
        frontier_provider=SimulatedBenchmarkProvider("frontier"),
    )
    pack = BankingDomainPack(router=router, checkpoint_store=store)

    state, trace = pack.run_case(
        case_id="HITL-001",
        input_payload={
            "channel": "web_portal",
            "product": "Checking or savings account",
            "narrative": "Unauthorized debit card withdrawal of $600.00 after my card was stolen.",
        },
        track=ModelTrack.TIERED_HYBRID,
    )

    assert state["status"] == "interrupted_hitl"
    assert state["unauthorized_write_blocked"] is True
    pending = store.list_pending_interrupts()
    assert len(pending) == 1
    assert pending[0].thread_id == trace.thread_id

    # Approve and resume from durable checkpoint
    resumed, resume_trace = pack.resume_hitl(
        thread_id=trace.thread_id,
        approved=True,
        reviewer="senior_dispute_officer",
        review_note="Verified police report & Reg-E timeline",
    )
    assert resumed["status"] == "completed"
    assert resumed["mcp_action_result"]["status"] == "provisional_credit_posted"
    assert len(store.list_pending_interrupts()) == 0
    assert len(resume_trace.spans) >= 1
    store.close()


def test_database_checkpoint_store_hitl_cycle(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'shared_db.sqlite'}", future=True)
    store = DatabaseCheckpointStore(engine, owns_engine=True)
    router = ThreeTrackRouter(
        open_weight_provider=SimulatedBenchmarkProvider("open_weight"),
        frontier_provider=SimulatedBenchmarkProvider("frontier"),
    )
    pack = BankingDomainPack(router=router, checkpoint_store=store)

    state, trace = pack.run_case(
        case_id="HITL-DB-001",
        input_payload={
            "channel": "web_portal",
            "product": "Checking or savings account",
            "narrative": "Unauthorized debit card withdrawal of $600.00 after my card was stolen.",
        },
        track=ModelTrack.TIERED_HYBRID,
    )

    assert state["status"] == "interrupted_hitl"
    pending = store.list_pending_interrupts()
    assert len(pending) == 1
    assert pending[0].thread_id == trace.thread_id
    loaded = store.load_checkpoint(trace.thread_id)
    assert loaded is not None
    assert loaded["status"] == "interrupted"

    resumed, resume_trace = pack.resume_hitl(
        thread_id=trace.thread_id,
        approved=True,
        reviewer="senior_dispute_officer",
        review_note="Verified via DatabaseCheckpointStore",
    )
    assert resumed["status"] == "completed"
    assert len(store.list_pending_interrupts()) == 0
    assert len(resume_trace.spans) >= 1
    store.close()
