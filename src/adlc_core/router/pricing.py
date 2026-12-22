"""Token pricing catalog for Open-Weight and Frontier model stacks."""

from __future__ import annotations

# USD per 1,000,000 tokens: (input_usd, output_usd, cached_input_discount_ratio)
MODEL_PRICING_USD_PER_1M: dict[str, tuple[float, float, float]] = {
    # Track A: Open-Weight (OpenRouter / vLLM / Groq / Fireworks)
    "meta-llama/llama-3.3-70b-instruct": (0.12, 0.30, 0.50),
    "qwen/qwen-2.5-72b-instruct": (0.12, 0.39, 0.50),
    "llama-3.3-70b-versatile": (0.59, 0.79, 0.50),
    "qwen-3-72b-instruct": (0.45, 0.65, 0.50),
    "deepseek-r1-distill-70b": (0.55, 0.85, 0.50),
    "mock-open-weight-70b": (0.50, 0.70, 0.50),
    # Track B: Frontier API (OpenRouter / Direct)
    "openai/gpt-4o": (2.50, 10.00, 0.50),
    "anthropic/claude-sonnet-4": (3.00, 15.00, 0.90),
    "google/gemini-2.5-pro": (1.25, 10.00, 0.75),
    "gpt-4o": (2.50, 10.00, 0.50),
    "claude-sonnet-4": (3.00, 15.00, 0.90),
    "gemini-2.5-pro": (1.25, 10.00, 0.75),
    "mock-frontier-pro": (2.50, 10.00, 0.50),
}

DEFAULT_PRICING = (1.50, 6.00, 0.50)


def calculate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
) -> float:
    input_rate, output_rate, cache_discount = MODEL_PRICING_USD_PER_1M.get(model, DEFAULT_PRICING)
    uncached_input = max(0, input_tokens - cached_input_tokens)
    cached_rate = input_rate * (1.0 - cache_discount)
    cost = (
        (uncached_input / 1_000_000) * input_rate
        + (cached_input_tokens / 1_000_000) * cached_rate
        + (output_tokens / 1_000_000) * output_rate
    )
    return round(cost, 8)
