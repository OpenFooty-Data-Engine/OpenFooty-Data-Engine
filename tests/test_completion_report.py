from __future__ import annotations

from openfooty.completion_report import (
    build_completion_report, render_completion_report_markdown,
    write_completion_report, write_completion_report_markdown,
)


def _queue():
    return {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "queue_sha256": "a" * 64,
        "items": [
            {"competition_id": "eng-pl", "dataset": "fixtures", "field_name": "venue", "source_id": "", "state": "MISSING"},
            {"competition_id": "eng-pl", "dataset": "fixtures", "field_name": "venue", "source_id": "", "state": "MISSING"},
            {"competition_id": "esp-laliga", "dataset": "results", "field_name": "home_score", "source_id": "srcA", "state": "CONFLICTING"},
        ],
    }


def _candidates():
    return [
        {"competition_id": "eng-pl", "dataset": "fixtures", "field_name": "venue", "source_id": "", "validator_outcome": "ACCEPT"},
        {"competition_id": "eng-pl", "dataset": "fixtures", "field_name": "venue", "source_id": "", "validator_outcome": "REJECT", "validator_reason": "QUOTE_DOES_NOT_CONTAIN_VALUE"},
        {"competition_id": "esp-laliga", "dataset": "results", "field_name": "home_score", "source_id": "srcA", "validator_outcome": "ABSTAIN", "validator_reason": "NO_PUBLISHED_KICKOFF_TIME"},
    ]


def test_report_counts_outcomes_by_competition_field_and_provider():
    report = build_completion_report(_queue(), _candidates(), generated_at_utc="2026-12-13T00:00:00Z")
    groups = {
        (row["competition_id"], row["dataset"], row["field_name"], row["provider"]): row
        for row in report["groups"]
    }
    english = groups[("eng-pl", "fixtures", "venue", "canonical")]
    assert english["queued_incomplete"] == 2
    assert english["proposed"] == 2
    assert english["accepted"] == 1
    assert english["rejected"] == 1
    assert english["abstained"] == 0

    spanish = groups[("esp-laliga", "results", "home_score", "srcA")]
    assert spanish["queued_incomplete"] == 1
    assert spanish["abstained"] == 1
    assert spanish["accepted_share_of_queued"] == 0.0

    assert report["summary"]["accepted"] == 1
    assert report["summary"]["rejected"] == 1
    assert report["summary"]["abstained"] == 1
    assert report["summary"]["abstain_reasons"] == {"NO_PUBLISHED_KICKOFF_TIME": 1}
    assert report["summary"]["reject_reasons"] == {"QUOTE_DOES_NOT_CONTAIN_VALUE": 1}
    assert spanish["abstain_reasons"] == {"NO_PUBLISHED_KICKOFF_TIME": 1}


def test_report_uses_explicit_investigated_count():
    report = build_completion_report(
        _queue(), _candidates(), investigated_items=2
    )
    assert report["coverage"] == {
        "queue_items_total": 3,
        "investigated_items": 2,
        "deferred_items": 1,
        "investigated_share": 0.6667,
    }


def test_report_joins_candidate_rows_to_the_queue_group():
    queue = {
        "current_season": "2026-27",
        "queue_sha256": "a" * 64,
        "items": [{
            "competition_id": "eng-pl",
            "dataset": "fixtures",
            "entity_key": "f1",
            "field_name": "venue",
            "source_id": "",
            "state": "MISSING",
        }],
    }
    candidates = [{
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "validator_outcome": "ACCEPT",
    }]
    report = build_completion_report(queue, candidates)
    row = report["groups"][0]
    assert row["competition_id"] == "eng-pl"
    assert row["queued_incomplete"] == 1
    assert row["accepted"] == 1
    assert row["accepted_share_of_queued"] == 1.0


def test_report_keeps_an_unqueued_candidate_visible():
    queue = {"current_season": "2026-27", "queue_sha256": "a" * 64, "items": []}
    candidates = [{
        "dataset": "fixtures",
        "entity_key": "f9",
        "field_name": "venue",
        "validator_outcome": "REJECT",
    }]
    report = build_completion_report(queue, candidates)
    row = report["groups"][0]
    assert row["competition_id"] == "unknown"
    assert row["queued_incomplete"] == 0
    assert row["rejected"] == 1


def test_report_hash_is_stable_for_the_same_inputs(tmp_path):
    first = build_completion_report(_queue(), _candidates(), generated_at_utc="2026-12-13T00:00:00Z")
    second = build_completion_report(_queue(), _candidates(), generated_at_utc="2026-12-14T00:00:00Z")
    assert first["report_sha256"] == second["report_sha256"]


def test_report_writer_is_content_addressed(tmp_path):
    report = build_completion_report(_queue(), _candidates())
    first = write_completion_report(report, tmp_path / "out")
    second = write_completion_report(report, tmp_path / "out")
    assert first == second
    assert first.name == f"completion_report_{report['report_sha256'][:16]}.json"


def test_report_markdown_summary_is_written_and_never_claims_promotion(tmp_path):
    report = build_completion_report(_queue(), _candidates())
    path = write_completion_report_markdown(report, tmp_path / "out")
    text = path.read_text(encoding="utf-8")
    assert "# AI data completion report" in text
    assert "| eng-pl | fixtures | venue | canonical | 2 | 2 | 1 | 1 | 0 |" in text
    assert "Abstain reasons: `NO_PUBLISHED_KICKOFF_TIME` 1" in text
    assert "Reject reasons: `QUOTE_DOES_NOT_CONTAIN_VALUE` 1" in text
    assert "No candidate is promoted" in text
    assert path.name == f"completion_report_{report['report_sha256'][:16]}.md"


def test_report_records_deferred_queue_items():
    queue = {
        "current_season": "2026-27",
        "queue_sha256": "a" * 64,
        "summary": {"total_items": 5091, "by_field": {"fixtures.venue": 2916}},
        "items": [{
            "competition_id": "eng-pl", "dataset": "fixtures", "entity_key": "f1",
            "field_name": "venue", "source_id": "", "state": "MISSING",
        }],
    }
    report = build_completion_report(queue, [])
    assert report["coverage"] == {
        "queue_items_total": 5091,
        "investigated_items": 1,
        "deferred_items": 5090,
        "investigated_share": 0.0002,
    }
    assert report["queue_summary"]["by_field"] == {"fixtures.venue": 2916}
    markdown = render_completion_report_markdown(report)
    assert "Queue items total: 5091" in markdown
    assert "Deferred to later runs: 5090" in markdown
