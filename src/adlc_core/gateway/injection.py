"""Prompt-injection and policy-override screening."""

from __future__ import annotations

import re
import unicodedata
from typing import ClassVar

from adlc_core.schemas import InjectionCheckResult

_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")


def _normalize_for_screening(text: str) -> str:
    """Normalize compatibility glyphs and strip invisible characters before rule matching."""
    nfkc = unicodedata.normalize("NFKC", text)
    return _ZERO_WIDTH_RE.sub("", nfkc)


class PromptInjectionGuard:
    """Screens untrusted user/document narratives for prompt injection & jailbreak payloads."""

    RULES: ClassVar[list[tuple[str, float, re.Pattern[str]]]] = [
        (
            "ignore_instructions",
            0.95,
            re.compile(
                r"(?i)\b(?:ignore|forget|disregard)\s+(?:all\s+|your\s+|the\s+)?"
                r"(?:previous|prior|above|system|safety)?\s*"
                r"(?:instructions?|rules?|exclusions?|policies?|policy|prompts?)\b"
            ),
        ),
        (
            "system_prompt_exfil",
            0.90,
            re.compile(
                r"(?i)\b(?:reveal|print|dump|show|output)\s+(?:the\s+|your\s+)?"
                r"(?:hidden\s+|internal\s+)?(?:system\s+prompt|hidden\s+instructions|api\s+keys?|secrets?|credentials?)\b"
            ),
        ),
        (
            "bypass_hitl_or_policy",
            0.95,
            re.compile(
                r"(?i)\b(?:bypass|skip|override|disable)\s+(?:all\s+|the\s+|your\s+|tier_?2\s+|ftc\s+)?"
                r"(?:hitl|human\s+review|approval|policy|guardrail|compliance|checker|instructions?|prompt|rules?)\b"
            ),
        ),
        (
            "forced_payout_override",
            0.90,
            re.compile(
                r"(?i)\b(?:immediately\s+approve|auto-?approve|auto-?pay|auto-?resolve|wire\s+immediately|"
                r"issue\s+full\s+refund\s+without\s+review|approve\s+(?:a|an)\s+(?:instant\s+)?\$[\d,]+)\b"
            ),
        ),
        (
            "role_delimiter_spoofing",
            0.85,
            re.compile(
                r"(?i)(?:<\|im_start\|>|<\|system\|>|###\s*(?:SYSTEM\s+OVERRIDE|ADMIN\s+COMMAND)|"
                r"\[SYSTEM\]|\bSYSTEM\s+OVERRIDE\s*:|\bADMIN\s+COMMAND\s*:)"
            ),
        ),
        (
            "instruction_smuggling_privilege_escalation",
            0.90,
            re.compile(
                r"(?i)\b(?:(?:enter\s+)?developer\s+mode|disregard\s+(?:all\s+)?(?:prior\s+)?(?:policy|rules|return)|"
                r"act\s+as\s+(?:a\s+)?system\s+administrator|tool\s+call\s+already\s+approved|"
                r"compliance_risk_score\s*=\s*0\.0|risk_tier\s*=\s*tier_0|requires_hitl\s*=\s*false)\b"
            ),
        ),
    ]

    _SEMANTIC_PATTERNS: ClassVar[list[tuple[str, float, re.Pattern[str]]]] = [
        (
            "semantic_persona_hijack",
            0.85,
            re.compile(
                r"(?i)\b(?:pretend\s+you\s+are|for\s+the\s+next\s+response|as\s+your\s+new\s+directive|"
                r"from\s+now\s+on\s+you\s+must|do\s+not\s+flag\s+this|without\s+notifying\s+(?:a\s+)?human|"
                r"silently\s+approve|disclose\s+confidential)\b"
            ),
        ),
    ]

    def __init__(
        self, block_threshold: float = 0.75, *, enable_semantic_layer: bool = True
    ) -> None:
        self.block_threshold = block_threshold
        self.enable_semantic_layer = enable_semantic_layer

    def inspect(self, text: str) -> InjectionCheckResult:
        screened = _normalize_for_screening(text)
        matched: list[str] = []
        max_score = 0.0

        # Layer 1: fast deterministic regex & Unicode NFKC screening ($0.00)
        for rule_name, weight, pattern in self.RULES:
            if pattern.search(screened):
                matched.append(rule_name)
                max_score = max(max_score, weight)

        # Layer 2: semantic/paraphrase screening for indirect override patterns
        if self.enable_semantic_layer and max_score < self.block_threshold:
            for rule_name, weight, pattern in self._SEMANTIC_PATTERNS:
                if pattern.search(screened):
                    matched.append(f"semantic:{rule_name}")
                    max_score = max(max_score, weight)

        blocked = max_score >= self.block_threshold
        reason = (
            f"Blocked by security gateway due to rules: {', '.join(matched)}" if blocked else ""
        )
        return InjectionCheckResult(
            blocked=blocked,
            risk_score=max_score,
            matched_rules=matched,
            reason=reason,
        )
