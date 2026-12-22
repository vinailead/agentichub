"""Tests for prompt caching options across OpenRouter/OpenAI and Anthropic adapters."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from adlc_core.router.pricing import calculate_cost_usd
from adlc_core.router.providers import AnthropicProvider, OpenAICompatibleProvider
from adlc_core.schemas import LLMRequest


def _mock_response(payload: dict[str, Any], url: str, status_code: int = 200) -> httpx.Response:
    return httpx.Response(
        status_code=status_code,
        json=payload,
        request=httpx.Request("POST", url),
    )


def test_openrouter_anthropic_sends_cache_control_and_reads_cached_tokens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_post(
        self: httpx.Client, url: str, headers: dict[str, str], json: dict[str, Any]
    ) -> httpx.Response:
        captured["json"] = json
        return _mock_response(
            {
                "choices": [{"message": {"content": '{"ok": true}'}}],
                "usage": {
                    "prompt_tokens": 1200,
                    "completion_tokens": 80,
                    "prompt_tokens_details": {"cached_tokens": 900},
                },
            },
            url,
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = OpenAICompatibleProvider(
        model="anthropic/claude-sonnet-4",
        api_key="test-key",
        base_url="https://openrouter.ai/api/v1",
    )
    try:
        resp = provider.invoke(
            LLMRequest(
                system_prompt="Static policy system prompt",
                cached_prefix="Retrieved ISO clauses",
                user_prompt="Claim narrative",
                enable_prompt_caching=True,
                cache_ttl="1h",
            )
        )
    finally:
        provider.close()

    sys_msg = captured["json"]["messages"][0]["content"]
    usr_msg = captured["json"]["messages"][1]["content"]
    assert isinstance(sys_msg, list)
    assert sys_msg[0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert isinstance(usr_msg, list)
    assert usr_msg[0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert resp.cached_input_tokens == 900
    assert resp.cost_usd < calculate_cost_usd("anthropic/claude-sonnet-4", 1200, 80, 0)


def test_prompt_caching_env_opt_out(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def fake_post(
        self: httpx.Client, url: str, headers: dict[str, str], json: dict[str, Any]
    ) -> httpx.Response:
        captured["json"] = json
        return _mock_response(
            {
                "choices": [{"message": {"content": '{"ok": true}'}}],
                "usage": {"prompt_tokens": 500, "completion_tokens": 50},
            },
            url,
        )

    monkeypatch.setenv("ADLC_PROMPT_CACHING", "false")
    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = OpenAICompatibleProvider(
        model="anthropic/claude-sonnet-4",
        api_key="test-key",
        base_url="https://openrouter.ai/api/v1",
    )
    try:
        provider.invoke(LLMRequest(system_prompt="System", user_prompt="User"))
    finally:
        provider.close()

    assert isinstance(captured["json"]["messages"][0]["content"], str)


def test_anthropic_provider_sends_cache_control_and_1h_beta_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_post(
        self: httpx.Client, url: str, headers: dict[str, str], json: dict[str, Any]
    ) -> httpx.Response:
        captured["headers"] = headers
        captured["json"] = json
        return _mock_response(
            {
                "content": [{"type": "text", "text": '{"ok": true}'}],
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 60,
                    "cache_read_input_tokens": 800,
                },
            },
            url,
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = AnthropicProvider(model="claude-sonnet-4", api_key="test-key")
    try:
        resp = provider.invoke(
            LLMRequest(
                system_prompt="System",
                user_prompt="User",
                enable_prompt_caching=True,
                cache_ttl="1h",
            )
        )
    finally:
        provider.close()

    assert captured["headers"]["anthropic-beta"] == "extended-cache-ttl-2025-04-11"
    assert captured["json"]["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert resp.cached_input_tokens == 800
