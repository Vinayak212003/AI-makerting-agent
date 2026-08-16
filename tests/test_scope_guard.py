from app.graph.guards import classify_scope, heuristic_scope
from app.models.session import Session, Status


def _session() -> Session:
    return Session(feature="competitor_analysis", status=Status.COLLECTING_CONTEXT.value)


def test_weather_question_is_off_topic(deps):
    decision = classify_scope("What is the weather today?", _session(), deps)
    assert decision.on_topic is False and decision.kind == "off_topic"


def test_code_request_is_off_topic(deps):
    decision = classify_scope("Write me a Python script to sort a list.", _session(), deps)
    assert decision.on_topic is False


def test_greeting_is_redirected(deps):
    decision = classify_scope("Hi, how are you?", _session(), deps)
    assert decision.on_topic is False and decision.kind == "greeting"


def test_marketing_message_is_allowed(deps):
    decision = classify_scope("We need a LinkedIn campaign for SaaS founders", _session(), deps)
    assert decision.on_topic is True


def test_short_answer_during_interview_is_allowed(deps):
    decision = classify_scope("Early-stage SaaS companies in the US", _session(), deps)
    assert decision.on_topic is True


def test_offtopic_message_does_not_consume_a_turn(manager):
    session = manager.start_session("seo_generator")
    before = session.turn_count
    result = manager.send_message(session.session_id, "What is the weather today?")
    assert result["message_kind"] == "redirect"
    assert manager.get(session.session_id).turn_count == before


def test_scope_guard_uses_no_llm_for_obvious_cases(deps, fake_llm):
    heuristic_scope("What is the weather today?", _session())
    assert fake_llm.calls == []
