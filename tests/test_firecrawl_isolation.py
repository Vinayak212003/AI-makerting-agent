def test_no_web_calls_for_non_web_features(manager, fake_web, fake_llm):
    fake_llm.queue_extraction({"primary_goal": "leads", "product_or_service": "AI CRM",
                               "target_audience": "SaaS founders"}, force_generate=True)
    session = manager.start_session("campaign_planner")
    manager.send_message(session.session_id, "AI CRM lead gen for SaaS founders. Generate now.")
    assert fake_web.requested == []


def test_no_web_calls_during_context_collection(manager, fake_web):
    session = manager.start_session("seo_generator")
    manager.send_message(session.session_id, "Our site is https://example.com and we sell CRMs")
    assert fake_web.requested == []  # only fetched at generation time


def test_no_web_calls_for_offtopic_messages(manager, fake_web, fake_llm):
    session = manager.start_session("competitor_analysis")
    manager.send_message(session.session_id, "What is the weather today?")
    assert fake_web.requested == [] and fake_llm.calls == []


def test_each_url_is_fetched_only_once(manager, fake_web, fake_llm):
    fake_llm.queue_extraction({"product_or_service": "CRM", "competitors": ["X"]},
                              force_generate=True)
    session = manager.start_session("competitor_analysis")
    manager.attach_urls(session.session_id, ["https://example.com"])
    manager.send_message(session.session_id, "Analyze competitor X now")
    manager.regenerate(session.session_id)
    assert fake_web.requested.count("https://example.com") == 1
