"""Pydantic schemas for the role-specific AI assistant endpoints."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MentorLogCategory


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatAssistantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=20)


class ChatAssistantOut(BaseModel):
    reply: str = Field(min_length=1)
    suggested_actions: list[str] = Field(default_factory=list, min_length=1, max_length=5)


class DraftRequestIn(BaseModel):
    mentor_id: uuid.UUID


class DraftRequestOut(BaseModel):
    draft_message: str = Field(min_length=1)
    match_reasons: list[str] = Field(min_length=2, max_length=3)


class SessionPrepOut(BaseModel):
    questions: list[str] = Field(min_length=3, max_length=5)
    prep_checklist: list[str] = Field(min_length=1, max_length=8)


class AgendaIn(BaseModel):
    mentorship_id: uuid.UUID
    topic: str = Field(min_length=1, max_length=150)


class AgendaOut(BaseModel):
    agenda: str = Field(min_length=1)


class SessionLogDraftOut(BaseModel):
    suggested_category: MentorLogCategory
    draft_notes: str = Field(min_length=1)


class SmartRepliesOut(BaseModel):
    replies: list[str] = Field(min_length=3, max_length=3)


class CaseBriefOut(BaseModel):
    summary_bullets: list[str] = Field(min_length=3, max_length=3)
    recommended_action: Literal["RESOLVE", "REJECT", "MEDIATE"]
    rationale: str = Field(min_length=1)


class MentorRecommendationItem(BaseModel):
    mentor_id: uuid.UUID
    match_reason: str = Field(min_length=1)


class MentorRankingOut(BaseModel):
    recommendations: list[MentorRecommendationItem] = Field(max_length=3)


class MentorRecommendationOut(MentorRecommendationItem):
    full_name: str


class MentorRecommendationsOut(BaseModel):
    recommendations: list[MentorRecommendationOut]


class InsightsOut(BaseModel):
    highlights: list[str] = Field(min_length=1)
    top_topics: list[str] = Field(min_length=1)
    risk_flags: list[str]
