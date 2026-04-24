"""Clerk JWT verification + user provisioning.

We verify every incoming JWT against Clerk's JWKS (cached for 10 min). On first
sight of a given ``clerk_user_id`` we upsert a local user row so the rest of
the app can use UUID foreign keys.
"""

from __future__ import annotations

import time
from typing import Any

import httpx
import jwt
from fastapi import Depends, Header, HTTPException, status
from jwt import PyJWKClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .db import get_db
from .models import User

settings = get_settings()

_JWKS_TTL_SECONDS = 600
_jwks_client: PyJWKClient | None = None
_jwks_fetched_at: float = 0.0


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client, _jwks_fetched_at
    now = time.time()
    if _jwks_client is None or (now - _jwks_fetched_at) > _JWKS_TTL_SECONDS:
        _jwks_client = PyJWKClient(settings.clerk_jwks_url, cache_keys=True)
        _jwks_fetched_at = now
    return _jwks_client


async def _verify_clerk_jwt(token: str) -> dict[str, Any]:
    try:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token).key
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            issuer=settings.clerk_jwt_issuer,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Invalid token: {exc}") from exc
    except Exception as exc:  # jwks fetch failure, network, etc.
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Auth provider unreachable") from exc
    return payload


async def _fetch_clerk_user_email(clerk_user_id: str) -> str:
    """Fetch email from Clerk backend API; falls back to a placeholder if unavailable."""
    url = f"https://api.clerk.com/v1/users/{clerk_user_id}"
    headers = {"Authorization": f"Bearer {settings.clerk_secret_key}"}
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                primary_id = data.get("primary_email_address_id")
                for addr in data.get("email_addresses", []):
                    if addr.get("id") == primary_id:
                        return addr["email_address"]
    except httpx.HTTPError:
        pass
    return f"{clerk_user_id}@users.linguadoc.app"


async def get_or_create_user(db: AsyncSession, clerk_user_id: str) -> User:
    result = await db.execute(select(User).where(User.clerk_user_id == clerk_user_id))
    user = result.scalar_one_or_none()
    if user is not None:
        return user

    email = await _fetch_clerk_user_email(clerk_user_id)
    user = User(clerk_user_id=clerk_user_id, email=email)
    db.add(user)
    await db.flush()
    return user


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    payload = await _verify_clerk_jwt(token)
    clerk_user_id = payload.get("sub")
    if not isinstance(clerk_user_id, str):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token missing subject")
    return await get_or_create_user(db, clerk_user_id)
