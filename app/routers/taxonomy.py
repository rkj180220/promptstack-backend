from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import get_current_user
from .. import schemas
from ..prisma_client import prisma

router = APIRouter(prefix="", tags=["taxonomy"])


@router.get("/teams", response_model=list[schemas.Team])
async def get_teams(user=Depends(get_current_user)):
    memberships = await prisma.team_memberships.find_many(where={"user_id": user.id}, include={"team": True})
    teams = [schemas.Team(id=m.team.id, name=m.team.name) for m in memberships if m.team and m.team.is_active]
    return teams


@router.get("/domains", response_model=list[schemas.Domain])
async def get_domains(user=Depends(get_current_user)):
    doms = await prisma.domains.find_many(where={"is_active": True})
    return [schemas.Domain(id=d.id, key=d.key, name=d.name, parent_domain_id=d.parent_domain_id) for d in doms]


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


