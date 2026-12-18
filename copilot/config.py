"""Configuration and model factory for QuickBasket Support Copilot."""

from __future__ import annotations

import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter


def store_today() -> str:
    """Return the configured store date (STORE_TODAY), defaulting to 2026-12-21."""
    load_dotenv()
    return os.getenv("STORE_TODAY", "2026-12-21").strip()


def get_model() -> BaseChatModel:
    """Create and return the configured chat model with rate limiting and retries."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model_name = (os.getenv("MODEL") or os.getenv("MODEL_NAME") or "").strip()
    if not api_key:
        raise ValueError("Missing GROQ_API_KEY in environment or .env file.")
    if not model_name:
        raise ValueError("Missing MODEL in environment or .env file.")
    if ":" not in model_name:
        model_name = f"groq:{model_name}"

    rpm = int(os.getenv("REQUESTS_PER_MINUTE", "6"))
    rate_limiter = InMemoryRateLimiter(
        requests_per_second=max(rpm / 60.0, 0.01),
        check_every_n_seconds=0.1,
        max_bucket_size=max(1, rpm),
    )

    model = init_chat_model(
        model_name,
        rate_limiter=rate_limiter,
        max_retries=3,
    )
    return model


if __name__ == "__main__":
    chat_model = get_model()
    reply = chat_model.invoke("Say 'QuickBasket config OK' and nothing else.")
    print(reply.content)
