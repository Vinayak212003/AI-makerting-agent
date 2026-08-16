"""Lightweight models used by the scope guard and the extraction node."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ScopeDecision(BaseModel):
    on_topic: bool = True
    kind: str = "marketing"          # marketing | greeting | off_topic | confirmation
    reason: str = ""
    requested_feature: str = ""


class ExtractionResult(BaseModel):
    """Structured facts pulled out of a single user message."""

    updates: dict[str, Any] = Field(default_factory=dict)
    user_confirmed: bool = False
    user_correction: bool = False
    force_generate: bool = False
    notes: str = ""
