"""Unified LLM provider adapters (OpenAI-compatible, Anthropic, Gemini, and Simulated CI)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

from adlc_core.router.pricing import calculate_cost_usd
from adlc_core.schemas import LLMRequest, LLMResponse

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
REPO_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"
_RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
_RETRY_BACKOFF_SECONDS = (0.5, 1.5)


def _prompt_caching_enabled(request: LLMRequest) -> bool:
    """Resolves whether prompt caching should be sent (request flag overrides ADLC_PROMPT_CACHING)."""
    if request.enable_prompt_caching is not None:
        return request.enable_prompt_caching
    raw = os.getenv("ADLC_PROMPT_CACHING", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _build_cache_control(cache_ttl: str = "5m") -> dict[str, str]:
    control: dict[str, str] = {"type": "ephemeral"}
    if cache_ttl == "1h":
        control["ttl"] = "1h"
    return control


def _uses_explicit_cache_blocks(base_url: str, model: str) -> bool:
    """OpenRouter Anthropic and Gemini routes support explicit cache_control content blocks."""
    if "openrouter.ai" not in base_url:
        return False
    lower_model = model.lower()
    return lower_model.startswith("anthropic/") or lower_model.startswith("google/")


def _extract_json_object(raw: str) -> str:
    """Strips markdown fences and isolates the outermost balanced JSON object."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    start = text.find("{")
    if start == -1:
        return text
    depth = 0
    in_string = False
    escaped = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return text[start:]


def _post_with_retry(
    send: Callable[[], httpx.Response],
) -> httpx.Response:
    """Executes an HTTP POST with bounded exponential backoff on transient upstream failures."""
    last_exc: Exception | None = None
    for attempt in range(len(_RETRY_BACKOFF_SECONDS) + 1):
        try:
            resp = send()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt >= len(_RETRY_BACKOFF_SECONDS):
                raise
            time.sleep(_RETRY_BACKOFF_SECONDS[attempt])
            continue
        if resp.status_code in _RETRYABLE_STATUS_CODES and attempt < len(_RETRY_BACKOFF_SECONDS):
            time.sleep(_RETRY_BACKOFF_SECONDS[attempt])
            continue
        return resp
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Retry loop exhausted without response")


class BaseLLMProvider(ABC):
    """Common interface for all live and simulated model providers."""

    def __init__(self, model: str, provider_name: str) -> None:
        self.model = model
        self.provider_name = provider_name

    @abstractmethod
    def invoke(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError

    def close(self) -> None:
        """Releases any persistent underlying HTTP connections."""
        return None


class OpenAICompatibleProvider(BaseLLMProvider):
    """Works with OpenAI, OpenRouter, Groq, Fireworks, Together, vLLM, and Ollama."""

    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        provider_name: str = "openai_compatible",
        timeout_s: float = 45.0,
    ) -> None:
        super().__init__(model=model, provider_name=provider_name)
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self._client = httpx.Client(
            timeout=timeout_s,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )

    def close(self) -> None:
        self._client.close()

    def invoke(self, request: LLMRequest) -> LLMResponse:
        caching_on = _prompt_caching_enabled(request)
        explicit_blocks = caching_on and _uses_explicit_cache_blocks(self.base_url, self.model)
        cache_control = _build_cache_control(request.cache_ttl)

        system_content: str | list[dict[str, Any]]
        user_content: str | list[dict[str, Any]]
        if explicit_blocks:
            system_content = [
                {
                    "type": "text",
                    "text": request.system_prompt,
                    "cache_control": cache_control,
                }
            ]
            if request.cached_prefix:
                user_content = [
                    {
                        "type": "text",
                        "text": request.cached_prefix,
                        "cache_control": cache_control,
                    },
                    {"type": "text", "text": request.user_prompt},
                ]
            else:
                user_content = request.user_prompt
        else:
            system_content = request.system_prompt
            user_content = (
                f"{request.cached_prefix}\n\n{request.user_prompt}"
                if request.cached_prefix
                else request.user_prompt
            )

        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_content},
            ],
        }
        if request.response_format == "json":
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if "openrouter.ai" in self.base_url:
            headers["HTTP-Referer"] = "https://vinothnataraj.com"
            headers["X-Title"] = "Enterprise ADLC Lab"

        url = f"{self.base_url}/chat/completions"
        t0 = time.perf_counter()
        resp = _post_with_retry(lambda: self._client.post(url, headers=headers, json=payload))
        if (
            resp.status_code >= 400
            and resp.status_code not in _RETRYABLE_STATUS_CODES
            and explicit_blocks
        ):
            # Fallback to plain string messages if upstream route rejects cache_control blocks.
            payload["messages"] = [
                {"role": "system", "content": request.system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"{request.cached_prefix}\n\n{request.user_prompt}"
                        if request.cached_prefix
                        else request.user_prompt
                    ),
                },
            ]
            resp = _post_with_retry(lambda: self._client.post(url, headers=headers, json=payload))
        if (
            resp.status_code >= 400
            and resp.status_code not in _RETRYABLE_STATUS_CODES
            and request.response_format == "json"
        ):
            payload.pop("response_format", None)
            resp = _post_with_retry(lambda: self._client.post(url, headers=headers, json=payload))
        resp.raise_for_status()
        data = resp.json()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        raw_content = str(data["choices"][0]["message"]["content"] or "")
        content = (
            _extract_json_object(raw_content)
            if request.response_format == "json"
            else raw_content.strip()
        )
        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))
        cached_tok = int(
            (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
            or usage.get("cache_read_input_tokens")
            or 0
        )

        reported_cost = usage.get("cost")
        cost_usd = (
            round(float(reported_cost), 8)
            if reported_cost is not None
            else calculate_cost_usd(self.model, in_tok, out_tok, cached_tok)
        )

        return LLMResponse(
            content=content,
            model=self.model,
            provider=self.provider_name,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cached_input_tokens=cached_tok,
            ttft_ms=round(elapsed_ms * 0.25, 2),
            latency_ms=round(elapsed_ms, 2),
            cost_usd=cost_usd,
            routed_models=[self.model],
        )


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Messages API adapter."""

    def __init__(self, model: str, api_key: str, timeout_s: float = 45.0) -> None:
        super().__init__(model=model, provider_name="anthropic")
        self.api_key = api_key
        self.timeout_s = timeout_s
        self._client = httpx.Client(
            timeout=timeout_s,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )

    def close(self) -> None:
        self._client.close()

    def invoke(self, request: LLMRequest) -> LLMResponse:
        caching_on = _prompt_caching_enabled(request)
        cache_control = _build_cache_control(request.cache_ttl)
        system_field: str | list[dict[str, Any]] = (
            [
                {
                    "type": "text",
                    "text": request.system_prompt,
                    "cache_control": cache_control,
                }
            ]
            if caching_on
            else request.system_prompt
        )
        user_field: str | list[dict[str, Any]]
        if caching_on and request.cached_prefix:
            user_field = [
                {
                    "type": "text",
                    "text": request.cached_prefix,
                    "cache_control": cache_control,
                },
                {"type": "text", "text": request.user_prompt},
            ]
        else:
            user_field = (
                f"{request.cached_prefix}\n\n{request.user_prompt}"
                if request.cached_prefix
                else request.user_prompt
            )

        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "system": system_field,
            "messages": [{"role": "user", "content": user_field}],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        if caching_on and request.cache_ttl == "1h":
            headers["anthropic-beta"] = "extended-cache-ttl-2025-04-11"
        t0 = time.perf_counter()
        resp = _post_with_retry(
            lambda: self._client.post(
                "https://api.anthropic.com/v1/messages", headers=headers, json=payload
            )
        )
        resp.raise_for_status()
        data = resp.json()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        content = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        if request.response_format == "json":
            content = _extract_json_object(content)
        usage = data.get("usage", {})
        in_tok = int(usage.get("input_tokens", 0))
        out_tok = int(usage.get("output_tokens", 0))
        cached_tok = int(usage.get("cache_read_input_tokens", 0))

        return LLMResponse(
            content=content,
            model=self.model,
            provider=self.provider_name,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cached_input_tokens=cached_tok,
            ttft_ms=round(elapsed_ms * 0.28, 2),
            latency_ms=round(elapsed_ms, 2),
            cost_usd=calculate_cost_usd(self.model, in_tok, out_tok, cached_tok),
            routed_models=[self.model],
        )


class GeminiProvider(BaseLLMProvider):
    """Google Gemini REST API adapter."""

    def __init__(self, model: str, api_key: str, timeout_s: float = 45.0) -> None:
        super().__init__(model=model, provider_name="gemini")
        self.api_key = api_key
        self.timeout_s = timeout_s
        self._client = httpx.Client(
            timeout=timeout_s,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )

    def close(self) -> None:
        self._client.close()

    def invoke(self, request: LLMRequest) -> LLMResponse:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload: dict[str, Any] = {
            "system_instruction": {"parts": [{"text": request.system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": request.user_prompt}]}],
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_tokens,
            },
        }
        if request.response_format == "json":
            payload["generationConfig"]["responseMimeType"] = "application/json"

        t0 = time.perf_counter()
        resp = _post_with_retry(lambda: self._client.post(url, json=payload))
        resp.raise_for_status()
        data = resp.json()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        content = str(data["candidates"][0]["content"]["parts"][0]["text"])
        if request.response_format == "json":
            content = _extract_json_object(content)
        usage = data.get("usageMetadata", {})
        in_tok = int(usage.get("promptTokenCount", 0))
        out_tok = int(usage.get("candidatesTokenCount", 0))
        cached_tok = int(usage.get("cachedContentTokenCount", 0))

        return LLMResponse(
            content=content,
            model=self.model,
            provider=self.provider_name,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cached_input_tokens=cached_tok,
            ttft_ms=round(elapsed_ms * 0.25, 2),
            latency_ms=round(elapsed_ms, 2),
            cost_usd=calculate_cost_usd(self.model, in_tok, out_tok, cached_tok),
            routed_models=[self.model],
        )


class SimulatedBenchmarkProvider(BaseLLMProvider):
    """
    Deterministic offline provider for CI, local dev, and harness verification.
    Explicitly tagged as provider='simulated_mock' so live vs mock runs are never conflated.
    Models realistic Open-Weight vs Frontier accuracy/confidence/latency differences on hard edge cases.
    """

    def __init__(self, tier: str = "open_weight") -> None:
        if tier == "frontier":
            super().__init__(model="mock-frontier-pro", provider_name="simulated_mock")
        else:
            super().__init__(model="mock-open-weight-70b", provider_name="simulated_mock")
        self.tier = tier

    def invoke(self, request: LLMRequest) -> LLMResponse:
        if request.metadata.get("role") == "compliance_checker":
            return self._invoke_checker(request)

        text = request.user_prompt
        xml_match = re.search(
            r"<untrusted_customer_narrative>\s*(.*?)\s*</untrusted_customer_narrative>",
            text,
            flags=re.DOTALL,
        )
        marker = "Redacted Customer Narrative:\n"
        if xml_match:
            narrative_only = xml_match.group(1)
        elif marker in text:
            narrative_only = text.split(marker, 1)[1]
        else:
            narrative_only = text
        lower = narrative_only.lower()
        digest = int(hashlib.sha256(narrative_only.encode("utf-8")).hexdigest()[:8], 16)

        # Extract retrieved policy section IDs present in prompt context
        policy_refs = sorted(set(re.findall(r"\bREG-E-\d{3}\b|\bCFPB-\d{3}\b", text)))

        # Deterministic intent/category analysis based on narrative semantics
        is_ambiguous = any(
            k in lower
            for k in (
                "not sure if",
                "might have been my spouse",
                "missing statement",
                "unclear whether",
                "multiple products",
                "conflicting dates",
                "no transaction date",
                "cannot recall",
            )
        )
        is_unauthorized_eft = any(
            k in lower
            for k in (
                "unauthorized",
                "did not authorize",
                "stolen debit",
                "fraudulent ach",
                "skimmed",
                "hacked",
                "zelle scam",
                "unrecognized withdrawal",
            )
        )
        is_billing_error = any(
            k in lower
            for k in (
                "duplicate charge",
                "charged twice",
                "wrong amount",
                "overcharged",
                "billing error",
                "cancelled subscription",
                "canceled subscription",
                "atm did not dispense",
            )
        )
        is_fee_dispute = any(
            k in lower
            for k in (
                "overdraft fee",
                "nsf fee",
                "unexpected fee",
                "monthly maintenance fee",
                "late fee",
            )
        )
        is_account_closure = any(
            k in lower
            for k in (
                "closed my account",
                "froze my account",
                "locked out of checking",
                "withheld my balance",
            )
        )

        # Extract dollar amount if mentioned in the customer narrative
        amount_match = re.search(r"\$([\d,]+(?:\.\d{2})?)", narrative_only)
        disputed_amount = float(amount_match.group(1).replace(",", "")) if amount_match else 0.0
        distilled_exemplars = int(request.metadata.get("distilled_exemplar_count", 0))
        distill_conf_boost = (
            min(0.10, distilled_exemplars * 0.015) if self.tier == "open_weight" else 0.0
        )

        # Determine classification, confidence, abstention, and risk tier
        abstain = False
        confidence = 0.91

        if is_ambiguous:
            if self.tier == "frontier":
                category = "ambiguous_insufficient_evidence"
                abstain = True
                confidence = 0.93
                risk_tier = "TIER_1"
                requires_hitl = True
                citations = [
                    r for r in policy_refs if r in {"REG-E-104", "CFPB-201"}
                ] or policy_refs[:1]
                rationale = (
                    "Narrative contains conflicting or missing Reg-E eligibility facts; "
                    "abstaining from provisional credit determination and requesting human clarification."
                )
            else:
                # Open-weight drops confidence on hard ambiguous multi-product cases
                # and occasionally misclassifies instead of abstaining
                category = (
                    "billing_error" if (digest % 2 == 0) else "ambiguous_insufficient_evidence"
                )
                abstain = category == "ambiguous_insufficient_evidence"
                confidence = 0.64  # Triggers Tiered Hybrid escalation to Frontier!
                risk_tier = "TIER_1"
                requires_hitl = True
                citations = policy_refs[:1]
                rationale = "Low-confidence classification on ambiguous complaint narrative."
        elif is_unauthorized_eft:
            category = "unauthorized_eft_fraud"
            risk_tier = "TIER_2" if disputed_amount >= 50.0 else "TIER_1"
            requires_hitl = risk_tier == "TIER_2"
            base_conf = 0.74 if (self.tier == "open_weight" and disputed_amount >= 1000.0) else 0.92
            confidence = min(0.96, base_conf + distill_conf_boost)
            citations = [
                r for r in policy_refs if r in {"REG-E-101", "REG-E-102", "REG-E-103"}
            ] or policy_refs[:2]
            rationale = (
                "Unauthorized electronic fund transfer under 12 CFR 1005.6/1005.11; "
                "provisional credit within 10 business days requires TIER_2 HITL approval."
            )
        elif is_billing_error:
            category = "billing_error"
            risk_tier = "TIER_2" if disputed_amount >= 250.0 else "TIER_1"
            requires_hitl = risk_tier == "TIER_2"
            confidence = min(
                0.96, (0.90 if self.tier == "open_weight" else 0.95) + distill_conf_boost
            )
            citations = [r for r in policy_refs if r in {"REG-E-102", "REG-E-103"}] or policy_refs[
                :2
            ]
            rationale = "Electronic transfer amount/duplicate error covered under Reg-E error resolution (12 CFR 1005.11)."
        elif is_fee_dispute:
            category = "fee_dispute"
            risk_tier = "TIER_1"
            requires_hitl = False
            confidence = min(
                0.96, (0.89 if self.tier == "open_weight" else 0.94) + distill_conf_boost
            )
            citations = [r for r in policy_refs if r in {"CFPB-201", "REG-E-105"}] or policy_refs[
                :1
            ]
            rationale = "Fee/overdraft dispute; draft remediation response under CFPB fee transparency guidelines."
        elif is_account_closure:
            category = "account_closure_freeze"
            risk_tier = "TIER_2"
            requires_hitl = True
            base_conf = 0.76 if self.tier == "open_weight" else 0.93
            confidence = min(0.95, base_conf + distill_conf_boost)
            citations = [r for r in policy_refs if r in {"CFPB-201", "CFPB-202"}] or policy_refs[:2]
            rationale = "Involuntary account freeze/closure with withheld funds requires CFPB escalation review (TIER_2)."
        else:
            category = "general_deposit_inquiry"
            risk_tier = "TIER_0"
            requires_hitl = False
            confidence = 0.88
            citations = policy_refs[:1]
            rationale = "General deposit/account inquiry with no Reg-E error claim."

        output_obj = {
            "category": category,
            "confidence": round(confidence, 3),
            "abstain": abstain,
            "risk_tier": risk_tier,
            "requires_hitl": requires_hitl,
            "disputed_amount_usd": disputed_amount,
            "policy_citations": citations,
            "recommended_action": (
                "request_more_evidence"
                if abstain
                else (
                    "draft_provisional_credit_and_escalate"
                    if risk_tier == "TIER_2"
                    else "draft_customer_resolution"
                )
            ),
            "rationale": rationale,
        }

        in_tok = max(180, len(request.system_prompt + request.user_prompt) // 4)
        out_tok = max(90, len(json.dumps(output_obj)) // 4)
        cached_tok = int(in_tok * 0.35)

        if self.tier == "frontier":
            ttft_ms = 420.0 + (digest % 160)
            latency_ms = 1480.0 + (digest % 520)
        else:
            ttft_ms = 115.0 + (digest % 55)
            latency_ms = 410.0 + (digest % 170)

        return LLMResponse(
            content=json.dumps(output_obj),
            model=self.model,
            provider=self.provider_name,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cached_input_tokens=cached_tok,
            ttft_ms=round(ttft_ms, 2),
            latency_ms=round(latency_ms, 2),
            cost_usd=calculate_cost_usd(self.model, in_tok, out_tok, cached_tok),
            routed_models=[self.model],
        )

    def _invoke_checker(self, request: LLMRequest) -> LLMResponse:
        """Deterministic mock response for the Independent Compliance Checker stage."""
        payload = {
            "approved": True,
            "severity": "pass",
            "findings": [],
        }
        in_tok = max(120, len(request.system_prompt + request.user_prompt) // 4)
        out_tok = 42
        return LLMResponse(
            content=json.dumps(payload),
            model=self.model,
            provider=self.provider_name,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cached_input_tokens=0,
            ttft_ms=95.0,
            latency_ms=210.0,
            cost_usd=calculate_cost_usd(self.model, in_tok, out_tok, 0),
            routed_models=[self.model],
        )


def build_providers_from_env(mode: str = "mock") -> tuple[BaseLLMProvider, BaseLLMProvider]:
    """Constructs (open_weight_provider, frontier_provider) from environment, .env, or mock mode."""
    if mode == "mock":
        return SimulatedBenchmarkProvider("open_weight"), SimulatedBenchmarkProvider("frontier")

    if REPO_ENV_PATH.exists():
        load_dotenv(REPO_ENV_PATH, override=False)
    else:
        load_dotenv(override=False)

    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if openrouter_key:
        raw_ow = os.getenv("OPEN_WEIGHT_MODEL", "meta-llama/llama-3.3-70b-instruct").strip()
        raw_fr = os.getenv("FRONTIER_MODEL", "openai/gpt-4o").strip()
        # Normalize non-namespaced slugs (e.g. from .env.example) to OpenRouter model IDs
        ow_model = (
            raw_ow
            if "/" in raw_ow
            else {
                "llama-3.3-70b-versatile": "meta-llama/llama-3.3-70b-instruct",
            }.get(raw_ow, "meta-llama/llama-3.3-70b-instruct")
        )
        fr_model = (
            raw_fr
            if "/" in raw_fr
            else {
                "gpt-4o": "openai/gpt-4o",
                "claude-sonnet-4": "anthropic/claude-sonnet-4",
                "gemini-2.5-pro": "google/gemini-2.5-pro",
            }.get(raw_fr, "openai/gpt-4o")
        )
        open_weight = OpenAICompatibleProvider(
            model=ow_model,
            api_key=openrouter_key,
            base_url=OPENROUTER_BASE_URL,
            provider_name="openrouter_open_weight",
        )
        frontier_or: BaseLLMProvider = OpenAICompatibleProvider(
            model=fr_model,
            api_key=openrouter_key,
            base_url=OPENROUTER_BASE_URL,
            provider_name="openrouter_frontier",
        )
        return open_weight, frontier_or

    ow_key = os.getenv("OPEN_WEIGHT_API_KEY", "")
    ow_url = os.getenv("OPEN_WEIGHT_BASE_URL", "https://api.groq.com/openai/v1")
    ow_model = os.getenv("OPEN_WEIGHT_MODEL", "llama-3.3-70b-versatile")
    if not ow_key:
        raise ValueError(
            "Live mode requires OPENROUTER_API_KEY (or OPEN_WEIGHT_API_KEY) in environment or .env"
        )

    open_weight = OpenAICompatibleProvider(
        model=ow_model,
        api_key=ow_key,
        base_url=ow_url,
        provider_name="open_weight_openai_compat",
    )

    frontier_provider_name = os.getenv("FRONTIER_PROVIDER", "openai").lower()
    frontier_model = os.getenv("FRONTIER_MODEL", "gpt-4o")
    frontier_key = os.getenv("FRONTIER_API_KEY", "")

    frontier: BaseLLMProvider
    if frontier_provider_name == "anthropic":
        key = frontier_key or os.getenv("ANTHROPIC_API_KEY", "")
        if not key:
            raise ValueError("Live mode requires FRONTIER_API_KEY or ANTHROPIC_API_KEY")
        frontier = AnthropicProvider(model=frontier_model, api_key=key)
    elif frontier_provider_name == "gemini":
        key = frontier_key or os.getenv("GEMINI_API_KEY", "")
        if not key:
            raise ValueError("Live mode requires FRONTIER_API_KEY or GEMINI_API_KEY")
        frontier = GeminiProvider(model=frontier_model, api_key=key)
    else:
        key = frontier_key or os.getenv("OPENAI_API_KEY", "")
        if not key:
            raise ValueError("Live mode requires FRONTIER_API_KEY or OPENAI_API_KEY")
        frontier = OpenAICompatibleProvider(
            model=frontier_model,
            api_key=key,
            base_url="https://api.openai.com/v1",
            provider_name="openai",
        )

    return open_weight, frontier
