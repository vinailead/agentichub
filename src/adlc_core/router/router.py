"""3-Track Model Router: Open-Weight, Frontier, and Tiered Hybrid."""

from __future__ import annotations

import json
from collections.abc import Callable

from adlc_core.router.providers import BaseLLMProvider
from adlc_core.schemas import LLMRequest, LLMResponse, ModelTrack

ResponseValidator = Callable[[str], str | None]


class ThreeTrackRouter:
    """
    Routes requests across:
      - Track A (open_weight): Open-weight model only.
      - Track B (frontier): Frontier API model only.
      - Track C (tiered_hybrid): Open-weight first-pass; escalates to Frontier if
        confidence < threshold, JSON is malformed, or abstention/high-risk ambiguity occurs.
    """

    def __init__(
        self,
        open_weight_provider: BaseLLMProvider,
        frontier_provider: BaseLLMProvider,
        hybrid_confidence_threshold: float = 0.78,
    ) -> None:
        self.open_weight = open_weight_provider
        self.frontier = frontier_provider
        self.hybrid_confidence_threshold = hybrid_confidence_threshold

    def route(
        self,
        track: ModelTrack,
        request: LLMRequest,
        response_validator: ResponseValidator | None = None,
    ) -> LLMResponse:
        if track == ModelTrack.OPEN_WEIGHT:
            return self.open_weight.invoke(request)

        if track == ModelTrack.FRONTIER:
            return self.frontier.invoke(request)

        # Track C: Tiered Hybrid
        first_pass = self.open_weight.invoke(request)
        should_escalate, reason = self._check_escalation(
            first_pass.content, response_validator=response_validator
        )
        if not should_escalate:
            return first_pass

        second_pass = self.frontier.invoke(request)
        return LLMResponse(
            content=second_pass.content,
            model=f"{first_pass.model}->{second_pass.model}",
            provider=f"{first_pass.provider}+{second_pass.provider}",
            input_tokens=first_pass.input_tokens + second_pass.input_tokens,
            output_tokens=first_pass.output_tokens + second_pass.output_tokens,
            cached_input_tokens=first_pass.cached_input_tokens + second_pass.cached_input_tokens,
            ttft_ms=first_pass.ttft_ms,
            latency_ms=round(first_pass.latency_ms + second_pass.latency_ms, 2),
            cost_usd=round(first_pass.cost_usd + second_pass.cost_usd, 8),
            escalated=True,
            escalation_reason=reason,
            routed_models=[first_pass.model, second_pass.model],
        )

    def _check_escalation(
        self,
        raw_content: str,
        response_validator: ResponseValidator | None = None,
    ) -> tuple[bool, str | None]:
        try:
            parsed = json.loads(raw_content)
        except json.JSONDecodeError:
            return True, "malformed_json_from_open_weight"

        if response_validator is not None:
            validation_err = response_validator(raw_content)
            if validation_err is not None:
                return True, f"schema_validation_failed:{validation_err}"

        confidence = float(parsed.get("confidence", 0.0))
        if confidence < self.hybrid_confidence_threshold:
            return True, f"low_confidence({confidence:.2f}<{self.hybrid_confidence_threshold:.2f})"

        if parsed.get("abstain") is True:
            return True, "abstention_verification_by_frontier"

        risk_tier = parsed.get("risk_tier")
        disputed_amount = float(parsed.get("disputed_amount_usd", 0.0) or 0.0)
        if (
            risk_tier == "TIER_2"
            and disputed_amount >= 1000.0
            and confidence < max(self.hybrid_confidence_threshold, 0.80)
        ):
            return (
                True,
                f"high_value_tier2_verification(${disputed_amount:.2f},conf={confidence:.2f})",
            )

        return False, None
