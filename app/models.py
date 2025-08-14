from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    avatar_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    memberships: Mapped[List["TeamMembership"]] = relationship(back_populates="user")
    prompts: Mapped[List["Prompt"]] = relationship(back_populates="author")


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    external_ref: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    memberships: Mapped[List["TeamMembership"]] = relationship(back_populates="team")


class TeamMembership(Base):
    __tablename__ = "team_memberships"
    __table_args__ = (UniqueConstraint("user_id", "team_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"))
    team_id: Mapped[str] = mapped_column(String, ForeignKey("teams.id", ondelete="CASCADE"))
    role: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    user: Mapped[User] = relationship(back_populates="memberships")
    team: Mapped[Team] = relationship(back_populates="memberships")


class Domain(Base):
    __tablename__ = "domains"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    key: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    parent_domain_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("domains.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    parent: Mapped[Optional["Domain"]] = relationship(remote_side=[id])


class UserDomain(Base):
    __tablename__ = "user_domains"
    __table_args__ = (UniqueConstraint("user_id", "domain_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"))
    domain_id: Mapped[str] = mapped_column(String, ForeignKey("domains.id", ondelete="CASCADE"))


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    key: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    parent_tag_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("tags.id"))
    is_curated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    alias_of_tag_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("tags.id"))

    parent: Mapped[Optional["Tag"]] = relationship(remote_side=[id])


class Prompt(Base):
    __tablename__ = "prompts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    title: Mapped[str] = mapped_column(String, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    author_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="SET NULL"))
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)  # deprecated
    visibility_mode: Mapped[str] = mapped_column(String, default="ORG")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    use_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_rating: Mapped[Optional[float]] = mapped_column(
        # Use float for simplicity across SQLite and Postgres
        # Rounded in application logic when displayed
        
        # SQLAlchemy will map to REAL/DOUBLE PRECISION accordingly
        
        # Note: None until first rating
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        float,
        nullable=True,
    )
    rating_count: Mapped[int] = mapped_column(Integer, default=0)

    author: Mapped[Optional[User]] = relationship(back_populates="prompts")
    tags: Mapped[List[Tag]] = relationship(
        secondary="prompt_tags", backref="prompts", lazy="selectin"
    )
    classified_domains: Mapped[List[Domain]] = relationship(
        secondary="prompt_domain_assignments", backref="classified_prompts", lazy="selectin"
    )
    share_teams: Mapped[List[Team]] = relationship(
        secondary="prompt_team_shares", backref="shared_prompts", lazy="selectin"
    )
    share_domains: Mapped[List[Domain]] = relationship(
        secondary="prompt_domain_shares", backref="shared_prompts", lazy="selectin"
    )
    share_users: Mapped[List[User]] = relationship(
        secondary="prompt_user_shares", backref="shared_prompts", lazy="selectin"
    )


class PromptTag(Base):
    __tablename__ = "prompt_tags"
    __table_args__ = (UniqueConstraint("prompt_id", "tag_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    tag_id: Mapped[str] = mapped_column(String, ForeignKey("tags.id", ondelete="CASCADE"))


class PromptDomainAssignment(Base):
    __tablename__ = "prompt_domain_assignments"
    __table_args__ = (UniqueConstraint("prompt_id", "domain_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    domain_id: Mapped[str] = mapped_column(String, ForeignKey("domains.id", ondelete="CASCADE"))


class PromptTeamShare(Base):
    __tablename__ = "prompt_team_shares"
    __table_args__ = (UniqueConstraint("prompt_id", "team_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    team_id: Mapped[str] = mapped_column(String, ForeignKey("teams.id", ondelete="CASCADE"))


class PromptDomainShare(Base):
    __tablename__ = "prompt_domain_shares"
    __table_args__ = (UniqueConstraint("prompt_id", "domain_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    domain_id: Mapped[str] = mapped_column(String, ForeignKey("domains.id", ondelete="CASCADE"))


class PromptUserShare(Base):
    __tablename__ = "prompt_user_shares"
    __table_args__ = (UniqueConstraint("prompt_id", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"))


class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (UniqueConstraint("prompt_id", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"))
    stars: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    prompt_id: Mapped[str] = mapped_column(String, ForeignKey("prompts.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=generate_uuid)
    actor_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String)
    resource_type: Mapped[str] = mapped_column(String)
    resource_id: Mapped[str] = mapped_column(String)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


