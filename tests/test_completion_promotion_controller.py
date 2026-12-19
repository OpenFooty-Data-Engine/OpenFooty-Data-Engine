import json

from openfooty.completion_promotion_controller import (
    PROMOTED,
    apply_completion_promotion,
    evaluate_completion_promotion,
    rollback_completion_promotion,
)
from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMAS


def _fixture_row(**overrides):
    row = {column: "" for column in SCHEMAS["fixtures"]}
    row.update({
        "fixture_id": "openfootball:fixture:1",
        "competition_id": "eng-premier-league",
        "season_id": "eng-premier-league:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "status": "scheduled",
        "source_id": "openfootball",
        "source_url": "https://github.com/openfootball",
        "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "openfootball-v1",
        "source_record_id": "1",
    })
    row.update(overrides)
    return row


def _candidate(**overrides):
    candidate = {
        "candidate_id": "candidate-1",
        "dataset": "fixtures",
        "entity_key": "openfootball:fixture:1",
        "field_name": "kickoff_timezone",
        "current_state": "MISSING",
        "current_value": "",
        "proposed_value": "Europe/London",
        "source_url": "https://www.premierleague.com/news/1",
        "retrieved_at_utc": "2026-12-16T08:00:00Z",
        "quoted_evidence": "Kick-off is 15:00 UTC+0",
        "confidence": 0.9,
        "model_id": "gemini-test",
        "prompt_sha256": "a" * 64,
        "response_sha256": "b" * 64,
        "validator_outcome": "ACCEPT",
        "timezone_source": "Premier League official fixture page",
        "created_at_utc": "2026-12-16T08:01:00Z",
    }
    candidate.update(overrides)
    return candidate


def _decision(candidate):
    return evaluate_completion_promotion(
        candidate,
        cutoff_utc="2026-12-20T00:00:00Z",
        evidence_verification={"status": "VERIFIED", "quote_found": True},
        now_utc="2026-12-16T09:00:00Z",
    )


def test_promotable_candidate_updates_one_row_and_records_audit(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate()
    decision = _decision(candidate)
    assert decision["status"] == "PROMOTABLE"
    assert decision["stage"] == "PROMOTION_READY"

    result = apply_completion_promotion(
        decision, candidate, store,
        promotion_dir=tmp_path / "promotions",
        expected_previous="",
        now_utc="2026-12-16T09:05:00Z",
    )
    assert result["status"] == PROMOTED
    ledger = store.read("source_observations")
    assert len(ledger) == 1
    assert ledger[0]["entity_key"] == "openfootball:fixture:1"
    assert ledger[0]["field_name"] == "kickoff_timezone"
    assert ledger[0]["observed_value"] == "Europe/London"
    assert ledger[0]["source_id"] == "completion-evidence"
    assert ledger[0]["source_url"] == "https://www.premierleague.com/news/1"
    provenance = store.read("fixture_field_provenance")
    assert len(provenance) == 1
    assert provenance[0]["field_name"] == "kickoff_timezone"
    assert provenance[0]["field_value_hash"] == __import__("hashlib").sha256(
        b"Europe/London"
    ).hexdigest()
    assert provenance[0]["evidence_observation_id"] == ledger[0]["observation_id"]
    assert provenance[0]["provenance_status"] == "VERIFIED"
    row = store.read("fixtures")[0]
    assert row["kickoff_timezone"] == "Europe/London"
    assert row["source_url"] == "https://github.com/openfootball"
    audit = json.loads(open(result["audit_path"], encoding="utf-8").read())
    assert audit["before_value"] == ""
    assert audit["after_value"] == "Europe/London"
    assert audit["evidence"]["status"] == "VERIFIED"


def test_repeated_apply_is_idempotent_and_rollback_restores_value(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate()
    decision = _decision(candidate)
    first = apply_completion_promotion(
        decision, candidate, store, promotion_dir=tmp_path / "promotions",
        expected_previous="",
    )
    second = apply_completion_promotion(
        decision, candidate, store, promotion_dir=tmp_path / "promotions",
        expected_previous="",
    )
    assert second["status"] == "ALREADY_PROMOTED"
    assert second["promotion_id"] == first["promotion_id"]

    rollback = rollback_completion_promotion(first["audit_path"], store)
    assert rollback["status"] == "ROLLED_BACK"
    assert store.read("fixtures")[0]["kickoff_timezone"] == ""
    again = rollback_completion_promotion(first["audit_path"], store)
    assert again["status"] == "ALREADY_ROLLED_BACK"


def test_stale_expected_value_is_refused(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(kickoff_timezone="Europe/Paris")])
    candidate = _candidate()
    decision = _decision(candidate)
    result = apply_completion_promotion(
        decision, candidate, store, promotion_dir=tmp_path / "promotions",
        expected_previous="Europe/London",
    )
    assert result["status"] == "NOT_APPLIED"
    assert result["reason"] == "STALE_OR_CONFLICTING_EXPECTED_VALUE"
    assert store.read("fixtures")[0]["kickoff_timezone"] == "Europe/Paris"


def test_field_without_canonical_column_is_blocked(tmp_path):
    candidate = _candidate(field_name="kickoff_utc", proposed_value="2026-12-20T15:00:00Z")
    decision = _decision(candidate)
    assert decision["status"] == "BLOCKED"
    assert "CANONICAL_COLUMN_NOT_AVAILABLE" in decision["blockers"]
    assert decision["stage"] == "REJECTED"


def test_unverified_evidence_is_blocked(tmp_path):
    candidate = _candidate()
    decision = evaluate_completion_promotion(
        candidate,
        cutoff_utc="2026-12-20T00:00:00Z",
        evidence_verification={"status": "QUOTE_NOT_FOUND"},
        now_utc="2026-12-16T09:00:00Z",
    )
    assert decision["status"] == "BLOCKED"
    assert "EVIDENCE_NOT_INDEPENDENTLY_VERIFIED" in decision["blockers"]


def test_batch_runner_dry_run_does_not_write_and_apply_is_atomic(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate()
    verification = {
        "verifications": [{
            "candidate_id": candidate["candidate_id"],
            "entity_key": candidate["entity_key"],
            "field_name": candidate["field_name"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }],
    }
    dry = run_completion_promotions(
        [candidate], verification, store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert dry["mode"] == "DRY_RUN"
    assert dry["counts"]["PROMOTABLE"] == 1
    assert dry["promoted"] == 0
    assert store.read("fixtures")[0]["kickoff_timezone"] == ""

    applied = run_completion_promotions(
        [candidate], verification, store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:05:00Z",
        apply=True,
    )
    assert applied["promoted"] == 1
    assert store.read("fixtures")[0]["kickoff_timezone"] == "Europe/London"
    assert (tmp_path / "out" / f"completion_promotion_run_{applied['report_sha256'][:16]}.md").exists()


def test_kickoff_date_candidate_is_promotable_and_applied(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(kickoff_date="2026-01-10")])
    candidate = _candidate(
        field_name="kickoff_date",
        current_value="2026-01-10",
        proposed_value="2026-01-11",
        quoted_evidence="Football Charts and ESPN both record 11 January 2026",
    )
    decision = _decision(candidate)
    assert decision["status"] == "PROMOTABLE"
    result = apply_completion_promotion(
        decision, candidate, store,
        promotion_dir=tmp_path / "promotions",
        expected_previous="2026-01-10",
    )
    assert result["status"] == PROMOTED
    assert store.read("fixtures")[0]["kickoff_date"] == "2026-01-11"


def test_batch_runner_applies_multiple_fields_to_one_row(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    timezone = _candidate()
    local = _candidate(
        candidate_id="candidate-2",
        field_name="kickoff_time_local",
        proposed_value="15:00",
        quoted_evidence="Kick-off is 15:00 local time",
    )
    verification = {
        "verifications": [
            {
                "candidate_id": candidate["candidate_id"],
                "verification": {"status": "VERIFIED", "quote_found": True},
            }
            for candidate in (timezone, local)
        ],
    }
    applied = run_completion_promotions(
        [timezone, local], verification, store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:05:00Z",
        apply=True,
    )
    assert applied["promoted"] == 2
    row = store.read("fixtures")[0]
    assert row["kickoff_timezone"] == "Europe/London"
    assert row["kickoff_time_local"] == "15:00"
    assert len(store.read("source_observations")) == 2
    assert len(list((tmp_path / "promotions").glob("completion_promotion_*.json"))) == 2


def test_batch_runner_blocks_unverified_candidate(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate()
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "QUOTE_NOT_FOUND"},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
        apply=True,
    )
    assert report["counts"]["BLOCKED"] == 1
    assert report["promoted"] == 0
    assert "EVIDENCE_NOT_INDEPENDENTLY_VERIFIED" in report["results"][0]["blockers"]


def test_batch_runner_uses_fixture_kickoff_as_the_evidence_cutoff(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate()
    queue = {"items": [{
        "dataset": "fixtures",
        "entity_key": candidate["entity_key"],
        "field_name": candidate["field_name"],
        "entity": {"kickoff_date": "2026-12-15"},
    }]}
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED"},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        queue=queue,
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["results"][0]["cutoff_utc"] == "2026-12-15T23:59:59Z"
    assert report["results"][0]["status"] == "BLOCKED"
    assert "evidence_before_cutoff" in report["results"][0]["blockers"]


def test_result_fields_are_promotable_with_verified_evidence(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(status="completed")])
    candidate = _candidate(
        field_name="home_score",
        current_state="MISSING",
        proposed_value="2",
        quoted_evidence="Full-time: Arsenal 2-1 Chelsea",
        confidence=0.9,
        corroboration_count=2,
    )
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["counts"]["PROMOTABLE"] == 1
    assert report["results"][0]["blockers"] == []


def test_result_fields_still_require_independent_corroboration(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(status="completed")])
    candidate = _candidate(
        field_name="home_score",
        current_state="MISSING",
        proposed_value="2",
        quoted_evidence="Full-time: Arsenal 2-1 Chelsea",
        confidence=0.9,
        corroboration_count=1,
    )
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["counts"]["BLOCKED"] == 1
    assert "INDEPENDENT_CORROBORATION_REQUIRED" in report["results"][0]["blockers"]


def test_result_evidence_uses_the_run_cutoff_not_fixture_kickoff(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(status="completed")])
    candidate = _candidate(
        field_name="home_score",
        current_state="MISSING",
        proposed_value="2",
        quoted_evidence="Full-time: Arsenal 2-1 Chelsea",
        confidence=0.9,
        corroboration_count=2,
        retrieved_at_utc="2026-12-16T08:00:00Z",
    )
    queue = {"items": [{
        "dataset": "fixtures",
        "entity_key": candidate["entity_key"],
        "field_name": candidate["field_name"],
        "entity": {"kickoff_date": "2026-12-15"},
    }]}
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        queue=queue,
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["results"][0]["cutoff_utc"] == "2026-12-20T00:00:00Z"
    assert report["counts"]["PROMOTABLE"] == 1


def test_unsupported_field_is_reported_without_crashing(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate(field_name="unsupported_field")
    report = run_completion_promotions(
        [candidate],
        {"verifications": []},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["counts"]["BLOCKED"] == 1
    assert report["results"][0]["field_name"] == "unsupported_field"
    assert report["results"][0]["blockers"]
    assert (tmp_path / "out" / f"completion_promotion_run_{report['report_sha256'][:16]}.md").exists()


def test_promotion_creates_missing_result_row_from_verified_candidate(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _candidate(
        dataset="results",
        field_name="home_score",
        proposed_value="2",
        current_state="MISSING",
        current_value="",
        confidence=0.9,
        quoted_evidence="Final score: 2-0",
    )
    decision = evaluate_completion_promotion(
        candidate,
        cutoff_utc="2026-12-20T00:00:00Z",
        evidence_verification={"status": "VERIFIED", "quote_found": True},
        corroboration_count=2,
        now_utc="2026-12-16T09:00:00Z",
    )
    assert decision["status"] == "PROMOTABLE"

    result = apply_completion_promotion(
        decision,
        candidate,
        store,
        promotion_dir=tmp_path / "promotions",
        expected_previous="",
        now_utc="2026-12-16T09:05:00Z",
    )

    assert result["status"] == PROMOTED
    rows = store.read("results")
    assert len(rows) == 1
    assert rows[0]["fixture_id"] == "openfootball:fixture:1"
    assert rows[0]["home_score"] == "2"


def test_matching_queue_observation_supplies_corroboration(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(status="completed")])
    candidate = _candidate(
        field_name="home_score",
        current_state="MISSING",
        proposed_value="2",
        quoted_evidence="Full-time: Arsenal 2-1 Chelsea",
        confidence=0.9,
        corroboration_count=1,
    )
    queue = {"items": [{
        "dataset": "fixtures",
        "entity_key": candidate["entity_key"],
        "field_name": candidate["field_name"],
        "evidence": [{"source_id": "openfootball", "quote": "2-1"}],
        "observations": [{
            "source_id": "football-data-co-uk",
            "observed_value": "2",
        }],
    }]}
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        queue=queue,
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert report["results"][0]["blockers"] == []
    assert report["counts"]["PROMOTABLE"] == 1


def test_disagreeing_queue_observation_does_not_supply_corroboration(tmp_path):
    from openfooty.completion_promotion_controller import run_completion_promotions

    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row(status="completed")])
    candidate = _candidate(
        field_name="home_score",
        current_state="MISSING",
        proposed_value="2",
        quoted_evidence="Full-time: Arsenal 2-1 Chelsea",
        confidence=0.9,
        corroboration_count=1,
    )
    queue = {"items": [{
        "dataset": "fixtures",
        "entity_key": candidate["entity_key"],
        "field_name": candidate["field_name"],
        "evidence": [{"source_id": "openfootball", "quote": "2-1"}],
        "observations": [{
            "source_id": "football-data-co-uk",
            "observed_value": "3",
        }],
    }]}
    report = run_completion_promotions(
        [candidate],
        {"verifications": [{
            "candidate_id": candidate["candidate_id"],
            "verification": {"status": "VERIFIED", "quote_found": True},
        }]},
        store,
        cutoff_utc="2026-12-20T00:00:00Z",
        queue=queue,
        promotion_dir=tmp_path / "promotions",
        decision_dir=tmp_path / "decisions",
        output_dir=tmp_path / "out",
        now_utc="2026-12-16T09:00:00Z",
    )
    assert "INDEPENDENT_CORROBORATION_REQUIRED" in report["results"][0]["blockers"]
