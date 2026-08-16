"""Firecrawl retrieval: used ONLY when live web content is genuinely required."""
from __future__ import annotations

import ipaddress
import logging
import socket
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import requests

from app.config import Settings, get_settings
from app.services.rate_limit import RateLimitExceeded, SlidingWindowLimiter

logger = logging.getLogger(__name__)

MAX_DOC_CHARS = 12000


class FirecrawlError(RuntimeError):
    """User-safe web retrieval failure."""


@dataclass
class WebDocument:
    url: str
    title: str = ""
    markdown: str = ""
    ok: bool = True
    error: str = ""
    fetched_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {"url": self.url, "title": self.title, "markdown": self.markdown,
                "ok": self.ok, "error": self.error}

    def preview(self, limit: int = 4000) -> str:
        text = self.markdown or ""
        return text[:limit] + ("\n…(truncated)" if len(text) > limit else "")


def validate_url(raw_url: str) -> str:
    """Return a safe absolute http(s) URL or raise FirecrawlError (SSRF guard)."""
    url = (raw_url or "").strip()
    if not url:
        raise FirecrawlError("No URL was provided.")
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise FirecrawlError(f"Only http/https URLs are supported (got '{parsed.scheme}').")
    host = parsed.hostname or ""
    if not host or "." not in host:
        raise FirecrawlError(f"'{raw_url}' does not look like a valid public website address.")
    if host.lower() in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
        raise FirecrawlError("Local addresses cannot be analyzed.")
    try:
        resolved = socket.gethostbyname(host)
        ip = ipaddress.ip_address(resolved)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise FirecrawlError("Private or internal addresses cannot be analyzed.")
    except socket.gaierror:
        pass  # DNS may fail offline; Firecrawl will report the real error
    except ValueError:
        pass
    return url


class FirecrawlClient:
    """Thin, defensive wrapper over the Firecrawl v2 /scrape endpoint."""

    def __init__(self, settings: Settings | None = None, session: Any | None = None,
                 limiter: SlidingWindowLimiter | None = None) -> None:
        self.settings = settings or get_settings()
        self._session = session or requests.Session()
        self.limiter = limiter or SlidingWindowLimiter(
            self.settings.firecrawl_calls_per_minute, 60.0, "firecrawl")
        self._cache: dict[str, WebDocument] = {}
        self.call_count = 0

    @property
    def enabled(self) -> bool:
        return bool(self.settings.firecrawl_api_key) and self.settings.enable_web_research

    def scrape(self, raw_url: str) -> WebDocument:
        """Fetch one page as markdown. Never raises: failures come back as ok=False."""
        try:
            url = validate_url(raw_url)
        except FirecrawlError as exc:
            return WebDocument(url=raw_url, ok=False, error=str(exc))

        if url in self._cache:
            return self._cache[url]

        if not self.enabled:
            return WebDocument(
                url=url, ok=False,
                error="Web retrieval is disabled (no FIRECRAWL_API_KEY). "
                      "Analysis will continue without live page content.",
            )

        payload = {"url": url, "formats": ["markdown"], "onlyMainContent": True}
        headers = {
            "Authorization": f"Bearer {self.settings.firecrawl_api_key}",
            "Content-Type": "application/json",
        }
        endpoint = f"{self.settings.firecrawl_base_url}/scrape"
        attempts = max(1, min(self.settings.max_retries, 3))

        for attempt in range(1, attempts + 1):
            try:
                self.limiter.acquire(timeout=15.0)
            except RateLimitExceeded as exc:
                return WebDocument(url=url, ok=False, error=str(exc))

            try:
                response = self._session.post(
                    endpoint, json=payload, headers=headers,
                    timeout=min(self.settings.request_timeout, 60),
                )
            except requests.Timeout:
                if attempt == attempts:
                    return WebDocument(url=url, ok=False,
                                       error="Page retrieval timed out.")
                time.sleep(min(2 ** attempt, 6))
                continue
            except requests.RequestException:
                return WebDocument(url=url, ok=False,
                                   error="Network error while retrieving the page.")

            status = getattr(response, "status_code", 500)
            if status == 429:
                if attempt == attempts:
                    return WebDocument(url=url, ok=False,
                                       error="Firecrawl rate limit reached. Try again shortly.")
                time.sleep(min(2 ** attempt, 8))
                continue
            if status in (401, 403):
                return WebDocument(url=url, ok=False,
                                   error="Firecrawl rejected the API key (check FIRECRAWL_API_KEY).")
            if status >= 500:
                if attempt == attempts:
                    return WebDocument(url=url, ok=False,
                                       error="Firecrawl is temporarily unavailable.")
                time.sleep(min(2 ** attempt, 6))
                continue
            if status >= 400:
                return WebDocument(url=url, ok=False,
                                   error=f"The page could not be retrieved (HTTP {status}).")

            try:
                body = response.json()
            except Exception:
                return WebDocument(url=url, ok=False,
                                   error="Firecrawl returned an unreadable response.")

            data = body.get("data", body) or {}
            markdown = (data.get("markdown") or data.get("content") or "").strip()
            metadata = data.get("metadata") or {}
            title = str(metadata.get("title") or metadata.get("ogTitle") or url)

            self.call_count += 1
            if not markdown:
                doc = WebDocument(url=url, title=title, ok=False,
                                  error="The page returned no readable content.")
            else:
                doc = WebDocument(url=url, title=title, markdown=markdown[:MAX_DOC_CHARS])
            self._cache[url] = doc
            return doc

        return WebDocument(url=url, ok=False, error="Page retrieval failed.")


def build_firecrawl(settings: Settings | None = None) -> FirecrawlClient:
    return FirecrawlClient(settings or get_settings())
