from app.features.registry import FEATURE_ORDER, get_feature
from app.graph.guards import detect_feature_switch


def test_every_feature_starts_and_routes(manager):
    for key in FEATURE_ORDER:
        session = manager.start_session(key)
        assert session.feature == key
        result = manager.send_message(session.session_id, "We target B2B SaaS marketing leaders")
        assert result["status"] in {"COLLECTING_CONTEXT", "READY_TO_GENERATE", "COMPLETED"}


def test_feature_lock_blocks_silent_switch(manager):
    session = manager.start_session("seo_generator")
    result = manager.send_message(session.session_id,
                                  "Actually, switch to writing a welcome email sequence for me")
    assert result["message_kind"] == "redirect"
    assert manager.get(session.session_id).feature == "seo_generator"


def test_detect_feature_switch_is_conservative():
    assert detect_feature_switch("what keywords should we target", "seo_generator") == ""
    assert detect_feature_switch("now write an email sequence for us",
                                 "seo_generator") == "email_generator"


def test_unknown_feature_raises():
    try:
        get_feature("weather_bot")
    except KeyError as exc:
        assert "Unknown marketing feature" in str(exc)
    else:
        raise AssertionError("expected KeyError")


def test_graph_trace_visits_expected_nodes(manager):
    session = manager.start_session("campaign_planner")
    result = manager.send_message(session.session_id, "Lead generation for our AI CRM product")
    for node in ("scope_guard", "feature_router", "load_context", "extract_information",
                 "validate_required_fields", "turn_budget_check"):
        assert node in result["trace"]
