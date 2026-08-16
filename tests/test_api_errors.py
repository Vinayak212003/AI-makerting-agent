import requests

from app.config import get_settings
from app.services.firecrawl_client import FirecrawlClient
from app.services.llm import (LLMAuthError, LLMRateLimitError, LLMTimeoutError, OpenRouterLLM)
from app.services.rate_limit import CallBudget, RateLimitExceeded, SlidingWindowLimiter


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}
        self.text = str(self._payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, behaviours):
        self.behaviours = list(behaviours)
        self.calls = 0

    def post(self, *args, **kwargs):
        self.calls += 1
        item = self.behaviours.pop(0) if self.behaviours else FakeResponse()
        if isinstance(item, Exception):
            raise item
        return item


def _llm(session, **overrides):
    settings = get_settings()
    settings = settings.__class__(**{**settings.__dict__,
                                     "openrouter_api_key": "test-key",
                                     "mock_llm": False, "max_retries": 2, **overrides})
    return OpenRouterLLM(settings=settings, session=session,
                         limiter=SlidingWindowLimiter(100, 60, "test"))


def test_http_429_is_retried_then_raises_friendly_error():
    session = FakeSession([FakeResponse(429, headers={"Retry-After": "0"}),
                           FakeResponse(429, headers={"Retry-After": "0"})])
    try:
        _llm(session).complete([{"role": "user", "content": "hi"}], purpose="t")
    except LLMRateLimitError as exc:
        assert "rate limit" in str(exc).lower() and session.calls == 2
    else:
        raise AssertionError("expected LLMRateLimitError")


def test_429_then_success_recovers():
    ok = FakeResponse(200, {"choices": [{"message": {"content": "done"}}]})
    session = FakeSession([FakeResponse(429, headers={"Retry-After": "0"}), ok])
    assert _llm(session).complete([{"role": "user", "content": "hi"}], purpose="t") == "done"


def test_timeout_is_handled():
    session = FakeSession([requests.Timeout(), requests.Timeout()])
    try:
        _llm(session).complete([{"role": "user", "content": "hi"}], purpose="t")
    except LLMTimeoutError as exc:
        assert "did not respond in time" in str(exc)
    else:
        raise AssertionError("expected LLMTimeoutError")


def test_auth_error_never_leaks_the_key():
    session = FakeSession([FakeResponse(401, {"error": {"message": "bad key sk-abcdef"}})])
    try:
        _llm(session).complete([{"role": "user", "content": "hi"}], purpose="t")
    except LLMAuthError as exc:
        assert "sk-abcdef" not in str(exc) and "OPENROUTER_API_KEY" in str(exc)
    else:
        raise AssertionError("expected LLMAuthError")


def test_firecrawl_429_returns_failed_document():
    settings = get_settings()
    settings = settings.__class__(**{**settings.__dict__, "firecrawl_api_key": "fc-test",
                                     "max_retries": 1})
    client = FirecrawlClient(settings=settings,
                             session=FakeSession([FakeResponse(429)]),
                             limiter=SlidingWindowLimiter(100, 60, "t"))
    doc = client.scrape("https://example.com")
    assert doc.ok is False and "rate limit" in doc.error.lower()


def test_firecrawl_empty_content_is_flagged():
    settings = get_settings()
    settings = settings.__class__(**{**settings.__dict__, "firecrawl_api_key": "fc-test"})
    client = FirecrawlClient(settings=settings,
                             session=FakeSession([FakeResponse(200, {"data": {"markdown": ""}})]),
                             limiter=SlidingWindowLimiter(100, 60, "t"))
    doc = client.scrape("https://example.com")
    assert doc.ok is False and "no readable content" in doc.error


def test_call_budget_and_limiter():
    budget = CallBudget(2, "b")
    budget.consume(); budget.consume()
    try:
        budget.consume()
    except RateLimitExceeded:
        pass
    else:
        raise AssertionError("budget should be exhausted")
    limiter = SlidingWindowLimiter(1, 60, "l")
    assert limiter.try_acquire() and not limiter.try_acquire()


def test_masked_keys_are_safe():
    settings = get_settings()
    assert settings.masked("sk-or-v1-supersecretvalue").endswith("ue")
    assert "supersecret" not in settings.masked("sk-or-v1-supersecretvalue")
