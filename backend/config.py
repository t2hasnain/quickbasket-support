"""Backend configuration loader supporting backend/.env and root .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def load_backend_env() -> None:
    """Load backend/.env first, then root .env without overriding existing keys."""
    backend_env = Path(__file__).resolve().parent / ".env"
    root_env = Path(__file__).resolve().parent.parent / ".env"
    if backend_env.exists():
        load_dotenv(backend_env, override=False)
    if root_env.exists():
        load_dotenv(root_env, override=False)


@dataclass(frozen=True)
class BackendSettings:
    api_secret: str
    token_signing_secret: str
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    frontend_origin: str
    store_today: str


def get_backend_settings(api_secret_override: str | None = None) -> BackendSettings:
    """Resolve backend security, Supabase, and store settings from environment."""
    load_backend_env()
    env_secret = (os.getenv("API_SECRET") or os.getenv("API_SECERT") or "").strip().strip('"').strip("'")
    resolved_secret = api_secret_override if api_secret_override is not None else env_secret
    signing_secret = resolved_secret or "qb-dev-local-token-signing-key-2026"
    return BackendSettings(
        api_secret=resolved_secret,
        token_signing_secret=signing_secret,
        supabase_url=os.getenv("SUPABASE_URL", "").strip(),
        supabase_anon_key=os.getenv("SUPABASE_ANON_KEY", "").strip(),
        supabase_service_role_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip(),
        frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").strip(),
        store_today=os.getenv("STORE_TODAY", "2026-12-21").strip(),
    )
