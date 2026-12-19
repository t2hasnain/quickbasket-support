"""Password hashing (PBKDF2-SHA256) and signed bearer tokens with Supabase fallback."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

import httpx
from fastapi import HTTPException

_PBKDF2_ITERATIONS = 120_000


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def hash_password(password: str) -> str:
    """Hash a plaintext password with PBKDF2-HMAC-SHA256 and a 16-byte random salt."""
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """Verify a plaintext password against its PBKDF2-HMAC-SHA256 hash in constant time."""
    try:
        algo, iters_s, salt_hex, hash_hex = encoded.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iters = int(iters_s)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except Exception:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
    return hmac.compare_digest(candidate, expected)


def issue_token(
    user_id: str,
    email: str,
    role: str,
    signing_secret: str,
    ttl_seconds: int = 86_400,
) -> str:
    """Issue a compact HMAC-SHA256 signed bearer token."""
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
    }
    body = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(signing_secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64url_encode(sig)}"


def verify_token(
    token: str,
    signing_secret: str,
    supabase_url: str = "",
    supabase_key: str = "",
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Verify our signed token, falling back to Supabase Auth /auth/v1/user if enabled."""
    parts = (token or "").strip().split(".")
    if len(parts) == 2:
        body, sig_b64 = parts
        expected_sig = hmac.new(
            signing_secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256
        ).digest()
        try:
            provided_sig = _b64url_decode(sig_b64)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Malformed bearer token.") from exc
        if not hmac.compare_digest(provided_sig, expected_sig):
            raise HTTPException(status_code=401, detail="Invalid token signature.")
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise HTTPException(status_code=401, detail="Session token has expired.")
        return payload

    if use_supabase and supabase_url and supabase_key and len(parts) == 3:
        try:
            resp = httpx.get(
                f"{supabase_url.rstrip('/')}/auth/v1/user",
                headers={
                    "apikey": supabase_key,
                    "Authorization": f"Bearer {token}",
                },
                timeout=5.0,
            )
            if resp.status_code == 200:
                sb_user = resp.json()
                return {
                    "sub": sb_user.get("id", ""),
                    "email": sb_user.get("email", ""),
                    "role": sb_user.get("user_metadata", {}).get("role", "customer"),
                }
        except Exception:
            pass

    raise HTTPException(status_code=401, detail="Invalid or expired authentication token.")
