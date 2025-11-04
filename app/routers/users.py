from __future__ import annotations

from fastapi import APIRouter, Depends
from ..auth_client import get_current_user
from .. import schemas
from ..prisma_client import prisma

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=schemas.UserMe)
async def get_me(user=Depends(get_current_user)):
    """Return user context from auth service"""
    # user is already a dict with teams and domains from auth service
    return schemas.UserMe(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        created_at=user["created_at"],
        teams=[schemas.Team(**t) for t in user.get("teams", [])],
        domains=[schemas.Domain(**d) for d in user.get("domains", [])],
    )


