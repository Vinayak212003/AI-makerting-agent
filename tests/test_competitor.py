from app.models.competitor import CompetitorAnalysisReport, CompetitorProfile, Opportunity


def test_competitor_urls_are_captured_and_fetched(manager, fake_web, fake_llm):
    fake_llm.queue_extraction({"product_or_service": "AI CRM", "competitors": ["HubSpot"]},
                              force_generate=True)
    session = manager.start_session("competitor_analysis")
    manager.send_message(session.session_id,
                         "Compare our AI CRM with HubSpot https://hubspot.com — generate now")
    final = manager.get(session.session_id)
    assert "https://hubspot.com" in final.context.competitor_urls
    assert fake_web.requested == ["https://hubspot.com"]
    assert final.is_completed


def test_report_separates_observed_and_inferred():
    markdown = CompetitorAnalysisReport(
        competitors=[CompetitorProfile(name="HubSpot", evidence_type="observed")],
        opportunity_finder=[Opportunity(opportunity="Weekly teardown series",
                                        type="nobody_does")]).to_markdown()
    assert "Opportunity Finder" in markdown and "(observed)" in markdown
    assert "Observed vs Inferred" in markdown


def test_web_failure_degrades_gracefully(manager, fake_web, fake_llm):
    fake_web._enabled = False
    fake_llm.queue_extraction({"product_or_service": "AI CRM", "competitors": ["Pipedrive"]},
                              force_generate=True)
    session = manager.start_session("competitor_analysis")
    manager.attach_urls(session.session_id, ["https://pipedrive.com"])
    manager.send_message(session.session_id, "Analyze Pipedrive competitor messaging, generate now")
    final = manager.get(session.session_id)
    assert final.is_completed and final.final_markdown
