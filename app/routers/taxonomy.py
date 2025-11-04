from __future__ import annotations

from fastapi import APIRouter, Depends, Query
import requests

from ..auth_client import get_current_user
from ..config import settings
from ..prisma_client import prisma
from .. import schemas

router = APIRouter(prefix="", tags=["taxonomy"])


@router.get("/teams", response_model=list[schemas.Team])
async def get_teams(user=Depends(get_current_user)):
    """Fetch teams from auth service"""
    try:
        response = requests.get(
            f"{settings.auth_service_url}/teams",
            headers={"X-User-Email": user["email"]},
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        # Fallback to empty list if auth service unavailable
        return []


@router.get("/domains", response_model=list[schemas.Domain])
async def get_domains(user=Depends(get_current_user)):
    """Fetch domains from auth service"""
    try:
        response = requests.get(
            f"{settings.auth_service_url}/domains/all",
            headers={"X-User-Email": user["email"]},
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        # Fallback to empty list if auth service unavailable
        return []


@router.get("/tags", response_model=list[schemas.Tag])
async def get_tags(
    q: str | None = Query(default=None),
    limit: int = Query(default=20, le=50),
    user=Depends(get_current_user),
):
    where = {"is_active": True}
    # Prisma python does not support or/like in a single call easily; fetch and filter in app for MVP
    tags = await prisma.tags.find_many(where=where, order={"is_curated": "desc"})
    if q:
        ql = q.lower()
        tags = [t for t in tags if ql in t.name.lower() or ql in t.key.lower()]
    tags = tags[:limit]
    return [schemas.Tag(id=t.id, key=t.key, name=t.name) for t in tags]


