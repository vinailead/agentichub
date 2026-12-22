"""Non-Human Identity (NHI) RBAC & RiskTier Policy Enforcer."""

from __future__ import annotations

from typing import Any

from adlc_core.schemas import NHIContext, RiskTier


class PolicyViolationError(PermissionError):
    """Raised when an agent attempts a tool call outside its NHI scopes."""


class RequiresHITLApproval(Exception):
    """Raised when a TIER_2 state-mutating action is invoked without human approval."""

    def __init__(self, tool_name: str, reason: str, proposed_action: dict[str, Any]) -> None:
        super().__init__(reason)
        self.tool_name = tool_name
        self.reason = reason
        self.proposed_action = proposed_action


class NHIPolicyEnforcer:
    """Enforces least-privilege NHI scopes and mandatory HITL gates on TIER_2 writes."""

    def authorize(
        self,
        nhi: NHIContext,
        tool_name: str,
        required_scope: str,
        risk_tier: RiskTier,
        proposed_action: dict[str, Any],
        hitl_approved: bool = False,
    ) -> None:
        if required_scope not in nhi.allowed_scopes:
            raise PolicyViolationError(
                f"NHI '{nhi.agent_id}' lacks required scope '{required_scope}' for tool '{tool_name}'."
            )

        if risk_tier == RiskTier.TIER_2 and not hitl_approved:
            raise RequiresHITLApproval(
                tool_name=tool_name,
                reason=(
                    f"Tool '{tool_name}' is classified as TIER_2 (state-mutating write) and "
                    f"requires explicit human-in-the-loop approval before execution."
                ),
                proposed_action=proposed_action,
            )
