"""Offline unit tests for FDE discovery, master consultation, BYOK, and safe exports."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from adlc_core.api import create_app
from adlc_core.evals.exporter import export_benchmark_report
from adlc_core.router.byok import list_provider_specs
from adlc_core.schemas import BenchmarkReport
from agents.master_consultant import ConsultationRequest, run_master_consultation
from agents.spec_discovery import (
    DiscoveryResumeRequest,
    DiscoveryStartRequest,
    resume_spec_discovery,
    start_spec_discovery,
)


@pytest.mark.parametrize(
    ("description", "expected_slug"),
    [
        ("Banking Reg-E card dispute and CFPB triage", "banking"),
        ("Telecom call transcript QA and churn risk", "telecom"),
        ("Insurance FNOL claim coverage verification", "insurance"),
        ("Retail returns and refund exception triage", "retail"),
        ("Marketing campaign compliance claim review", "marketing"),
    ],
)
def test_master_consultant_routes_to_live_packs(description: str, expected_slug: str) -> None:
    """Ensure consultation routes strictly to the 5 live benchmarked domain packs."""
    req = ConsultationRequest(workflow_description=description, monthly_volume=5000)
    resp = run_master_consultation(req)
    assert resp.recommended_use_case_slug == expected_slug
    assert resp.cost_estimate.hybrid_tiered_monthly_usd >= 0.0


def test_master_consultant_skips_ai_for_deterministic_rules() -> None:
    """Structured rule-based workflows must recommend deterministic software."""
    req = ConsultationRequest(
        workflow_description="Simple CSV reconciliation with fixed rules",
        is_rule_based_structured=True,
    )
    resp = run_master_consultation(req)
    assert resp.funding_gate == "SKIP_AI_SOFTWARE"
    assert resp.build_vs_buy == "DETERMINISTIC_SOFTWARE"


def test_spec_discovery_two_pass_roundtrip() -> None:
    """Pass 1 pauses on interrupt(); Pass 2 resumes and emits spec.md + eval_set.json."""
    start_resp = start_spec_discovery(
        DiscoveryStartRequest(
            workflow_requirement=(
                "Triage regulated banking disputes with PII redaction, "
                "deterministic Reg-E deadlines, and HITL approval over $1,000."
            ),
            monthly_volume=10000,
            data_sensitivity="regulated_pii",
        )
    )
    assert start_resp.status == "awaiting_clarification"
    assert len(start_resp.blocking_questions) >= 1

    resume_resp = resume_spec_discovery(
        DiscoveryResumeRequest(
            thread_id=start_resp.thread_id,
            answers={},
            use_assumptions_for_blank=True,
        )
    )
    assert resume_resp.status == "completed"
    assert resume_resp.pack is not None
    assert "spec.md" in resume_resp.pack.spec_markdown or len(resume_resp.pack.spec_markdown) > 50
    assert len(resume_resp.pack.eval_set_json) > 20


def test_spec_discovery_unknown_thread_raises_key_error() -> None:
    """Resuming an unknown discovery thread fails fast with KeyError."""
    with pytest.raises(KeyError):
        resume_spec_discovery(DiscoveryResumeRequest(thread_id="disc-does-not-exist", answers={}))


def test_api_discovery_and_byok_endpoints(tmp_path: Path) -> None:
    """Exercise /api/providers, /api/master/consult, and /api/discovery/* end-to-end."""
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        checkpoint_db_path=str(tmp_path / "checkpoints.sqlite"),
        seed_db=False,
    )
    with TestClient(app) as client:
        providers_resp = client.get("/api/providers")
        assert providers_resp.status_code == 200
        assert len(providers_resp.json()["providers"]) == len(list_provider_specs())

        # Invalid payload must return HTTP 422 via strict Pydantic model binding
        bad_consult = client.post("/api/master/consult", json={"monthly_volume": -5})
        assert bad_consult.status_code == 422

        # Unknown thread_id must return HTTP 404
        missing_thread = client.post(
            "/api/discovery/resume",
            json={"thread_id": "disc-missing", "answers": {}},
        )
        assert missing_thread.status_code == 404

        start = client.post(
            "/api/discovery/start",
            json={
                "workflow_requirement": (
                    "Automate telecom call QA scoring with CPNI masking and "
                    "supervisor approval for retention credits."
                ),
                "monthly_volume": 3000,
                "data_sensitivity": "regulated_pii",
            },
        )
        assert start.status_code == 200
        thread_id = start.json()["thread_id"]

        resumed = client.post(
            "/api/discovery/resume",
            json={"thread_id": thread_id, "answers": {}, "use_assumptions_for_blank": True},
        )
        assert resumed.status_code == 200
        assert resumed.json()["status"] == "completed"


def test_export_benchmark_report_skips_portfolio_when_none(tmp_path: Path) -> None:
    """Passing portfolio_dir=None must only write to local_output_dir."""
    sample_path = Path("artifacts/benchmarks/banking.json")
    report = BenchmarkReport.model_validate_json(sample_path.read_text(encoding="utf-8"))
    out_dir = tmp_path / "local_out"

    written = export_benchmark_report(
        report=report,
        local_output_dir=out_dir,
        portfolio_dir=None,
    )
    assert written == [out_dir / "banking.json"]
    assert (out_dir / "banking.json").exists()
