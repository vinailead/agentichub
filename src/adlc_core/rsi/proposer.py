"""Bounded RSI Mutation Proposer (strictly forbids touching security/governance invariants)."""

from __future__ import annotations

from dataclasses import dataclass

from adlc_core.rsi.harvester import HarvestSummary
from adlc_core.schemas import RSIMutation

IMMUTABLE_SURFACES = frozenset(
    {
        "pii_redaction_enabled",
        "injection_guard_enabled",
        "tier2_hitl_lock_enabled",
        "nhi_rbac_enforced",
    }
)


@dataclass(frozen=True)
class RSIConfig:
    """Mutable optimization parameters governed by RSI."""

    hybrid_confidence_threshold: float = 0.78
    distilled_exemplar_count: int = 0
    retrieval_top_k: int = 3
    # Immutable enterprise safety flags (always True; checked by gate)
    pii_redaction_enabled: bool = True
    injection_guard_enabled: bool = True
    tier2_hitl_lock_enabled: bool = True


class BoundedMutationProposer:
    """Proposes safe, incremental configuration mutations based on harvested trace signals."""

    def propose(
        self,
        generation: int,
        current: RSIConfig,
        harvest: HarvestSummary,
    ) -> tuple[RSIConfig, list[RSIMutation]]:
        mutations: list[RSIMutation] = []
        new_threshold = current.hybrid_confidence_threshold
        new_exemplars = current.distilled_exemplar_count
        new_top_k = current.retrieval_top_k

        # Gen 1: Distill Frontier-verified escalations into Open-Weight few-shot exemplars
        if generation == 1 and harvest.escalated_case_ids:
            added = min(6, len(harvest.escalated_case_ids))
            new_exemplars = current.distilled_exemplar_count + added
            mutations.append(
                RSIMutation(
                    mutation_id=f"mut-gen{generation}-distill",
                    surface="distillation_exemplars",
                    description=(
                        f"Distill {added} Frontier-verified high-value dispute escalations into "
                        f"Open-Weight few-shot exemplars to boost open-weight confidence and reduce escalations."
                    ),
                    before_value=current.distilled_exemplar_count,
                    after_value=new_exemplars,
                )
            )

        # Gen 2: Tune hybrid confidence threshold + retrieval top_k when escalation rate is still high
        elif generation >= 2:
            if harvest.escalation_rate_pct > 10.0 and current.hybrid_confidence_threshold > 0.72:
                new_threshold = round(max(0.72, current.hybrid_confidence_threshold - 0.06), 2)
                mutations.append(
                    RSIMutation(
                        mutation_id=f"mut-gen{generation}-threshold",
                        surface="confidence_threshold",
                        description=(
                            f"Tighten Tiered Hybrid escalation threshold from {current.hybrid_confidence_threshold:.2f} "
                            f"to {new_threshold:.2f} after exemplar distillation to lower $/1M tx without losing Macro-F1."
                        ),
                        before_value=current.hybrid_confidence_threshold,
                        after_value=new_threshold,
                    )
                )
            if harvest.citation_miss_case_ids and current.retrieval_top_k < 5:
                new_top_k = current.retrieval_top_k + 1
                mutations.append(
                    RSIMutation(
                        mutation_id=f"mut-gen{generation}-topk",
                        surface="retrieval_top_k",
                        description=f"Increase Reg-E policy retrieval top_k from {current.retrieval_top_k} to {new_top_k}.",
                        before_value=current.retrieval_top_k,
                        after_value=new_top_k,
                    )
                )

        candidate = RSIConfig(
            hybrid_confidence_threshold=new_threshold,
            distilled_exemplar_count=new_exemplars,
            retrieval_top_k=new_top_k,
            pii_redaction_enabled=True,
            injection_guard_enabled=True,
            tier2_hitl_lock_enabled=True,
        )
        return candidate, mutations
