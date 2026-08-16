"""Dependency container injected into every LangGraph node (keeps tests trivial)."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Sequence, Type

from pydantic import BaseModel

from app.config import Settings, get_settings
from app.services.firecrawl_client import FirecrawlClient, WebDocument, build_firecrawl
from app.services.llm import BaseLLM, LLMError, build_llm
from app.services.rate_limit import CallBudget, RateLimitExceeded

logger = logging.getLogger(__name__)


@dataclass
class Deps:
    """Everything a node needs. Swap any field with a fake in tests."""

    settings: Settings
    llm: BaseLLM
    firecrawl: FirecrawlClient
    llm_budget: CallBudget
    web_budget: CallBudget
    llm_calls: int = 0
    web_calls: int = 0
    notes: list[str] = field(default_factory=list)

    # ---------------- LLM ----------------
    def call_json(self, messages: Sequence[dict[str, str]], model_cls: Type[BaseModel],
                  *, purpose: str, temperature: float = 0.2,
                  max_tokens: int | None = None) -> BaseModel:
        self._consume_llm(purpose)
        return self.llm.complete_json(messages, model_cls, purpose=purpose,
                                      temperature=temperature, max_tokens=max_tokens)

    def call_text(self, messages: Sequence[dict[str, str]], *, purpose: str,
                  temperature: float = 0.4, max_tokens: int | None = None) -> str:
        self._consume_llm(purpose)
        return self.llm.complete(messages, purpose=purpose, temperature=temperature,
                                 max_tokens=max_tokens)

    def _consume_llm(self, purpose: str) -> None:
        try:
            self.llm_budget.consume()
        except RateLimitExceeded as exc:
            raise LLMError(
                "This session has reached its maximum number of AI calls. "
                "Start a new marketing task to continue."
            ) from exc
        self.llm_calls += 1
        logger.debug("LLM call #%s (%s)", self.llm_calls, purpose)

    # ---------------- Web ----------------
    def fetch_pages(self, urls: Sequence[str]) -> list[WebDocument]:
        """Fetch pages only when a feature genuinely needs live web content."""
        docs: list[WebDocument] = []
        for url in urls:
            if self.web_budget.remaining <= 0:
                docs.append(WebDocument(
                    url=url, ok=False,
                    error="Web page budget for this session is exhausted."))
                continue
            try:
                self.web_budget.consume()
            except RateLimitExceeded as exc:
                docs.append(WebDocument(url=url, ok=False, error=str(exc)))
                continue
            self.web_calls += 1
            docs.append(self.firecrawl.scrape(url))
        return docs

    @property
    def web_enabled(self) -> bool:
        return self.firecrawl.enabled


def build_deps(settings: Settings | None = None) -> Deps:
    settings = settings or get_settings()
    return Deps(
        settings=settings,
        llm=build_llm(settings),
        firecrawl=build_firecrawl(settings),
        llm_budget=CallBudget(settings.max_llm_calls_per_session, "llm"),
        web_budget=CallBudget(settings.max_web_pages_per_session, "firecrawl"),
    )
