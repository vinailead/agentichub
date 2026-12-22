from __future__ import annotations

import os
import time
from typing import Any

import httpx
from pydantic import BaseModel

from adlc_core.router.pricing import calculate_cost_usd


class ProviderSpec(BaseModel):
    id: str
    label: str
    kind: str  # "openai_compat" | "anthropic" | "gemini"
    base_url: str
    env_var: str
    default_models: list[str]
    requires_key: bool = True


PROVIDER_SPECS: dict[str, ProviderSpec] = {
    "openrouter": ProviderSpec(
        id="openrouter",
        label="OpenRouter (Open-Source & Multi-Model)",
        kind="openai_compat",
        base_url="https://openrouter.ai/api/v1",
        env_var="OPENROUTER_API_KEY",
        default_models=[
            "meta-llama/llama-3.3-70b-instruct:free",
            "deepseek/deepseek-r1-0528:free",
            "qwen/qwen-2.5-72b-instruct",
            "anthropic/claude-sonnet-4",
        ],
    ),
    "together": ProviderSpec(
        id="together",
        label="Together AI",
        kind="openai_compat",
        base_url="https://api.together.xyz/v1",
        env_var="TOGETHER_API_KEY",
        default_models=[
            "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            "Qwen/Qwen2.5-72B-Instruct-Turbo",
            "deepseek-ai/DeepSeek-R1-Distill-Llama-70B",
        ],
    ),
    "nebius": ProviderSpec(
        id="nebius",
        label="Nebius AI Studio",
        kind="openai_compat",
        base_url="https://api.studio.nebius.ai/v1",
        env_var="NEBIUS_API_KEY",
        default_models=[
            "meta-llama/Llama-3.3-70B-Instruct",
            "Qwen/Qwen2.5-72B-Instruct",
            "deepseek-ai/DeepSeek-R1",
        ],
    ),
    "groq": ProviderSpec(
        id="groq",
        label="Groq Cloud",
        kind="openai_compat",
        base_url="https://api.groq.com/openai/v1",
        env_var="GROQ_API_KEY",
        default_models=[
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
        ],
    ),
    "openai": ProviderSpec(
        id="openai",
        label="OpenAI",
        kind="openai_compat",
        base_url="https://api.openai.com/v1",
        env_var="OPENAI_API_KEY",
        default_models=["gpt-4.1", "gpt-4.1-mini", "o4-mini"],
    ),
    "anthropic": ProviderSpec(
        id="anthropic",
        label="Anthropic (Claude)",
        kind="anthropic",
        base_url="https://api.anthropic.com/v1",
        env_var="ANTHROPIC_API_KEY",
        default_models=["claude-sonnet-4-5-20250929", "claude-3-5-haiku-20241022"],
    ),
    "gemini": ProviderSpec(
        id="gemini",
        label="Google Gemini",
        kind="gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta",
        env_var="GEMINI_API_KEY",
        default_models=["gemini-2.5-flash", "gemini-2.5-pro"],
    ),
    "ollama": ProviderSpec(
        id="ollama",
        label="Ollama (Local Open-Weight)",
        kind="openai_compat",
        base_url="http://127.0.0.1:11434/v1",
        env_var="OLLAMA_API_KEY",
        default_models=["llama3.2", "qwen2.5:14b", "deepseek-r1:14b"],
        requires_key=False,
    ),
}


class LiveLLMResult(BaseModel):
    text: str
    live: bool
    provider: str
    model_id: str
    latency_ms: int
    tokens_in: int
    tokens_out: int
    cost_usd: float
    note: str = ""


def call_live_llm(
    provider: str,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 800,
    api_key: str | None = None,
    base_url: str | None = None,
) -> LiveLLMResult | None:
    """
    Calls a real Frontier or Open-Weight LLM provider when credentials (or local Ollama)
    are available. Returns None cleanly if no key/endpoint is configured so the caller
    can transparently fall back to deterministic extractive synthesis.
    """
    spec = PROVIDER_SPECS.get(provider)
    if spec is None:
        return None

    key = api_key or os.getenv(spec.env_var)
    endpoint = (base_url or spec.base_url).rstrip("/")

    if spec.requires_key and not key:
        return None

    t0 = time.perf_counter()
    try:
        with httpx.Client(timeout=25.0) as client:
            if spec.kind == "openai_compat":
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = f"Bearer {key}"
                if provider == "openrouter":
                    headers["HTTP-Referer"] = "http://localhost:3001"
                    headers["X-Title"] = "Agentic AI Studio"
                resp = client.post(
                    f"{endpoint}/chat/completions",
                    headers=headers,
                    json={
                        "model": model_id,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                t_in = int(usage.get("prompt_tokens", max(1, len(user_prompt) // 4)))
                t_out = int(usage.get("completion_tokens", max(1, len(text) // 4)))

            elif spec.kind == "anthropic":
                resp = client.post(
                    f"{endpoint}/messages",
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": key or "",
                        "anthropic-version": "2023-06-01",
                    },
                    json={
                        "model": model_id,
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                        "system": system_prompt,
                        "messages": [{"role": "user", "content": user_prompt}],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = "".join(
                    b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
                )
                usage = data.get("usage", {})
                t_in = int(usage.get("input_tokens", 1))
                t_out = int(usage.get("output_tokens", 1))

            else:  # gemini (supports both AI Studio AIza... and Vertex AI Express Mode AQ.... keys)
                is_vertex_express = bool(key and key.startswith("AQ."))
                gemini_url = (
                    f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model_id}:generateContent"
                    if is_vertex_express
                    else f"{endpoint}/models/{model_id}:generateContent"
                )
                resp = client.post(
                    gemini_url,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": key or "",
                    },
                    json={
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": max_tokens,
                        },
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                meta = data.get("usageMetadata", {})
                t_in = int(meta.get("promptTokenCount", 1))
                t_out = int(meta.get("candidatesTokenCount", 1))

        latency_ms = int((time.perf_counter() - t0) * 1000)
        return LiveLLMResult(
            text=text.strip(),
            live=True,
            provider=provider,
            model_id=model_id,
            latency_ms=latency_ms,
            tokens_in=t_in,
            tokens_out=t_out,
            cost_usd=calculate_cost_usd(model_id, t_in, t_out),
            note=f"Live inference via {spec.label}",
        )
    except Exception as exc:  # noqa: BLE001
        return LiveLLMResult(
            text="",
            live=False,
            provider=provider,
            model_id=model_id,
            latency_ms=int((time.perf_counter() - t0) * 1000),
            tokens_in=0,
            tokens_out=0,
            cost_usd=0.0,
            note=f"Provider error ({spec.label}): {exc}",
        )


def list_provider_specs() -> list[dict[str, Any]]:
    return [
        {
            **spec.model_dump(),
            "env_configured": bool(os.getenv(spec.env_var)) if spec.requires_key else True,
        }
        for spec in PROVIDER_SPECS.values()
    ]
