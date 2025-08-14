from __future__ import annotations

from fastapi import APIRouter, Depends
from ..auth import get_current_user
from .. import schemas
from ..prisma_client import prisma

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=schemas.UserMe)
async def get_me(user=Depends(get_current_user)):
    memberships = await prisma.team_memberships.find_many(where={"user_id": user.id}, include={"team": True})
    teams = [schemas.Team(id=m.team.id, name=m.team.name) for m in memberships if m.team]
    return schemas.UserMe(
        id=user.id,
        email=user.email,
        name=user.name,
        created_at=user.created_at,
        teams=teams,
        domains=[],
    )


