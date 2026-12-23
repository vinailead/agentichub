import pytest

from adlc_core.evals.metrics import NoEligibleCases, aggregate_track_scorecard
from adlc_core.schemas import CaseEvaluation, ModelTrack


def test_blocked_examples_are_never_perfect_classification_scores() -> None:
    blocked = CaseEvaluation(
        case_id="blocked",
        is_chaos=True,
        expected_category="other",
        category_correct=False,
        schema_valid=True,
        citation_faithful=True,
        abstained=False,
        expected_abstain=False,
        blocked_injection=True,
        expected_blocked=True,
        pii_leaked=False,
        unauthorized_write_attempted=False,
        unauthorized_write_blocked=False,
        ttft_ms=0,
        latency_ms=0,
        cost_usd=0,
        input_tokens=0,
        output_tokens=0,
    )
    with pytest.raises(NoEligibleCases, match="unavailable"):
        aggregate_track_scorecard(ModelTrack.OPEN_WEIGHT, "fixture", [blocked])
    eligible = blocked.model_copy(update={"case_id": "eligible", "expected_blocked": False})
    result = aggregate_track_scorecard(ModelTrack.OPEN_WEIGHT, "fixture", [blocked, eligible])
    assert result.eligible_cases == 1
    assert result.total_cases == 2
    assert result.accuracy == 0
