from __future__ import annotations

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from ..auth import get_current_user
from ..visibility_prisma import is_prompt_visible_to_user as prisma_visible
from .. import schemas
from ..prisma_client import prisma

router = APIRouter(prefix="/prompts", tags=["prompts"])


async def _get_or_create_tags(tag_names: List[str]):
    out = []
    for name in {t.strip() for t in tag_names if t.strip()}:
        key = name.lower().replace(" ", "-")
        tag = await prisma.tags.find_unique(where={"key": key})
        if not tag:
            tag = await prisma.tags.create(data={"key": key, "name": name})
        out.append(tag)
    return out


async def _validate_visibility(user, body: schemas.PromptBase):
    mode = body.visibility_mode
    shares = (body.shares or {}) if body.shares is not None else {}
    if mode == "TEAM":
        team_ids = set(shares.get("team_ids") or [])
        if not team_ids:
            raise HTTPException(status_code=400, detail="TEAM visibility requires team_ids")
        # Authors must be members of shared teams
        mems = await prisma.team_memberships.find_many(where={"user_id": user.id})
        memberships = {m.team_id for m in mems}
        if not team_ids.intersection(memberships):
            raise HTTPException(status_code=403, detail="Author must be a member of shared team(s)")
    if mode == "DOMAIN":
        domain_ids = shares.get("domain_ids") or []
        if not domain_ids:
            raise HTTPException(status_code=400, detail="DOMAIN visibility requires domain_ids")
    if mode == "CUSTOM":
        # any of users/teams/domains acceptable
        if not any((shares.get("user_ids"), shares.get("team_ids"), shares.get("domain_ids"))):
            raise HTTPException(status_code=400, detail="CUSTOM requires shares: user_ids/team_ids/domain_ids")


@router.post("", response_model=schemas.PromptOut)
async def create_prompt(body: schemas.PromptCreate, user=Depends(get_current_user)):
    await _validate_visibility(user, body)
    now = datetime.utcnow()
    prompt = await prisma.prompts.create(
        data={
            "title": body.title,
            "description": body.description,
            "content": body.content,
            "author_id": user.id,
            "visibility_mode": body.visibility_mode,
            "created_at": now,
            "updated_at": now,
        }
    )
    # Tags
    tags = await _get_or_create_tags(body.tags or [])
    for t in tags:
        await prisma.prompt_tags.create(data={"prompt_id": prompt.id, "tag_id": t.id})
    # Classification domains
    for d in body.domain_ids or []:
        await prisma.prompt_domain_assignments.create(data={"prompt_id": prompt.id, "domain_id": d})
    # Shares
    shares = (body.shares or {}) if body.shares is not None else {}
    for tid in shares.get("team_ids") or []:
        await prisma.prompt_team_shares.create(data={"prompt_id": prompt.id, "team_id": tid})
    for did in shares.get("domain_ids") or []:
        await prisma.prompt_domain_shares.create(data={"prompt_id": prompt.id, "domain_id": did})
    for uid in shares.get("user_ids") or []:
        await prisma.prompt_user_shares.create(data={"prompt_id": prompt.id, "user_id": uid})
    # Return hydrated prompt
    full = await prisma.prompts.find_unique(
        where={"id": prompt.id},
        include={
            "prompt_tags": {"include": {"tag": True}},
            "prompt_domain_assignments": {"include": {"domain": True}},
        },
    )
    return schemas.PromptOut(
        id=full.id,
        title=full.title,
        description=full.description,
        content=full.content,
        author_id=full.author_id,
        visibility_mode=full.visibility_mode, created_at=full.created_at, updated_at=full.updated_at,
        use_count=full.use_count, avg_rating=full.avg_rating, rating_count=full.rating_count,
        tags=[schemas.Tag(id=pt.tag.id, key=pt.tag.key, name=pt.tag.name) for pt in full.prompt_tags],
        classified_domains=[schemas.Domain(id=pd.domain.id, key=pd.domain.key, name=pd.domain.name, parent_domain_id=pd.domain.parent_domain_id) for pd in full.prompt_domain_assignments],
    )


@router.get("", response_model=list[schemas.PromptOut])
async def list_prompts(
    q: Optional[str] = Query(default=None),
    tags: Optional[str] = Query(default=None),
    domain_id: Optional[str] = Query(default=None),
    team_id: Optional[str] = Query(default=None),
    sort: str = Query(default="top"),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, le=100),
    user=Depends(get_current_user),
):
    # MVP: fetch a page and filter in app
    order = [{"created_at": "desc"}] if sort == "new" else (
        [{"use_count": "desc"}] if sort == "used" else [{"avg_rating": "desc"}, {"rating_count": "desc"}]
    )
    skip = (page - 1) * per_page
    raw = await prisma.prompts.find_many(skip=skip, take=per_page, order=order, include={
        "prompt_tags": {"include": {"tag": True}},
        "prompt_domain_assignments": {"include": {"domain": True}},
        "prompt_team_shares": True,
        "prompt_domain_shares": True,
        "prompt_user_shares": True,
    })
    # Client-side q/tags/domain filters
    if q:
        ql = q.lower()
        raw = [p for p in raw if ql in (p.title or '').lower() or ql in (p.description or '').lower() or ql in (p.content or '').lower()]
    if tags:
        tag_keys = {t.strip().lower() for t in tags.split(',') if t.strip()}
        raw = [p for p in raw if tag_keys.intersection({pt.tag.key for pt in p.prompt_tags})]
    if domain_id:
        raw = [p for p in raw if any(pd.domain_id == domain_id for pd in p.prompt_domain_assignments)]
    # Visibility check (stubbed: allow all ORG/private to author, etc.) — kept simple for MVP
    out: list[schemas.PromptOut] = []
    for p in raw:
        if not await prisma_visible(p, user.id):
            continue
        out.append(schemas.PromptOut(
            id=p.id, title=p.title, description=p.description, content=p.content, author_id=p.author_id,
            visibility_mode=p.visibility_mode, created_at=p.created_at, updated_at=p.updated_at,
            use_count=p.use_count, avg_rating=p.avg_rating, rating_count=p.rating_count,
            tags=[schemas.Tag(id=pt.tag.id, key=pt.tag.key, name=pt.tag.name) for pt in p.prompt_tags],
            classified_domains=[schemas.Domain(id=pd.domain.id, key=pd.domain.key, name=pd.domain.name, parent_domain_id=pd.domain.parent_domain_id) for pd in p.prompt_domain_assignments],
        ))
    return out


@router.get("/{prompt_id}", response_model=schemas.PromptOut)
async def get_prompt(prompt_id: str, user=Depends(get_current_user)):
    p = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_tags": {"include": {"tag": True}},
        "prompt_domain_assignments": {"include": {"domain": True}},
    })
    if not p:
        raise HTTPException(status_code=404, detail="Not found")
    if not await prisma_visible(p, user.id):
        raise HTTPException(status_code=404, detail="Not found")
    return schemas.PromptOut(
        id=p.id, title=p.title, description=p.description, content=p.content, author_id=p.author_id,
        visibility_mode=p.visibility_mode, created_at=p.created_at, updated_at=p.updated_at,
        use_count=p.use_count, avg_rating=p.avg_rating, rating_count=p.rating_count,
        tags=[schemas.Tag(id=pt.tag.id, key=pt.tag.key, name=pt.tag.name) for pt in p.prompt_tags],
        classified_domains=[schemas.Domain(id=pd.domain.id, key=pd.domain.key, name=pd.domain.name, parent_domain_id=pd.domain.parent_domain_id) for pd in p.prompt_domain_assignments],
    )


@router.patch("/{prompt_id}", response_model=schemas.PromptOut)
async def update_prompt(
    prompt_id: str,
    body: schemas.PromptUpdate,
    user=Depends(get_current_user),
):
    prompt = await prisma.prompts.find_unique(where={"id": prompt_id})
    if not prompt:
        raise HTTPException(status_code=404, detail="Not found")
    if prompt.author_id != user.id:
        raise HTTPException(status_code=403, detail="Only author can update")
    data = {}
    for field in ["title", "description", "content", "visibility_mode"]:
        val = getattr(body, field)
        if val is not None:
            data[field] = val
    data["updated_at"] = datetime.utcnow()
    await prisma.prompts.update(where={"id": prompt_id}, data=data)
    if body.tags is not None:
        # reset and add
        await prisma.prompt_tags.delete_many(where={"prompt_id": prompt_id})
        tags = await _get_or_create_tags(body.tags)
        for t in tags:
            await prisma.prompt_tags.create(data={"prompt_id": prompt_id, "tag_id": t.id})
    if body.domain_ids is not None:
        await prisma.prompt_domain_assignments.delete_many(where={"prompt_id": prompt_id})
        for d in body.domain_ids or []:
            await prisma.prompt_domain_assignments.create(data={"prompt_id": prompt_id, "domain_id": d})
    if body.shares is not None:
        shares = body.shares or {}
        await prisma.prompt_team_shares.delete_many(where={"prompt_id": prompt_id})
        await prisma.prompt_domain_shares.delete_many(where={"prompt_id": prompt_id})
        await prisma.prompt_user_shares.delete_many(where={"prompt_id": prompt_id})
        for tid in shares.get("team_ids") or []:
            await prisma.prompt_team_shares.create(data={"prompt_id": prompt_id, "team_id": tid})
        for did in shares.get("domain_ids") or []:
            await prisma.prompt_domain_shares.create(data={"prompt_id": prompt_id, "domain_id": did})
        for uid in shares.get("user_ids") or []:
            await prisma.prompt_user_shares.create(data={"prompt_id": prompt_id, "user_id": uid})
    p = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_tags": {"include": {"tag": True}},
        "prompt_domain_assignments": {"include": {"domain": True}},
    })
    return schemas.PromptOut(
        id=p.id, title=p.title, description=p.description, content=p.content, author_id=p.author_id,
        visibility_mode=p.visibility_mode, created_at=p.created_at, updated_at=p.updated_at,
        use_count=p.use_count, avg_rating=p.avg_rating, rating_count=p.rating_count,
        tags=[schemas.Tag(id=pt.tag.id, key=pt.tag.key, name=pt.tag.name) for pt in p.prompt_tags],
        classified_domains=[schemas.Domain(id=pd.domain.id, key=pd.domain.key, name=pd.domain.name, parent_domain_id=pd.domain.parent_domain_id) for pd in p.prompt_domain_assignments],
    )


@router.post("/{prompt_id}/use")
async def increment_use(prompt_id: str, user=Depends(get_current_user)):
    # Visibility check
    p0 = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_team_shares": True, "prompt_domain_shares": True, "prompt_user_shares": True
    })
    if not p0 or not await prisma_visible(p0, user.id):
        raise HTTPException(status_code=404, detail="Not found")
    p = await prisma.prompts.update(where={"id": prompt_id}, data={"use_count": {"increment": 1}})
    return {"ok": True, "use_count": p.use_count}


@router.post("/{prompt_id}/rate")
async def rate_prompt(
    prompt_id: str,
    body: schemas.RatingCreate,
    user=Depends(get_current_user),
):
    # Visibility check
    p0 = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_team_shares": True, "prompt_domain_shares": True, "prompt_user_shares": True
    })
    if not p0 or not await prisma_visible(p0, user.id):
        raise HTTPException(status_code=404, detail="Not found")
    existing = await prisma.ratings.find_unique(where={"prompt_id_user_id": {"prompt_id": prompt_id, "user_id": user.id}})
    if existing:
        await prisma.ratings.update(where={"id": existing.id}, data={"stars": body.stars})
    else:
        await prisma.ratings.create(data={"prompt_id": prompt_id, "user_id": user.id, "stars": body.stars})
    # recompute
    rows = await prisma.ratings.find_many(where={"prompt_id": prompt_id})
    count = len(rows)
    avg = sum(r.stars for r in rows) / count if count else None
    await prisma.prompts.update(where={"id": prompt_id}, data={"rating_count": count, "avg_rating": avg})
    return {"ok": True, "avg_rating": avg, "rating_count": count}


@router.get("/{prompt_id}/comments", response_model=list[schemas.CommentOut])
async def list_comments(prompt_id: str, user=Depends(get_current_user)):
    # Visibility check
    p0 = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_team_shares": True, "prompt_domain_shares": True, "prompt_user_shares": True
    })
    if not p0 or not await prisma_visible(p0, user.id):
        raise HTTPException(status_code=404, detail="Not found")
    comments = await prisma.comments.find_many(where={"prompt_id": prompt_id}, order={"created_at": "desc"})
    return comments


@router.post("/{prompt_id}/comments", response_model=schemas.CommentOut)
async def create_comment(prompt_id: str, body: schemas.CommentCreate, user=Depends(get_current_user)):
    # Visibility check
    p0 = await prisma.prompts.find_unique(where={"id": prompt_id}, include={
        "prompt_team_shares": True, "prompt_domain_shares": True, "prompt_user_shares": True
    })
    if not p0 or not await prisma_visible(p0, user.id):
        raise HTTPException(status_code=404, detail="Not found")
    comment = await prisma.comments.create(data={"prompt_id": prompt_id, "user_id": user.id, "text": body.text})
    return comment


