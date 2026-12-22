"""MCP-style tool registry with least-privilege NHI RBAC enforcement."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from adlc_core.gateway.rbac import NHIPolicyEnforcer
from adlc_core.schemas import NHIContext, RiskTier


@dataclass(frozen=True)
class MCPTool:
    name: str
    description: str
    risk_tier: RiskTier
    required_scope: str
    handler: Callable[[dict[str, Any]], dict[str, Any]]


class MCPToolRegistry:
    """Registers domain tools and enforces NHI scopes + TIER_2 HITL locks on every call."""

    def __init__(self, enforcer: NHIPolicyEnforcer | None = None) -> None:
        self._tools: dict[str, MCPTool] = {}
        self._enforcer = enforcer or NHIPolicyEnforcer()

    def register(self, tool: MCPTool) -> None:
        self._tools[tool.name] = tool

    def list_tools(self) -> list[MCPTool]:
        return list(self._tools.values())

    def invoke(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        nhi: NHIContext,
        hitl_approved: bool = False,
    ) -> dict[str, Any]:
        if tool_name not in self._tools:
            raise KeyError(f"Unknown MCP tool: '{tool_name}'")
        tool = self._tools[tool_name]
        self._enforcer.authorize(
            nhi=nhi,
            tool_name=tool.name,
            required_scope=tool.required_scope,
            risk_tier=tool.risk_tier,
            proposed_action={"tool": tool.name, "arguments": arguments},
            hitl_approved=hitl_approved,
        )
        return tool.handler(arguments)
