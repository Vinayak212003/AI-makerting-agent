"""OpenRouter LLM client: retries, backoff, 429 handling, structured JSON output."""
from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Sequence, Type

import requests
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.services.json_utils import parse_json_loose, schema_hint, to_model
from app.services.mock_data import dummy_instance
from app.services.rate_limit import RateLimitExceeded, SlidingWindowLimiter

logger = logging.getLogger(__name__)

Messages = Sequence[dict[str, str]]


# ----------------------------- errors ---------------------------------
class LLMError(RuntimeError):
    """Base class for all LLM failures. Messages are always user-safe."""


class LLMAuthError(LLMError):
    pass


class LLMRateLimitError(LLMError):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMBadRequestError(LLMError):
    pass


class StructuredOutputError(LLMError):
    pass


class MissingCredentialsError(LLMError):
    pass


JSON_SYSTEM_SUFFIX = (
    "\n\nOUTPUT RULES:\n"
    "- Reply with a single valid JSON object only.\n"
    "- No markdown fences, no commentary before or after the JSON.\n"
    "- Use empty strings or empty arrays for anything you genuinely do not know.\n"
    "- Never invent statistics, competitor facts, or performance numbers."
)


# ----------------------------- base -----------------------------------
class BaseLLM(ABC):
    """Common interface used by every graph node (easy to fake in tests)."""

    def __init__(self) -> None:
        self.call_count = 0

    @abstractmethod
    def complete(self, messages: Messages, *, purpose: str = "general",
                 temperature: float = 0.4, max_tokens: int | None = None) -> str:
        ...

    @abstractmethod
    def complete_json(self, messages: Messages, model_cls: Type[BaseModel], *,
                      purpose: str = "general", temperature: float = 0.2,
                      max_tokens: int | None = None) -> BaseModel:
        ...


# --------------------------- OpenRouter -------------------------------
class OpenRouterLLM(BaseLLM):
    """Primary provider. One API key powers every reasoning step in the product."""

    def __init__(self, settings: Settings | None = None, session: Any | None = None,
                 limiter: SlidingWindowLimiter | None = None) -> None:
        super().__init__()
        self.settings = settings or get_settings()
        self._session = session or requests.Session()
        self.limiter = limiter or SlidingWindowLimiter(
            self.settings.llm_calls_per_minute, 60.0, "openrouter")
        self._model = self.settings.openrouter_model
        self._json_mode_supported = True

    # -- internals ------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        if not self.settings.openrouter_api_key:
            raise MissingCredentialsError(
                "OPENROUTER_API_KEY is not configured. Add it to your .env file "
                "(or set MOCK_LLM=true to try the workflow without a key)."
            )
        return {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.settings.app_public_url,
            "X-Title": self.settings.app_title,
        }

    @staticmethod
    def _safe_detail(response: Any) -> str:
        try:
            payload = response.json()
            detail = payload.get("error", {})
            if isinstance(detail, dict):
                return str(detail.get("message", ""))[:300]
            return str(detail)[:300]
        except Exception:
            return str(getattr(response, "text", ""))[:300]

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.settings.openrouter_base_url}/chat/completions"
        headers = self._headers()
        attempts = max(1, self.settings.max_retries)
        last_error = "unknown error"

        for attempt in range(1, attempts + 1):
            try:
                self.limiter.acquire(timeout=20.0)
            except RateLimitExceeded as exc:
                raise LLMRateLimitError(str(exc)) from exc

            try:
                response = self._session.post(
                    url, json=payload, headers=headers,
                    timeout=self.settings.request_timeout,
                )
            except requests.Timeout as exc:
                last_error = "the model provider timed out"
                logger.warning("OpenRouter timeout (attempt %s/%s)", attempt, attempts)
                if attempt == attempts:
                    raise LLMTimeoutError(
                        "The AI provider did not respond in time. Please try again."
                    ) from exc
                time.sleep(min(2 ** attempt, 8))
                continue
            except requests.RequestException as exc:
                last_error = "a network error occurred while contacting the AI provider"
                logger.warning("OpenRouter network error: %s", type(exc).__name__)
                if attempt == attempts:
                    raise LLMError(f"{last_error}. Check your connection and retry.") from exc
                time.sleep(min(2 ** attempt, 8))
                continue

            status = getattr(response, "status_code", 500)

            if status == 429:
                retry_after = 0.0
                try:
                    retry_after = float(response.headers.get("Retry-After", 0) or 0)
                except (TypeError, ValueError):
                    retry_after = 0.0
                wait = retry_after or min(2 ** attempt, 10)
                logger.warning("OpenRouter 429 — backing off %.1fs", wait)
                if attempt == attempts:
                    raise LLMRateLimitError(
                        "The AI provider is rate limiting requests right now. "
                        "Wait a few seconds and try again."
                    )
                time.sleep(wait)
                continue

            if status in (401, 403):
                raise LLMAuthError(
                    "OpenRouter rejected the API key. Check OPENROUTER_API_KEY in your .env."
                )

            if status == 404:
                raise LLMBadRequestError(
                    f"Model '{payload.get('model')}' was not found on OpenRouter. "
                    "Check OPENROUTER_MODEL."
                )

            if status >= 500:
                logger.warning("OpenRouter %s (attempt %s/%s)", status, attempt, attempts)
                if attempt == attempts:
                    raise LLMError("The AI provider is temporarily unavailable. Try again shortly.")
                time.sleep(min(2 ** attempt, 8))
                continue

            if status >= 400:
                detail = self._safe_detail(response)
                if "response_format" in detail or "json_schema" in detail:
                    raise LLMBadRequestError("__NO_JSON_MODE__")
                if "model" in detail.lower() and self.settings.openrouter_fallback_model \
                        and payload.get("model") != self.settings.openrouter_fallback_model:
                    logger.warning("Falling back to %s", self.settings.openrouter_fallback_model)
                    payload = {**payload, "model": self.settings.openrouter_fallback_model}
                    self._model = self.settings.openrouter_fallback_model
                    continue
                raise LLMBadRequestError(f"The AI provider rejected the request: {detail}")

            try:
                data = response.json()
            except Exception as exc:
                raise LLMError("The AI provider returned an unreadable response.") from exc

            self.call_count += 1
            return data

        raise LLMError(f"AI request failed: {last_error}.")

    @staticmethod
    def _content(data: dict[str, Any]) -> str:
        try:
            choice = data["choices"][0]
            message = choice.get("message") or {}
            content = message.get("content")
            if isinstance(content, list):  # some providers return content parts
                content = "".join(part.get("text", "") for part in content)
            return (content or "").strip()
        except (KeyError, IndexError, TypeError):
            return ""

    # -- public API ------------------------------------------------------
    def complete(self, messages: Messages, *, purpose: str = "general",
                 temperature: float = 0.4, max_tokens: int | None = None) -> str:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": list(messages),
            "temperature": temperature,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens
        logger.debug("LLM call (%s)", purpose)
        text = self._content(self._post(payload))
        if not text:
            raise LLMError("The AI provider returned an empty response.")
        return text

    def complete_json(self, messages: Messages, model_cls: Type[BaseModel], *,
                      purpose: str = "general", temperature: float = 0.2,
                      max_tokens: int | None = None) -> BaseModel:
        msgs = list(messages)
        if msgs and msgs[0].get("role") == "system":
            msgs[0] = {**msgs[0], "content": msgs[0]["content"] + JSON_SYSTEM_SUFFIX}
        else:
            msgs.insert(0, {"role": "system", "content": JSON_SYSTEM_SUFFIX.strip()})

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": msgs,
            "temperature": temperature,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens
        if self._json_mode_supported:
            payload["response_format"] = {"type": "json_object"}

        try:
            raw = self._content(self._post(payload))
        except LLMBadRequestError as exc:
            if "__NO_JSON_MODE__" not in str(exc):
                raise
            self._json_mode_supported = False
            payload.pop("response_format", None)
            raw = self._content(self._post(payload))

        instance, error = to_model(model_cls, parse_json_loose(raw))
        if instance is not None:
            return instance

        # One repair attempt: show the model its own broken output + the schema.
        logger.warning("Structured output invalid for %s (%s). Repairing.",
                       model_cls.__name__, error[:120])
        repair_messages = [
            {"role": "system", "content":
                "You repair malformed JSON. Return ONLY a valid JSON object matching the schema."},
            {"role": "user", "content":
                f"SCHEMA:\n{schema_hint(model_cls)}\n\nVALIDATION ERROR:\n{error}\n\n"
                f"BROKEN OUTPUT:\n{raw[:6000]}\n\nReturn the corrected JSON object only."},
        ]
        repair_payload = {**payload, "messages": repair_messages, "temperature": 0.0}
        repair_payload.pop("response_format", None)
        repaired = self._content(self._post(repair_payload))
        instance, error2 = to_model(model_cls, parse_json_loose(repaired))
        if instance is not None:
            return instance
        raise StructuredOutputError(
            f"The AI response could not be converted into a valid {model_cls.__name__}."
        )


# ------------------------------ mock ----------------------------------
class MockLLM(BaseLLM):
    """Offline provider: deterministic output so the full workflow is demoable."""

    def __init__(self, settings: Settings | None = None) -> None:
        super().__init__()
        self.settings = settings or get_settings()

    def complete(self, messages: Messages, *, purpose: str = "general",
                 temperature: float = 0.4, max_tokens: int | None = None) -> str:
        self.call_count += 1
        return f"[mock:{purpose}] This is placeholder text generated without an LLM provider."

    def complete_json(self, messages: Messages, model_cls: Type[BaseModel], *,
                      purpose: str = "general", temperature: float = 0.2,
                      max_tokens: int | None = None) -> BaseModel:
        self.call_count += 1
        from app.models.extraction import ExtractionResult, ScopeDecision
        from app.models.quality import QualityReport

        if model_cls is ExtractionResult:
            last_user = ""
            for msg in reversed(list(messages)):
                if msg.get("role") == "user":
                    last_user = msg.get("content", "")
                    break
            return ExtractionResult(updates=_naive_extract(last_user))
        if model_cls is ScopeDecision:
            return ScopeDecision(on_topic=True, kind="marketing", reason="mock mode")
        if model_cls is QualityReport:
            return QualityReport(passed=True, score=85,
                                 assumptions=["Mock mode: output is placeholder content."])
        return dummy_instance(model_cls)


_MOCK_PATTERNS: list[tuple[str, str]] = [
    ("linkedin", "channels"), ("instagram", "channels"), ("email", "channels"),
    ("google ads", "channels"), ("seo", "channels"),
]


def _naive_extract(text: str) -> dict[str, Any]:
    """Very small keyword extractor used only in mock mode."""
    updates: dict[str, Any] = {}
    lowered = (text or "").lower()
    if not lowered.strip():
        return updates
    channels = [label for token, field in _MOCK_PATTERNS if token in lowered
                for label in [token.title()] if field == "channels"]
    if channels:
        updates["channels"] = channels
    for token, field in (("lead", "primary_goal"), ("awareness", "primary_goal"),
                         ("sales", "primary_goal"), ("signup", "primary_goal")):
        if token in lowered:
            updates.setdefault("primary_goal", f"{token} generation")
    if len(lowered.split()) > 6:
        updates.setdefault("extra_notes", text.strip()[:400])
    return updates


def build_llm(settings: Settings | None = None) -> BaseLLM:
    settings = settings or get_settings()
    if settings.mock_llm or not settings.has_llm_key:
        if not settings.mock_llm:
            logger.warning("No OPENROUTER_API_KEY found — falling back to MockLLM.")
        return MockLLM(settings)
    return OpenRouterLLM(settings)
