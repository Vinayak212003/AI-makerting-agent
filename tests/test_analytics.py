from app.services.csv_utils import compute_derived_metrics, parse_tabular, summarize_dataset

CSV = """channel,impressions,clicks,leads,spend
LinkedIn,120000,1200,38,4200
Google,80000,1600,52,3800
"""


def test_parse_and_derive_metrics():
    parsed = parse_tabular(CSV)
    assert parsed["row_count"] == 2 and "clicks" in parsed["headers"]
    derived = compute_derived_metrics(parsed["headers"], parsed["rows"])
    assert derived["CTR"] == "1.40%" and derived["CPL"] == "88.89"


def test_missing_values_are_reported_not_invented():
    parsed = parse_tabular("channel,clicks\nLinkedIn,\nGoogle,100")
    assert any("empty cell" in w for w in parsed["warnings"])
    assert parsed["rows"][0][1] == ""


def test_ragged_rows_are_handled():
    parsed = parse_tabular("a,b,c\n1,2\n1,2,3,4")
    assert parsed["row_count"] == 2 and len(parsed["warnings"]) >= 2


def test_dataset_attaches_without_consuming_a_turn(manager):
    session = manager.start_session("marketing_analytics")
    before = session.turn_count
    manager.attach_dataset(session.session_id, CSV, "CSV upload (test.csv)")
    current = manager.get(session.session_id)
    assert current.turn_count == before
    assert "CTR" in current.context.metrics_data and current.missing_required == []


def test_summary_includes_quality_notes():
    summary = summarize_dataset(CSV)
    assert summary["markdown_table"].startswith("| channel")
    assert "ROAS" not in summary["derived_metrics"]  # no revenue column → not invented
