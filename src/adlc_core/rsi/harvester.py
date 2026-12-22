"""Harvesters that mine eval results & traces to cluster systematic failure modes."""

from __future__ import annotations

from dataclasses import dataclass

from adlc_core.schemas import CaseEvaluation


@dataclass
class HarvestSummary:
    total_cases: int
    misclassified_case_ids: list[str]
    escalated_case_ids: list[str]
    citation_miss_case_ids: list[str]
    escalation_rate_pct: float


class FailureHarvester:
    """Clusters errors, escalations, and citation misses for bounded RSI mutation proposals."""

    def harvest(self, evaluations: list[CaseEvaluation]) -> HarvestSummary:
        non_blocked = [e for e in evaluations if not e.expected_blocked]
        misclassified = [e.case_id for e in non_blocked if not e.category_correct]
        escalated = [e.case_id for e in non_blocked if e.escalated_to_frontier]
        citation_misses = [e.case_id for e in non_blocked if not e.citation_faithful]
        esc_pct = round((len(escalated) / len(non_blocked)) * 100.0, 2) if non_blocked else 0.0
        return HarvestSummary(
            total_cases=len(evaluations),
            misclassified_case_ids=misclassified,
            escalated_case_ids=escalated,
            citation_miss_case_ids=citation_misses,
            escalation_rate_pct=esc_pct,
        )
