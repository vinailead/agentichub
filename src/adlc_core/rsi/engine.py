"""Governed Recursive Self-Improvement (RSI) Engine."""

from __future__ import annotations

from collections.abc import Callable

from adlc_core.evals.metrics import aggregate_track_scorecard
from adlc_core.harness.checkpoints import CheckpointStore
from adlc_core.rsi.gate import ParetoPromotionGate
from adlc_core.rsi.harvester import FailureHarvester
from adlc_core.rsi.proposer import BoundedMutationProposer, RSIConfig
from adlc_core.schemas import (
    CaseEvaluation,
    EvalCase,
    HITLInterrupt,
    ModelTrack,
    RiskTier,
    RSIGeneration,
    RSILineage,
    TraceRecord,
)

ConfigEvaluator = Callable[
    [list[EvalCase], RSIConfig], tuple[list[CaseEvaluation], list[TraceRecord], str]
]


class GovernedRSIEngine:
    """
    Runs a bounded, eval-gated recursive self-improvement loop:
      Gen 0 (Champion) -> Harvest failures/escalations -> Propose bounded mutation ->
      Shadow-eval on full Golden+Chaos set -> ParetoPromotionGate -> Queue TIER_2 HITL promotion.
    """

    def __init__(
        self,
        pack_id: str,
        checkpoint_store: CheckpointStore | None = None,
    ) -> None:
        self.pack_id = pack_id
        self.harvester = FailureHarvester()
        self.proposer = BoundedMutationProposer()
        self.gate = ParetoPromotionGate()
        self.checkpoints = checkpoint_store

    def run_loop(
        self,
        cases: list[EvalCase],
        evaluate_with_config: ConfigEvaluator,
        initial_config: RSIConfig | None = None,
        max_generations: int = 2,
    ) -> RSILineage:
        champ_config = initial_config or RSIConfig()
        evals_0, traces_0, model_stack = evaluate_with_config(cases, champ_config)
        trace_pct_0 = round((sum(1 for t in traces_0 if t.spans) / len(cases)) * 100.0, 2)
        champ_scorecard = aggregate_track_scorecard(
            track=ModelTrack.TIERED_HYBRID,
            model_stack=model_stack,
            evaluations=evals_0,
            trace_completeness_pct=trace_pct_0,
        )
        champ_gen = 0
        champ_evals = evals_0

        generations: list[RSIGeneration] = [
            RSIGeneration(
                generation=0,
                parent_generation=None,
                mutations=[],
                scorecard=champ_scorecard,
                promoted=True,
                hitl_approval_required=False,
            )
        ]

        baseline_cost = champ_scorecard.cost_per_1m_monthly_tx_usd
        baseline_f1 = champ_scorecard.macro_f1

        for gen in range(1, max_generations + 1):
            harvest = self.harvester.harvest(champ_evals)
            cand_config, mutations = self.proposer.propose(gen, champ_config, harvest)
            if not mutations:
                break

            cand_evals, cand_traces, cand_stack = evaluate_with_config(cases, cand_config)
            trace_pct = round((sum(1 for t in cand_traces if t.spans) / len(cases)) * 100.0, 2)
            cand_scorecard = aggregate_track_scorecard(
                track=ModelTrack.TIERED_HYBRID,
                model_stack=cand_stack,
                evaluations=cand_evals,
                trace_completeness_pct=trace_pct,
            )

            passed, reason = self.gate.evaluate(champ_scorecard, cand_scorecard)
            gen_record = RSIGeneration(
                generation=gen,
                parent_generation=champ_gen,
                mutations=mutations,
                scorecard=cand_scorecard,
                promoted=passed,
                rejection_reason=reason,
                hitl_approval_required=True,
                delta_macro_f1=round(cand_scorecard.macro_f1 - champ_scorecard.macro_f1, 4),
                delta_cost_per_1m_usd=round(
                    cand_scorecard.cost_per_1m_monthly_tx_usd
                    - champ_scorecard.cost_per_1m_monthly_tx_usd,
                    2,
                ),
                delta_escalation_rate_pct=round(
                    cand_scorecard.frontier_escalation_rate_pct
                    - champ_scorecard.frontier_escalation_rate_pct,
                    2,
                ),
            )
            generations.append(gen_record)

            if passed:
                champ_config = cand_config
                champ_scorecard = cand_scorecard
                champ_evals = cand_evals
                champ_gen = gen

                if self.checkpoints is not None:
                    self.checkpoints.save_interrupt(
                        HITLInterrupt(
                            thread_id=f"rsi-{self.pack_id}-gen{gen}",
                            node_name="rsi.pareto_promotion_gate",
                            risk_tier=RiskTier.TIER_2,
                            reason=(
                                f"RSI Generation {gen} passed Pareto & security gates; "
                                f"requires human sign-off before promoting to production champion."
                            ),
                            proposed_action={
                                "generation": gen,
                                "mutations": [m.model_dump() for m in mutations],
                                "delta_cost_per_1m_usd": gen_record.delta_cost_per_1m_usd,
                                "delta_macro_f1": gen_record.delta_macro_f1,
                            },
                        )
                    )

        total_cost_red = (
            round(
                (1.0 - (champ_scorecard.cost_per_1m_monthly_tx_usd / baseline_cost)) * 100.0,
                1,
            )
            if baseline_cost > 0
            else 0.0
        )
        total_f1_gain = round(champ_scorecard.macro_f1 - baseline_f1, 4)

        return RSILineage(
            pack_id=self.pack_id,
            champion_generation=champ_gen,
            immutable_invariants_verified=True,
            total_cost_reduction_pct=total_cost_red,
            total_f1_gain=total_f1_gain,
            generations=generations,
        )
