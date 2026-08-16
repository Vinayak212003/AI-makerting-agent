"""Central feature registry — the single source of truth for routing and the UI."""
from __future__ import annotations

from app.features import (campaign_planner, competitor_analysis, content_generator,
                          email_generator, marketing_analytics, seo_generator)
from app.features.base import FeatureSpec
from app.models.session import Feature

FEATURES: dict[str, FeatureSpec] = {
    campaign_planner.SPEC.key: campaign_planner.SPEC,
    content_generator.SPEC.key: content_generator.SPEC,
    seo_generator.SPEC.key: seo_generator.SPEC,
    email_generator.SPEC.key: email_generator.SPEC,
    marketing_analytics.SPEC.key: marketing_analytics.SPEC,
    competitor_analysis.SPEC.key: competitor_analysis.SPEC,
}

FEATURE_ORDER: list[str] = list(FEATURES)

DEFAULT_FEATURE = Feature.CAMPAIGN_PLANNER.value


def get_feature(key: str) -> FeatureSpec:
    spec = FEATURES.get((key or "").strip().lower())
    if spec is None:
        raise KeyError(f"Unknown marketing feature: '{key}'. "
                       f"Valid features: {', '.join(FEATURE_ORDER)}")
    return spec


def list_features() -> list[FeatureSpec]:
    return [FEATURES[k] for k in FEATURE_ORDER]


def title_of(key: str) -> str:
    return FEATURES[key].title if key in FEATURES else key
