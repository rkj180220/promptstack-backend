from __future__ import annotations

from typing import Any, Set
from .prisma_client import prisma


async def get_user_team_ids(user_id: str) -> Set[str]:
    mems = await prisma.team_memberships.find_many(where={"user_id": user_id})
    return {m.team_id for m in mems}


async def get_user_domain_ids(user_id: str) -> Set[str]:
    rows = await prisma.user_domains.find_many(where={"user_id": user_id})
    return {r.domain_id for r in rows}


async def is_prompt_visible_to_user(prompt: Any, user_id: str) -> bool:
    mode = prompt.visibility_mode
    if mode == "ORG":
        return True
    if prompt.author_id == user_id and mode in {"PRIVATE", "CUSTOM", "TEAM", "DOMAIN"}:
        return True
    if mode == "TEAM":
        user_teams = await get_user_team_ids(user_id)
        prompt_teams = {s.team_id for s in getattr(prompt, 'prompt_team_shares', [])}
        return len(user_teams & prompt_teams) > 0
    if mode == "DOMAIN":
        user_domains = await get_user_domain_ids(user_id)
        prompt_domains = {s.domain_id for s in getattr(prompt, 'prompt_domain_shares', [])}
        return len(user_domains & prompt_domains) > 0
    if mode == "CUSTOM":
        if user_id in {s.user_id for s in getattr(prompt, 'prompt_user_shares', [])}:
            return True
        if await is_prompt_visible_to_user(_with_mode(prompt, "TEAM"), user_id):
            return True
        if await is_prompt_visible_to_user(_with_mode(prompt, "DOMAIN"), user_id):
            return True
        return False
    if mode == "PRIVATE":
        return prompt.author_id == user_id
    return False


def _with_mode(prompt: Any, mode: str) -> Any:
    class Temp:
        pass
    t = Temp()
    for k, v in prompt.__dict__.items():
        setattr(t, k, v)
    setattr(t, 'visibility_mode', mode)
    return t


