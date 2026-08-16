"""The shared Marketing Context reused by all six marketing workflows."""
from __future__ import annotations

import json
import re
from typing import Any, Iterable, get_args, get_origin

from pydantic import BaseModel, Field


class MarketingContext(BaseModel):
    """Structured marketing memory. No field is required for every feature."""

    # --- BUSINESS ---
    company_name: str = ""
    industry: str = ""
    product_or_service: str = ""
    business_model: str = ""
    geography: str = ""
    market: str = ""

    # --- AUDIENCE ---
    target_audience: str = ""
    icp: str = ""
    personas: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)
    customer_needs: list[str] = Field(default_factory=list)
    buying_stage: str = ""

    # --- BRAND ---
    positioning: str = ""
    value_proposition: str = ""
    differentiators: list[str] = Field(default_factory=list)
    tone_of_voice: str = ""
    brand_style: str = ""
    messaging_preferences: str = ""

    # --- GOALS ---
    primary_goal: str = ""
    secondary_goal: str = ""
    kpi_targets: list[str] = Field(default_factory=list)

    # --- CAMPAIGN ---
    campaign_name: str = ""
    campaign_theme: str = ""
    channels: list[str] = Field(default_factory=list)
    budget: str = ""
    timeline: str = ""
    offer: str = ""
    promotion: str = ""

    # --- CONTENT ---
    content_type: str = ""
    channel: str = ""
    funnel_stage: str = ""
    source_content: str = ""
    repurpose_targets: list[str] = Field(default_factory=list)

    # --- SEO ---
    seo_focus: str = ""
    website_url: str = ""
    target_keywords: list[str] = Field(default_factory=list)
    existing_content: str = ""

    # --- EMAIL ---
    email_type: str = ""
    sequence_length: str = ""
    cta: str = ""
    send_timing: str = ""

    # --- PERFORMANCE / ANALYTICS ---
    analytics_scope: str = ""
    metrics_data: str = ""
    timeframe: str = ""
    historical_metrics: str = ""
    benchmarks: str = ""
    previous_campaign_results: str = ""

    # --- COMPETITIVE ---
    competitors: list[str] = Field(default_factory=list)
    competitor_urls: list[str] = Field(default_factory=list)
    comparison_focus: str = ""

    # --- MISC ---
    constraints: list[str] = Field(default_factory=list)
    extra_notes: str = ""

    # ------------------------------------------------------------------
    @classmethod
    def list_fields(cls) -> set[str]:
        out = set()
        for name, field in cls.model_fields.items():
            ann = field.annotation
            if get_origin(ann) is list or ann is list:
                out.add(name)
        return out

    def is_filled(self, field_name: str) -> bool:
        value = getattr(self, field_name, None)
        if isinstance(value, list):
            return any(str(v).strip() for v in value)
        return bool(str(value or "").strip())

    def missing(self, fields: Iterable[str]) -> list[str]:
        return [f for f in fields if not self.is_filled(f)]

    def filled(self, fields: Iterable[str]) -> list[str]:
        return [f for f in fields if self.is_filled(f)]

    def value_text(self, field_name: str) -> str:
        value = getattr(self, field_name, "")
        if isinstance(value, list):
            return ", ".join(str(v).strip() for v in value if str(v).strip())
        return str(value or "").strip()

    def apply_updates(self, updates: dict[str, Any] | None) -> tuple[list[str], list[str]]:
        """Merge extracted values. Returns (applied_fields, ignored_keys)."""
        applied: list[str] = []
        ignored: list[str] = []
        list_fields = self.list_fields()
        for raw_key, raw_value in (updates or {}).items():
            key = FIELD_ALIASES.get(str(raw_key).strip().lower(), str(raw_key).strip().lower())
            if key not in type(self).model_fields:
                ignored.append(str(raw_key))
                continue
            if raw_value is None or raw_value == "" or raw_value == [] or raw_value == {}:
                continue
            if key in list_fields:
                if isinstance(raw_value, list):
                    items = [str(v).strip() for v in raw_value]
                else:
                    items = [p.strip() for p in re.split(r"[,;\n]+", str(raw_value))]
                items = [i for i in items if i and i.lower() not in {"none", "n/a", "unknown"}]
                if not items:
                    continue
                current = list(getattr(self, key) or [])
                seen = {c.strip().lower() for c in current}
                for item in items:
                    if item.lower() not in seen:
                        current.append(item)
                        seen.add(item.lower())
                setattr(self, key, current)
            else:
                if isinstance(raw_value, (dict, list)):
                    text = json.dumps(raw_value, ensure_ascii=False)
                else:
                    text = str(raw_value)
                text = text.strip()
                if not text or text.lower() in {"none", "n/a", "unknown", "not specified"}:
                    continue
                setattr(self, key, text)
            applied.append(key)
        return applied, ignored

    def add_urls(self, urls: Iterable[str], prefer_competitor: bool = False) -> list[str]:
        added: list[str] = []
        for url in urls:
            url = url.strip().rstrip(".,);")
            if not url:
                continue
            if prefer_competitor or self.website_url:
                if url not in self.competitor_urls and url != self.website_url:
                    self.competitor_urls = [*self.competitor_urls, url]
                    added.append(url)
            else:
                self.website_url = url
                added.append(url)
        return added

    def pending_urls(self, fetched: Iterable[str]) -> list[str]:
        done = {u.strip().lower() for u in fetched}
        candidates = ([self.website_url] if self.website_url else []) + list(self.competitor_urls)
        out: list[str] = []
        for url in candidates:
            key = url.strip().lower()
            if key and key not in done and key not in {o.strip().lower() for o in out}:
                out.append(url.strip())
        return out

    def summary_lines(self, fields: Iterable[str] | None = None) -> list[str]:
        names = list(fields) if fields else list(type(self).model_fields)
        lines = []
        for name in names:
            if self.is_filled(name):
                text = self.value_text(name)
                if len(text) > 400:
                    text = text[:400] + " …(truncated)"
                lines.append(f"- {LABELS.get(name, name.replace('_', ' ').title())}: {text}")
        return lines

    def as_prompt_block(self, fields: Iterable[str] | None = None) -> str:
        lines = self.summary_lines(fields)
        return "\n".join(lines) if lines else "- (no structured context captured yet)"


LABELS: dict[str, str] = {
    "company_name": "Company", "industry": "Industry",
    "product_or_service": "Product / service", "business_model": "Business model",
    "geography": "Geography", "market": "Market",
    "target_audience": "Target audience", "icp": "ICP", "personas": "Personas",
    "pain_points": "Pain points", "customer_needs": "Customer needs",
    "buying_stage": "Buying stage", "positioning": "Positioning",
    "value_proposition": "Value proposition", "differentiators": "Differentiators",
    "tone_of_voice": "Tone of voice", "brand_style": "Brand style",
    "messaging_preferences": "Messaging preferences", "primary_goal": "Primary goal",
    "secondary_goal": "Secondary goal", "kpi_targets": "KPI targets",
    "campaign_name": "Campaign name", "campaign_theme": "Campaign theme",
    "channels": "Channels", "budget": "Budget", "timeline": "Timeline",
    "offer": "Offer", "promotion": "Promotion", "content_type": "Content type",
    "channel": "Channel", "funnel_stage": "Funnel stage",
    "source_content": "Source content", "repurpose_targets": "Repurpose into",
    "seo_focus": "SEO focus", "website_url": "Website URL",
    "target_keywords": "Target keywords", "existing_content": "Existing content",
    "email_type": "Email type", "sequence_length": "Sequence length", "cta": "CTA",
    "send_timing": "Send timing", "analytics_scope": "Analytics scope",
    "metrics_data": "Performance data", "timeframe": "Timeframe",
    "historical_metrics": "Historical metrics", "benchmarks": "Benchmarks",
    "previous_campaign_results": "Previous results", "competitors": "Competitors",
    "competitor_urls": "Competitor URLs", "comparison_focus": "Comparison focus",
    "constraints": "Constraints", "extra_notes": "Notes",
}

FIELD_ALIASES: dict[str, str] = {
    "product": "product_or_service", "service": "product_or_service",
    "offering": "product_or_service", "audience": "target_audience",
    "customer": "target_audience", "customers": "target_audience",
    "goal": "primary_goal", "objective": "primary_goal",
    "campaign_objective": "primary_goal", "kpi": "kpi_targets", "kpis": "kpi_targets",
    "channel_list": "channels", "platforms": "channels", "platform": "channel",
    "tone": "tone_of_voice", "voice": "tone_of_voice", "brand_voice": "tone_of_voice",
    "region": "geography", "location": "geography", "country": "geography",
    "keywords": "target_keywords", "keyword": "target_keywords",
    "url": "website_url", "site": "website_url", "website": "website_url",
    "campaign_timeline": "timeline", "duration": "timeline",
    "usp": "value_proposition", "unique_value": "value_proposition",
    "call_to_action": "cta", "data": "metrics_data", "metrics": "metrics_data",
    "competitor": "competitors", "competitor_list": "competitors",
    "notes": "extra_notes", "additional_notes": "extra_notes",
}

CONTEXT_FIELDS: list[str] = list(MarketingContext.model_fields)
