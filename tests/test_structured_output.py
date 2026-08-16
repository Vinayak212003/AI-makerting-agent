from app.models.campaign import CampaignPlan
from app.models.context import MarketingContext
from app.services.json_utils import find_json_blob, parse_json_loose, schema_hint, to_model


def test_parses_fenced_json():
    assert parse_json_loose('```json\n{"a": 1}\n```') == {"a": 1}


def test_parses_json_with_surrounding_prose():
    text = 'Sure! Here you go:\n{"campaign_name": "Q1"}\nHope that helps.'
    assert parse_json_loose(text)["campaign_name"] == "Q1"


def test_repairs_trailing_commas_and_smart_quotes():
    assert parse_json_loose('{"a": 1, "b": [1,2,],}') == {"a": 1, "b": [1, 2]}


def test_invalid_json_returns_none():
    assert parse_json_loose("this is not json at all") is None
    assert find_json_blob("no braces here") is None


def test_to_model_drops_unknown_keys():
    model, error = to_model(CampaignPlan, {"campaign_name": "X", "bogus_field": 1})
    assert model is not None and model.campaign_name == "X" and error == ""


def test_to_model_reports_failure_for_non_object():
    model, error = to_model(CampaignPlan, "just a string")
    assert model is None and "expected a JSON object" in error


def test_schema_hint_lists_fields():
    hint = schema_hint(CampaignPlan)
    assert '"campaign_objective"' in hint and '"funnel_strategy"' in hint


def test_context_merges_lists_without_duplicates():
    ctx = MarketingContext()
    ctx.apply_updates({"channels": "LinkedIn, Email"})
    ctx.apply_updates({"channels": ["LinkedIn", "Google Ads"]})
    assert ctx.channels == ["LinkedIn", "Email", "Google Ads"]


def test_context_ignores_unknown_and_empty_values():
    ctx = MarketingContext()
    applied, ignored = ctx.apply_updates({"favourite_colour": "blue", "budget": "",
                                          "primary_goal": "leads"})
    assert applied == ["primary_goal"] and "favourite_colour" in ignored


def test_alias_mapping_works():
    ctx = MarketingContext()
    ctx.apply_updates({"product": "AI CRM", "audience": "SaaS founders", "tone": "bold"})
    assert ctx.product_or_service == "AI CRM" and ctx.tone_of_voice == "bold"
