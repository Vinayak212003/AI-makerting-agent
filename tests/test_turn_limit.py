def test_turn_count_never_exceeds_max(manager):
    session = manager.start_session("campaign_planner")
    for i in range(15):
        manager.send_message(session.session_id, f"Marketing detail number {i} about our campaign")
        current = manager.get(session.session_id)
        assert current.turn_count <= current.max_turns
    assert manager.get(session.session_id).turn_count <= 8


def test_workflow_completes_within_budget(manager, fake_llm):
    fake_llm.queue_extraction({"primary_goal": "lead generation",
                               "product_or_service": "AI CRM",
                               "target_audience": "early-stage SaaS"})
    session = manager.start_session("campaign_planner")
    for _ in range(8):
        manager.send_message(session.session_id, "Here is more campaign context for the plan")
        if manager.get(session.session_id).is_completed:
            break
    final = manager.get(session.session_id)
    assert final.is_completed and final.turn_count <= final.max_turns


def test_generation_is_forced_when_budget_is_exhausted(manager):
    session = manager.start_session("email_generator")
    session.turn_count = 7
    manager.send_message(session.session_id, "A welcome email for new trial users")
    final = manager.get(session.session_id)
    assert final.final_markdown and final.turn_count <= final.max_turns


def test_opening_question_counts_as_turn_one(manager):
    session = manager.start_session("seo_generator")
    assert session.turn_count == 1 and len(session.transcript) == 1
