from __future__ import annotations

from typing import Literal, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query

from ..auth_client import get_current_user
from ..prisma_client import prisma
from .. import schemas

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("", response_model=list[schemas.LeaderboardItem])
async def leaderboard(
    scope: str = Query(default="org"),
    key: str | None = Query(default=None),
    period: str = Query(default="all"),
    limit: int = Query(default=20, le=100),
    user=Depends(get_current_user),
):
    since: datetime | None = None
    now = datetime.utcnow()
    if period == "weekly":
        since = now - timedelta(days=7)
    elif period == "monthly":
        since = now - timedelta(days=30)
    # Fetch prompts and aggregate in memory for MVP
    prompts = await prisma.prompts.find_many(include={"author": True})
    aggregates: dict[str, dict] = {}
    for p in prompts:
        if since and p.created_at < since:
            count_in_period = 0
        else:
            count_in_period = 1
        uid = p.author_id or "unknown"
        ent = aggregates.setdefault(uid, {
            "name": p.author.name if p.author else "Unknown",
            "prompt_count": 0,
            "total_use_count": 0,
            "ratings": [],
        })
        ent["prompt_count"] += count_in_period
        ent["total_use_count"] += int(p.use_count or 0)
        if p.avg_rating is not None:
            ent["ratings"].append(p.avg_rating)

    items: list[schemas.LeaderboardItem] = []
    for uid, ent in aggregates.items():
        avg = sum(ent["ratings"]) / len(ent["ratings"]) if ent["ratings"] else None
        items.append(schemas.LeaderboardItem(user_id=uid, name=ent["name"], prompt_count=ent["prompt_count"], total_use_count=ent["total_use_count"], avg_rating=avg))
    items.sort(key=lambda x: (-(x.avg_rating or 0), -x.total_use_count, -x.prompt_count))
    return items[:limit]


