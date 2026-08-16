from app.models.email import EmailCampaign, EmailMessage


def test_email_sequence_renders():
    campaign = EmailCampaign(
        campaign_name="Trial nurture", email_type="lead nurture",
        sequence_structure=["Intro", "Problem", "Solution", "Social proof", "CTA"],
        emails=[EmailMessage(position=1, purpose="Introduction", subject_line="Welcome aboard",
                             body="Hi {{first_name}}", cta="Start your setup")])
    markdown = campaign.to_markdown()
    assert "Sequence Structure" in markdown and "Email 1" in markdown
    assert "{{first_name}}" in markdown and "never sends email" in markdown


def test_email_workflow_collects_required_fields(manager, fake_llm):
    fake_llm.queue_extraction({"email_type": "welcome", "primary_goal": "activation",
                               "target_audience": "new trial users"})
    session = manager.start_session("email_generator")
    manager.send_message(session.session_id, "Welcome email to activate new trial users")
    assert manager.get(session.session_id).missing_required == []


def test_refinement_is_capped(manager, fake_llm):
    fake_llm.queue_extraction({"email_type": "welcome", "primary_goal": "activation",
                               "target_audience": "trial users"}, force_generate=True)
    session = manager.start_session("email_generator")
    manager.send_message(session.session_id, "Welcome email for trial users, generate it now")
    for _ in range(5):
        manager.refine(session.session_id, "Make it bolder")
    assert manager.get(session.session_id).refinements_used <= \
        manager.settings.max_refinements
