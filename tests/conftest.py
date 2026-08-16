from __future__ import annotations

import os
from typing import Sequence, Type

import pytest
from pydantic import BaseModel

os.environ.setdefault("MOCK_LLM", "true")
os.environ.setdefault("OPENROUTER_API_KEY", "")
os.environ.setdefault("FIRECRAWL_API_KEY", "")

from app.config import get_settings, reload_settings  # noqa: E402
from app.models.extraction import ExtractionResult, ScopeDecision  # noqa: E402
from app.models.quality import QualityReport  # noqa: E402
from app.services.deps import Deps  # noqa: E402
from app.services.firecrawl_client import FirecrawlClient, WebDocument  # noqa: E402
from app.services.llm import BaseLLM  # noqa: E402
from app.services.mock_data import dummy_instance  # noqa: E402
from app.services.rate_limit import CallBudget  # noqa: E402
from app.services.session_manager import SessionManager  # noqa: E402


class FakeLLM(BaseLLM):
    """Scriptable LLM: queue extraction results and record every call."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []
        self.extractions: list[dict] = []
        self.quality_passed = True
        self.quality_question = "Which audience segment matters most?"
        self.fail_with: Exception | None = None

    def queue_extraction(self, updates: dict, **flags) -> None:
        self.extractions.append({"updates": updates, **flags})

    def complete(self, messages: Sequence[dict], *, purpose: str = "general",
                 temperature: float = 0.4, max_tokens: int | None = None) -> str:
        self.calls.append(purpose)
        if self.fail_with:
            raise self.fail_with
        return "What is your target audience?"

    def complete_json(self, messages: Sequence[dict], model_cls: Type[BaseModel], *,
                      purpose: str = "general", temperature: float = 0.2,
                      max_tokens: int | None = None) -> BaseModel:
        self.calls.append(purpose)
        if self.fail_with:
            raise self.fail_with
        if model_cls is ScopeDecision:
            return ScopeDecision(on_topic=True, kind="marketing")
        if model_cls is ExtractionResult:
            payload = self.extractions.pop(0) if self.extractions else {"updates": {}}
            return ExtractionResult(**payload)
        if model_cls is QualityReport:
            return QualityReport(passed=self.quality_passed, score=90 if self.quality_passed else 40,
                                 targeted_question="" if self.quality_passed else self.quality_question)
        return dummy_instance(model_cls)

    def count(self, purpose_prefix: str) -> int:
        return sum(1 for c in self.calls if c.startswith(purpose_prefix))


class FakeFirecrawl(FirecrawlClient):
    def __init__(self, enabled: bool = True) -> None:
        super().__init__(settings=get_settings())
        self.requested: list[str] = []
        self._enabled = enabled

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return self._enabled

    def scrape(self, raw_url: str) -> WebDocument:  # type: ignore[override]
        self.requested.append(raw_url)
        if not self._enabled:
            return WebDocument(url=raw_url, ok=False, error="disabled")
        return WebDocument(url=raw_url, title="Competitor", markdown="# Pricing\nFast setup.")


@pytest.fixture(autouse=True)
def _settings():
    return reload_settings()


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def fake_web() -> FakeFirecrawl:
    return FakeFirecrawl()


@pytest.fixture
def deps(fake_llm, fake_web) -> Deps:
    settings = get_settings()
    return Deps(settings=settings, llm=fake_llm, firecrawl=fake_web,
                llm_budget=CallBudget(100, "llm"), web_budget=CallBudget(5, "web"))


@pytest.fixture
def manager(deps) -> SessionManager:
    return SessionManager(deps=deps)
