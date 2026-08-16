from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.models.context import MarketingContext


class Status(str, Enum):
    START = "START"
    COLLECTING_CONTEXT = "COLLECTING_CONTEXT"
    READY_TO_GENERATE = "READY_TO_GENERATE"
    GENERATING = "GENERATING"
    QUALITY_CHECK = "QUALITY_CHECK"
    COMPLETED = "COMPLETED"
    REDIRECT_REQUIRED = "REDIRECT_REQUIRED"
    ERROR = "ERROR"


class Feature(str, Enum):
    CAMPAIGN_PLANNER = "campaign_planner"
    CONTENT_GENERATOR = "content_generator"
    SEO_GENERATOR = "seo_generator"
    EMAIL_GENERATOR = "email_generator"
    MARKETING_ANALYTICS = "marketing_analytics"
    COMPETITOR_ANALYSIS = "competitor_analysis"


class Message(BaseModel):
    role: str                      # "assistant" | "user" | "system"
    content: str
    kind: str = "chat"             # chat | redirect | question | confirmation | result | error
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Session(BaseModel):
    session_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    feature: str = Feature.CAMPAIGN_PLANNER.value
    status: str = Status.START.value
    turn_count: int = 0
    max_turns: int = 8
    context: MarketingContext = Field(default_factory=MarketingContext)
    transcript: list[Message] = Field(default_factory=list)
    web_documents: list[dict[str, Any]] = Field(default_factory=list)
    fetched_urls: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    awaiting_confirmation: bool = False
    confirmation_shown: bool = False
    quality_retries: int = 0
    refinements_used: int = 0
    off_topic_count: int = 0
    llm_calls: int = 0
    final_output: dict[str, Any] | None = None
    quality: dict[str, Any] | None = None
    errors: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # ------------------------------------------------------------------
    @property
    def turns_left(self) -> int:
        return max(0, self.max_turns - self.turn_count)

    @property
    def is_completed(self) -> bool:
        return self.status == Status.COMPLETED.value

    @property
    def final_markdown(self) -> str:
        return (self.final_output or {}).get("markdown", "")

    def add_message(self, role: str, content: str, kind: str = "chat") -> Message:
        message = Message(role=role, content=content, kind=kind)
        self.transcript.append(message)
        self.updated_at = datetime.now(timezone.utc)
        return message

    def transcript_dicts(self, limit: int = 24) -> list[dict[str, str]]:
        return [{"role": m.role, "content": m.content} for m in self.transcript[-limit:]]
