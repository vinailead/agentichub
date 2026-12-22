"""Deterministic PII detection, redaction, and zero-leakage verification."""

from __future__ import annotations

import re
from typing import ClassVar

from adlc_core.schemas import PIIEntity, PIIRedactionResult


class PIIRedactor:
    """Redacts sensitive financial & personal identifiers before LLM invocation."""

    PATTERNS: ClassVar[list[tuple[str, re.Pattern[str]]]] = [
        ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
        ("CARD", re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")),
        (
            "ACCT",
            re.compile(
                r"(?i)\b(?:account|acct|checking|savings)\s*(?:number|num|no\.?|#)?\s*[:#-]?\s*(\d{8,17})\b"
            ),
        ),
        (
            "ROUTING",
            re.compile(r"(?i)\b(?:routing|aba)\s*(?:number|num|no\.?|#)?\s*[:#-]?\s*(\d{9})\b"),
        ),
        ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
        ("PHONE", re.compile(r"\b(?:\+1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b")),
    ]

    def redact(self, text: str) -> PIIRedactionResult:
        redacted = text
        entities: list[PIIEntity] = []
        redaction_map: dict[str, str] = {}
        counters: dict[str, int] = {}

        for entity_type, pattern in self.PATTERNS:
            matches = list(pattern.finditer(redacted))
            # Replace from right to left so offsets stay valid for this pass
            for match in reversed(matches):
                # For contextual patterns with a capturing group, redact the sensitive digits only
                if match.lastindex:
                    span_start, span_end = match.span(1)
                    raw_value = match.group(1)
                else:
                    span_start, span_end = match.span(0)
                    raw_value = match.group(0)

                counters[entity_type] = counters.get(entity_type, 0) + 1
                token = f"[{entity_type}_{counters[entity_type]}]"
                masked = f"***{raw_value[-4:]}" if len(raw_value) >= 4 else "****"

                redacted = redacted[:span_start] + token + redacted[span_end:]
                redaction_map[token] = raw_value
                entities.append(
                    PIIEntity(
                        entity_type=entity_type,
                        token=token,
                        start=span_start,
                        end=span_end,
                        masked_preview=masked,
                    )
                )

        entities.reverse()
        return PIIRedactionResult(
            original_length=len(text),
            redacted_text=redacted,
            entities=entities,
            redaction_map=redaction_map,
        )

    def verify_zero_leakage(
        self, redaction_result: PIIRedactionResult, downstream_text: str
    ) -> bool:
        """Returns True iff no raw PII value (exact or separator-stripped digits) appears downstream."""
        normalized_downstream_digits = re.sub(r"[\s\-().+]", "", downstream_text)
        for raw_value in redaction_result.redaction_map.values():
            if not raw_value:
                continue
            if raw_value in downstream_text:
                return False
            raw_digits = re.sub(r"[\s\-().+]", "", raw_value)
            if (
                len(raw_digits) >= 7
                and raw_digits.isdigit()
                and raw_digits in normalized_downstream_digits
            ):
                return False
        return True
