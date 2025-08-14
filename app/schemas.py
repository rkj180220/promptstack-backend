from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


VisibilityMode = Literal["ORG", "TEAM", "DOMAIN", "PRIVATE", "CUSTOM"]


class Team(BaseModel):
    id: str
    name: str

    model_config = dict(from_attributes=True)


class Domain(BaseModel):
    id: str
    key: str
    name: str
    parent_domain_id: Optional[str] = None

    model_config = dict(from_attributes=True)


class Tag(BaseModel):
    id: str
    key: str
    name: str

    model_config = dict(from_attributes=True)


class User(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

    model_config = dict(from_attributes=True)


class UserMe(User):
    teams: List[Team] = []
    domains: List[Domain] = []


class PromptBase(BaseModel):
    title: str
    description: Optional[str] = None
    content: str
    tags: List[str] = []
    domain_ids: List[str] = []
    visibility_mode: VisibilityMode = Field(default="ORG")
    shares: Optional[dict] = None


class PromptCreate(PromptBase):
    pass


class PromptUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None
    domain_ids: Optional[List[str]] = None
    visibility_mode: Optional[VisibilityMode] = None
    shares: Optional[dict] = None


class PromptOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    content: str
    author_id: Optional[str]
    visibility_mode: VisibilityMode
    created_at: datetime
    updated_at: datetime
    use_count: int
    avg_rating: Optional[float] = None
    rating_count: int
    tags: List[Tag] = []
    classified_domains: List[Domain] = []

    model_config = dict(from_attributes=True)


class RatingCreate(BaseModel):
    stars: int = Field(ge=1, le=5)


class CommentCreate(BaseModel):
    text: str = Field(max_length=2000)


class CommentOut(BaseModel):
    id: str
    prompt_id: str
    user_id: str
    text: str
    created_at: datetime

    model_config = dict(from_attributes=True)


class LeaderboardItem(BaseModel):
    user_id: str
    name: str
    prompt_count: int
    total_use_count: int
    avg_rating: Optional[float]


