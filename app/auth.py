from __future__ import annotations

from typing import Optional
from fastapi import Depends, Header, HTTPException, status
from jose import jwt
import requests
from .config import settings
from .prisma_client import prisma

# Local JWT settings for our custom auth
LOCAL_JWT_SECRET = "your-secret-key-change-in-production"
LOCAL_JWT_ALGORITHM = "HS256"


_jwks_cache: dict | None = None


def _load_jwks() -> dict | None:
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    if settings.oidc_jwks_url:
        try:
            resp = requests.get(settings.oidc_jwks_url, timeout=5)
            resp.raise_for_status()
            _jwks_cache = resp.json()
            return _jwks_cache
        except Exception:
            return None
    return None


async def _get_or_create_user(email: str, name: str):
    user = await prisma.users.find_unique(where={"email": email})
    if user:
        if name and user.name != name:
            user = await prisma.users.update(where={"id": user.id}, data={"name": name})
        return user
    user = await prisma.users.create(data={"email": email, "name": name or email.split("@")[0]})
    # Ensure default team and domain
    team = await prisma.teams.find_unique(where={"name": "General"})
    if team:
        await prisma.team_memberships.upsert(
            where={"user_id_team_id": {"user_id": user.id, "team_id": team.id}},
            data={"create": {"user_id": user.id, "team_id": team.id}, "update": {}},
        )
    eng = await prisma.domains.find_unique(where={"key": "engineering"})
    if eng:
        await prisma.user_domains.upsert(
            where={"user_id_domain_id": {"user_id": user.id, "domain_id": eng.id}},
            data={"create": {"user_id": user.id, "domain_id": eng.id}, "update": {}},
        )
    return user


async def get_current_user(
    authorization: Optional[str] = Header(None),
    x_user_email: Optional[str] = Header(None),
    x_user_name: Optional[str] = Header(None),
):
    # Dev header mode
    if settings.allow_dev_headers and (x_user_email or x_user_name):
        if not x_user_email:
            raise HTTPException(status_code=400, detail="X-User-Email required")
        return await _get_or_create_user(x_user_email, x_user_name or x_user_email)

    # JWT mode - try our local JWT first, then OIDC
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        
        # Try local JWT first
        try:
            payload = jwt.decode(token, LOCAL_JWT_SECRET, algorithms=[LOCAL_JWT_ALGORITHM])
            email = payload.get("sub")
            if email:
                user = await prisma.users.find_unique(where={"email": email})
                if user:
                    return user
        except Exception:
            pass
        
        # Fall back to OIDC if configured
        if settings.oidc_issuer:
            try:
                jwks = _load_jwks()
                options = {"verify_aud": bool(settings.oidc_audience)}
                payload = jwt.decode(
                    token,
                    jwks,  # jose accepts dict of jwks when algorithm in header specifies key
                    options=options,
                    audience=settings.oidc_audience,
                    issuer=settings.oidc_issuer,
                )
                email = payload.get("email")
                name = payload.get("name") or email
                if not email:
                    raise HTTPException(status_code=401, detail="Token missing email claim")
                return await _get_or_create_user(email, name)
            except Exception:
                raise HTTPException(status_code=401, detail="Invalid token")

    # Anonymous not allowed
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


