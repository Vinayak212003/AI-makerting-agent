from app.models.campaign import CampaignPlan


def test_multi_fact_extraction_skips_answered_questions(manager, fake_llm):
    fake_llm.queue_extraction({
        "product_or_service": "AI CRM", "target_audience": "early-stage SaaS companies",
        "market": "US", "primary_goal": "lead generation",
        "channels": ["LinkedIn"], "timeline": "30 days"})
    session = manager.start_session("campaign_planner")
    manager.send_message(session.session_id,
                         "We're launching an AI CRM for early-stage SaaS companies in the US "
                         "and want to generate leads on LinkedIn over the next 30 days.")
    context = manager.get(session.session_id).context
    assert context.product_or_service == "AI CRM"
    assert context.primary_goal == "lead generation"
    assert "LinkedIn" in context.channels
    assert manager.get(session.session_id).missing_required == []


def test_campaign_plan_renders_all_sections():
    markdown = CampaignPlan(campaign_name="Q1 Launch",
                            campaign_objective="Generate 200 MQLs").to_markdown()
    for heading in ["Campaign Objective", "Funnel Strategy", "Dependencies", "Assumptions",
                    "Risks", "Recommended Next Actions"]:
        assert heading in markdown
    assert "never launch" not in markdown.lower() or "does not launch" in markdown.lower()


def test_campaign_completes_and_locks(manager, fake_llm):
    fake_llm.queue_extraction({"product_or_service": "AI CRM", "target_audience": "SaaS founders",
                               "primary_goal": "leads"}, force_generate=True)
    session = manager.start_session("campaign_planner")
    manager.send_message(session.session_id, "AI CRM for SaaS founders, we need leads. Go ahead.")
    final = manager.get(session.session_id)
    assert final.is_completed and "Campaign Plan" in final.final_markdown
    follow_up = manager.send_message(session.session_id, "another question")
    assert "completed" in follow_up["assistant_message"].lower()
