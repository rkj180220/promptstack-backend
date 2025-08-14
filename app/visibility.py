from __future__ import annotations

from typing import Iterable
from sqlalchemy.orm import Session

from . import models


def user_team_ids(db: Session, user_id: str) -> set[str]:
    q = (
        db.query(models.TeamMembership.team_id)
        .filter(models.TeamMembership.user_id == user_id)
        .all()
    )
    return {t[0] for t in q}


def is_prompt_visible_to_user(db: Session, prompt: models.Prompt, user: models.User) -> bool:
    mode = prompt.visibility_mode
    if mode == "ORG":
        return True
    if prompt.author_id == user.id and mode in {"PRIVATE", "CUSTOM", "TEAM", "DOMAIN"}:
        return True
    if mode == "TEAM":
        user_teams = user_team_ids(db, user.id)
        prompt_teams = {t.id for t in prompt.share_teams}
        return len(user_teams.intersection(prompt_teams)) > 0
    if mode == "DOMAIN":
        user_domains = {
            d[0]
            for d in db.query(models.UserDomain.domain_id).filter(models.UserDomain.user_id == user.id).all()
        }
        prompt_domains = {d.id for d in prompt.share_domains}
        return len(user_domains.intersection(prompt_domains)) > 0
    if mode == "CUSTOM":
        if user.id in {u.id for u in prompt.share_users}:
            return True
        # Check team/domain scopes within custom shares
        if len(user_team_ids(db, user.id).intersection({t.id for t in prompt.share_teams})) > 0:
            return True
        user_domains = {
            d[0]
            for d in db.query(models.UserDomain.domain_id).filter(models.UserDomain.user_id == user.id).all()
        }
        if len(user_domains.intersection({d.id for d in prompt.share_domains})) > 0:
            return True
        return False
    if mode == "PRIVATE":
        return prompt.author_id == user.id
    return False


