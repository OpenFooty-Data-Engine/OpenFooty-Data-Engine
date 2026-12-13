import hashlib

import pytest

import scripts.audit_openplay_release as audit
from scripts.audit_openplay_release import (
    download_verified,
    parse_sha256sums,
    summarize_coverage,
    summarize_data_issues,
    summarize_known_gaps,
    truthy,
)


def test_parse_sha256sums_accepts_standard_and_binary_filename_lines():
    digest_a = "a" * 64
    digest_b = "b" * 64
    parsed = parse_sha256sums(
        f"{digest_a}  matches.parquet\n{digest_b} *coverage.csv\n"
    )
    assert parsed == {"matches.parquet": digest_a, "coverage.csv": digest_b}


def test_truthy_is_explicit_and_case_insensitive():
    assert truthy("TRUE")
    assert truthy("1")
    assert not truthy("false")
    assert not truthy("")


def test_summarize_coverage_uses_only_v1_scope_rows():
    rows = [
        {
            "in_v1_scope": "true",
            "matches_played": "100",
            "matches_with_events": "99",
            "gaps": "1",
        },
        {
            "in_v1_scope": "false",
            "matches_played": "50",
            "matches_with_events": "45",
            "gaps": "5",
        },
    ]
    result = summarize_coverage(rows)
    assert result == {
        "rows": 2,
        "in_scope_rows": 1,
        "matches_played": 100,
        "matches_with_events": 99,
        "gaps": 1,
        "weighted_event_coverage_pct": 99.0,
    }


def test_summarize_known_gaps_preserves_scope():
    rows = [
        {"in_v1_scope": "True"},
        {"in_v1_scope": "False"},
        {"in_v1_scope": "true"},
    ]
    assert summarize_known_gaps(rows) == {"rows": 3, "in_scope_rows": 2}


def test_summarize_data_issues_counts_rows_and_unique_matches():
    rows = [
        {"match_id": "1", "issue": "few_events"},
        {"match_id": "1", "issue": "lineup_incomplete"},
        {"match_id": "2", "issue": "few_events"},
    ]
    assert summarize_data_issues(rows) == {
        "rows": 3,
        "unique_matches": 2,
        "issue_counts": {"few_events": 2, "lineup_incomplete": 1},
    }


def test_download_verified_checks_api_sha256_sums_and_checksums_json(
    tmp_path, monkeypatch
):
    payload = b"verified OpenPlay sample"
    digest = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(audit, "request_bytes", lambda _url: payload)
    asset = {
        "digest": f"sha256:{digest}",
        "size": len(payload),
        "browser_download_url": "https://example.test/matches.parquet",
    }
    result = download_verified(
        "matches.parquet",
        asset,
        {"matches.parquet": digest},
        tmp_path,
        {"matches.parquet": {"sha256": digest}},
    )
    assert result["github_api_digest_match"] is True
    assert result["sha256sums_match"] is True
    assert result["checksums_json_match"] is True
    assert (tmp_path / "matches.parquet").read_bytes() == payload


def test_download_verified_fails_on_checksums_json_disagreement(
    tmp_path, monkeypatch
):
    payload = b"verified OpenPlay sample"
    digest = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(audit, "request_bytes", lambda _url: payload)
    asset = {
        "digest": f"sha256:{digest}",
        "size": len(payload),
        "browser_download_url": "https://example.test/matches.parquet",
    }
    with pytest.raises(RuntimeError, match="checksums.json digest mismatch"):
        download_verified(
            "matches.parquet",
            asset,
            {"matches.parquet": digest},
            tmp_path,
            {"matches.parquet": {"sha256": "0" * 64}},
        )


def test_checksums_json_can_be_verified_by_github_digest_when_not_in_sha256sums(
    tmp_path, monkeypatch
):
    payload = b'{"matches.parquet":{"sha256":"abc"}}'
    digest = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(audit, "request_bytes", lambda _url: payload)
    asset = {
        "digest": f"sha256:{digest}",
        "size": len(payload),
        "browser_download_url": "https://example.test/checksums.json",
    }
    result = download_verified(
        "checksums.json",
        asset,
        {},
        tmp_path,
        require_sha256sums=False,
    )
    assert result["github_api_digest_match"] is True
    assert result["sha256sums_match"] is None
    assert (tmp_path / "checksums.json").read_bytes() == payload
