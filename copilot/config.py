"""Configuration and model factory for QuickBasket Support Copilot."""

from __future__ import annotations

import os
import sys
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter


def get_embeddings():
    """Create the configured Gemini embedding model for help search."""
    load_dotenv()
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise ValueError("Missing GOOGLE_API_KEY for help embeddings.")
    return GoogleGenerativeAIEmbeddings(
        model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
        output_dimensionality=int(os.getenv("EMBEDDING_DIM", "768")),
        google_api_key=api_key,
    )


def get_vector_client():
    """Connect to Weaviate Cloud or an existing local Weaviate server."""
    load_dotenv()
    import weaviate
    from weaviate.classes.init import Auth

    url = os.getenv("WEAVIATE_URL", "").strip()
    key = os.getenv("WEAVIATE_API_KEY", "").strip()
    if url:
        if not key:
            raise ValueError("Missing WEAVIATE_API_KEY for Weaviate Cloud.")
        return weaviate.connect_to_weaviate_cloud(
            cluster_url=url, auth_credentials=Auth.api_key(key)
        )
    return weaviate.connect_to_local(
        port=int(os.getenv("WEAVIATE_LOCAL_HTTP_PORT", "8080")),
        grpc_port=int(os.getenv("WEAVIATE_LOCAL_GRPC_PORT", "50051")),
    )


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
    if len(sys.argv) > 1 and sys.argv[1] == "rag":
        print(len(get_embeddings().embed_query("QuickBasket")))
        client = get_vector_client()
        try:
            if not client.is_ready():
                raise RuntimeError("Weaviate is unavailable.")
            print("Weaviate OK")
        finally:
            client.close()
    else:
        chat_model = get_model()
        reply = chat_model.invoke("Say 'QuickBasket config OK' and nothing else.")
        print(reply.content)
