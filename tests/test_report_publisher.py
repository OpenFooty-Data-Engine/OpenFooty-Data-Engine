from scripts import publish_circleci_reports


def test_report_publisher_skips_successfully_without_token(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.delenv("GH_REPORTS_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)

    assert publish_circleci_reports.main() == 0

    output = capsys.readouterr().out
    assert "GH_REPORTS_TOKEN is not configured" in output
    assert "skipping GitHub report publishing" in output
