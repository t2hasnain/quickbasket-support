"""Configuration and model factory for QuickBasket Support Copilot."""

from __future__ import annotations

import os
import sys
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter


def get_embeddings():
    """Create the configured Voyage AI embedding model for help search."""
    load_dotenv()
    import voyageai
    from langchain_core.embeddings import Embeddings

    api_key = os.getenv("VOYAGE_API_KEY", "").strip()
    if not api_key:
        raise ValueError("Missing VOYAGE_API_KEY for help embeddings.")
    model_name = os.getenv("EMBEDDING_MODEL", "voyage-3.5-lite").strip()

    class _VoyageEmbeddings(Embeddings):
        def __init__(self, key: str, model: str) -> None:
            self._client = voyageai.Client(api_key=key)
            self._model = model

        def _embed_with_retry(self, texts: list[str], input_type: str) -> list[list[float]]:
            import time
            from voyageai.error import RateLimitError

            for attempt in range(4):
                try:
                    res = self._client.embed(
                        texts, model=self._model, input_type=input_type
                    )
                    return res.embeddings
                except RateLimitError:
                    if attempt == 3:
                        raise
                    time.sleep(22)
            raise RuntimeError("Unreachable")

        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            import time

            vectors: list[list[float]] = []
            batch_size = 50
            for idx, start in enumerate(range(0, len(texts), batch_size)):
                if idx > 0:
                    time.sleep(21)
                batch = texts[start : start + batch_size]
                vectors.extend(self._embed_with_retry(batch, "document"))
            return vectors

        def embed_query(self, text: str) -> list[float]:
            return self._embed_with_retry([text], "query")[0]

    return _VoyageEmbeddings(api_key, model_name)


def get_vector_client():
    """Connect to Weaviate Cloud or an existing local Weaviate server."""
    load_dotenv()
    import weaviate
    from weaviate.classes.init import AdditionalConfig, Auth, Timeout

    url = os.getenv("WEAVIATE_URL", "").strip()
    key = os.getenv("WEAVIATE_API_KEY", "").strip()
    if url:
        if not key:
            raise ValueError("Missing WEAVIATE_API_KEY for Weaviate Cloud.")
        import time

        for attempt in range(3):
            try:
                return weaviate.connect_to_weaviate_cloud(
                    cluster_url=url,
                    auth_credentials=Auth.api_key(key),
                    skip_init_checks=True,
                    additional_config=AdditionalConfig(
                        timeout=Timeout(init=60, query=60, insert=120)
                    ),
                )
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(3)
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
