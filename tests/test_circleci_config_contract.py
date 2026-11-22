from pathlib import Path


def test_github_report_publishing_is_optional_but_real_failures_are_enforced():
    config = Path(".circleci/config.yml").read_text(encoding="utf-8")

    assert 'publish_status="skipped"' in config
    assert 'publish_status="failure"' in config
    assert '[ "$publish_status" = "failure" ]' in config
    assert "reports remain available as CircleCI artifacts" in config
    assert '[ "$publish_status" != "success" ]' not in config
