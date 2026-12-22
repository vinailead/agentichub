"""JWT / OIDC authentication & actor-identity dependency (stdlib HS256, zero extra deps).

Modes (controlled via `ADLC_AUTH_MODE`):
- `optional` (default): accepts valid Bearer tokens and returns verified `AuthenticatedActor`,
  or falls back to an unverified `dev-local` actor for zero-friction local dev and legacy tests.
- `enforce`: fails closed with HTTP 401 when the `Authorization: Bearer <token>` header is
  missing, malformed, expired, or has an invalid signature.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field


class AuthenticatedActor(BaseModel):
    actor_id: str
    role: str = "analyst"
    scopes: list[str] = Field(default_factory=list)
    authenticated: bool = False
    auth_source: str = "dev_local"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_hs256_token(
    *,
    sub: str,
    secret: str,
    role: str = "analyst",
    scopes: list[str] | None = None,
    ttl_seconds: int = 3600,
) -> str:
    """Issues a signed HS256 JWT (used by tests and local CLI workflows)."""
    header = _b64url_encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
    )
    payload_dict: dict[str, Any] = {
        "sub": sub,
        "role": role,
        "scopes": scopes or [],
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
    }
    payload = _b64url_encode(json.dumps(payload_dict, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def verify_hs256_token(token: str, secret: str) -> AuthenticatedActor:
    """Verifies HS256 signature and expiration, returning a typed `AuthenticatedActor`."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT: expected 3 segments")
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid JWT signature")

    claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = claims.get("exp")
    if exp is not None and int(exp) < int(time.time()):
        raise ValueError("JWT token expired")
    sub = str(claims.get("sub") or "").strip()
    if not sub:
        raise ValueError("JWT missing 'sub' claim")
    return AuthenticatedActor(
        actor_id=sub,
        role=str(claims.get("role", "analyst")),
        scopes=[str(s) for s in (claims.get("scopes") or [])],
        authenticated=True,
        auth_source="jwt_hs256",
    )


def get_current_actor(request: Request) -> AuthenticatedActor:
    """FastAPI dependency resolving the verified actor identity from Authorization Bearer JWT."""
    mode = os.getenv("ADLC_AUTH_MODE", "optional").strip().lower()
    secret = os.getenv("ADLC_JWT_SECRET", "").strip()
    auth_header = request.headers.get("authorization", "").strip()

    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if not secret:
            if mode == "enforce":
                raise HTTPException(status_code=500, detail="ADLC_JWT_SECRET not configured")
            return AuthenticatedActor(actor_id="dev-local", role="analyst", authenticated=False)
        try:
            return verify_hs256_token(token, secret)
        except (ValueError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    if mode == "enforce":
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    return AuthenticatedActor(actor_id="dev-local", role="analyst", authenticated=False)
