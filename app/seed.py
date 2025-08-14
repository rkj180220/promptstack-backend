from __future__ import annotations

from sqlalchemy.orm import Session
from . import models


def seed_static(db: Session) -> None:
    # Teams
    team = db.query(models.Team).filter(models.Team.name == "General").first()
    if not team:
        team = models.Team(name="General")
        db.add(team)

    # Domains
    for key, name in [("general", "General"), ("engineering", "Engineering"), ("marketing", "Marketing")]:
        if not db.query(models.Domain).filter(models.Domain.key == key).first():
            db.add(models.Domain(key=key, name=name))

    # Tags examples (optional)
    for key, name in [("prompting", "Prompting"), ("analysis", "Analysis"), ("email", "Email")]:
        if not db.query(models.Tag).filter(models.Tag.key == key).first():
            db.add(models.Tag(key=key, name=name))

    db.commit()


