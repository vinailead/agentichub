"""Governed Recursive Self-Improvement (RSI) module for Enterprise ADLC Core."""

from adlc_core.rsi.engine import GovernedRSIEngine, RSIConfig
from adlc_core.rsi.gate import ParetoPromotionGate
from adlc_core.rsi.harvester import FailureHarvester, HarvestSummary
from adlc_core.rsi.promoter import RSIPromotionDiff, build_rsi_diff, export_rsi_lineage
from adlc_core.rsi.proposer import BoundedMutationProposer

__all__ = [
    "BoundedMutationProposer",
    "FailureHarvester",
    "GovernedRSIEngine",
    "HarvestSummary",
    "ParetoPromotionGate",
    "RSIConfig",
    "RSIPromotionDiff",
    "build_rsi_diff",
    "export_rsi_lineage",
]
