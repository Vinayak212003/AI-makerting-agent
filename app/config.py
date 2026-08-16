"""Environment-driven configuration. Secrets are never hardcoded or logged."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv(override=False)

logger = logging.getLogger(__name__)


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return default


def _str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_fallback_model: str = ""
    app_public_url: str = "http://localhost:8501"
    app_title: str = "AI Marketing Agent"

    firecrawl_api_key: str = ""
    firecrawl_base_url: str = "https://api.firecrawl.dev/v2"

    max_turns: int = 8
    max_refinements: int = 2
    max_llm_calls_per_session: int = 40
    max_web_pages_per_session: int = 5

    llm_calls_per_minute: int = 20
    firecrawl_calls_per_minute: int = 6
    request_timeout: int = 90
    max_retries: int = 3

    enable_quality_check: bool = True
    enable_web_research: bool = True
    mock_llm: bool = False
    log_level: str = "INFO"

    # ---------- derived ----------
    @property
    def has_llm_key(self) -> bool:
        return bool(self.openrouter_api_key)

    @property
    def has_firecrawl_key(self) -> bool:
        return bool(self.firecrawl_api_key)

    @property
    def llm_enabled(self) -> bool:
        return self.mock_llm or self.has_llm_key

    def masked(self, key: str) -> str:
        """Return a safe, non-reversible preview of a credential."""
        if not key:
            return "not set"
        if len(key) <= 8:
            return "set (****)"
        return f"set ({key[:4]}…{key[-2:]})"

    def startup_report(self) -> list[str]:
        return [
            f"OpenRouter key      : {self.masked(self.openrouter_api_key)}",
            f"OpenRouter model    : {self.openrouter_model}",
            f"Firecrawl key       : {self.masked(self.firecrawl_api_key)}",
            f"Mock LLM mode       : {self.mock_llm}",
            f"Max turns / session : {self.max_turns}",
            f"Quality check       : {self.enable_quality_check}",
            f"Web research        : {self.enable_web_research}",
        ]

    def warnings(self) -> list[str]:
        out: list[str] = []
        if not self.llm_enabled:
            out.append(
                "OPENROUTER_API_KEY is not set. Set it in .env, or set MOCK_LLM=true "
                "to explore the workflow with deterministic placeholder output."
            )
        if not self.has_firecrawl_key:
            out.append(
                "FIRECRAWL_API_KEY is not set. SEO and Competitor Analysis will still "
                "work, but they cannot read live web pages."
            )
        if self.max_turns < 3:
            out.append("MAX_TURNS below 3 will not leave room for a useful conversation.")
        return out

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            openrouter_api_key=_str("OPENROUTER_API_KEY"),
            openrouter_model=_str("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
            openrouter_base_url=_str("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"),
            openrouter_fallback_model=_str("OPENROUTER_FALLBACK_MODEL"),
            app_public_url=_str("APP_PUBLIC_URL", "http://localhost:8501"),
            app_title=_str("APP_TITLE", "AI Marketing Agent"),
            firecrawl_api_key=_str("FIRECRAWL_API_KEY"),
            firecrawl_base_url=_str("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev/v2").rstrip("/"),
            max_turns=_int("MAX_TURNS", 8),
            max_refinements=_int("MAX_REFINEMENTS", 2),
            max_llm_calls_per_session=_int("MAX_LLM_CALLS_PER_SESSION", 40),
            max_web_pages_per_session=_int("MAX_WEB_PAGES_PER_SESSION", 5),
            llm_calls_per_minute=_int("LLM_CALLS_PER_MINUTE", 20),
            firecrawl_calls_per_minute=_int("FIRECRAWL_CALLS_PER_MINUTE", 6),
            request_timeout=_int("REQUEST_TIMEOUT", 90),
            max_retries=_int("MAX_RETRIES", 3),
            enable_quality_check=_bool("ENABLE_QUALITY_CHECK", True),
            enable_web_research=_bool("ENABLE_WEB_RESEARCH", True),
            mock_llm=_bool("MOCK_LLM", False),
            log_level=_str("LOG_LEVEL", "INFO").upper(),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings.from_env()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
    )
    return settings


def reload_settings() -> Settings:
    get_settings.cache_clear()
    load_dotenv(override=True)
    return get_settings()
