from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from openfooty.website_extraction import (
    ExtractionError,
    PublicWebsiteExtractor,
    SourcePolicy,
    load_source_policies,
)


class FakeResponse:
    def __init__(self, body: bytes, content_type: str = "text/html; charset=utf-8", status: int = 200, url: str = "https://example.org/page"):
        self.body = body
        self.status = status
        self.headers = {"Content-Type": content_type}
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def read(self, limit: int = -1):
        return self.body[:limit]

    def geturl(self):
        return self.url


def policy(**overrides):
    values = {
        "source_id": "fixture-source",
        "allowed_hosts": ("example.org",),
        "robots_url": "https://example.org/robots.txt",
        "min_interval_seconds": 0,
        "max_response_bytes": 100_000,
        "max_attempts": 2,
    }
    values.update(overrides)
    return SourcePolicy(**values)


def test_extracts_html_tables_and_jsonld_and_preserves_raw_evidence(tmp_path: Path):
    body = b"""<html><script type="application/ld+json">{"@type":"SportsEvent","name":"Home v Away"}</script>
    <table><tr><th>Home</th><th>Away</th></tr><tr><td>Alpha FC</td><td>Beta FC</td></tr></table></html>"""
    extractor = PublicWebsiteExtractor(
        policy(),
        tmp_path,
        opener=lambda *_args, **_kwargs: FakeResponse(body),
        robots_checker=lambda *_: True,
    )
    result = extractor.extract("https://example.org/page")
    assert result.http_status == 200
    assert result.html_tables == [[["Home", "Away"], ["Alpha FC", "Beta FC"]]]
    assert result.json_ld == [{"@type": "SportsEvent", "name": "Home v Away"}]
    assert Path(result.raw_evidence_path).read_bytes() == body
    metadata = json.loads(Path(result.metadata_path).read_text())
    assert metadata["payload_sha256"] == result.payload_sha256
    assert metadata["verification_status"] == "UNVERIFIED"
    assert metadata["prediction_use_authorized"] is False


def test_extracts_json_and_hashes_exact_bytes(tmp_path: Path):
    body = b'{"matches":[{"home":"A","away":"B"}]}'
    extractor = PublicWebsiteExtractor(
        policy(),
        tmp_path,
        opener=lambda *_args, **_kwargs: FakeResponse(body, "application/json"),
        robots_checker=lambda *_: True,
    )
    result = extractor.extract("https://example.org/data.json")
    assert result.json_data == {"matches": [{"home": "A", "away": "B"}]}
    assert result.payload_sha256 == __import__("hashlib").sha256(body).hexdigest()


@pytest.mark.parametrize("url", [
    "http://example.org/page",
    "https://user:pass@example.org/page",
    "https://not-example.org/page",
])
def test_rejects_non_https_credentials_and_non_allowlisted_hosts(tmp_path: Path, url: str):
    extractor = PublicWebsiteExtractor(policy(), tmp_path, robots_checker=lambda *_: True)
    with pytest.raises(ExtractionError):
        extractor.extract(url)


def test_robots_denial_prevents_provider_request(tmp_path: Path):
    called = []
    extractor = PublicWebsiteExtractor(
        policy(), tmp_path,
        opener=lambda *_args, **_kwargs: called.append(True),
        robots_checker=lambda *_: False,
    )
    with pytest.raises(ExtractionError, match="robots.txt disallows"):
        extractor.extract("https://example.org/page")
    assert called == []
    assert list(tmp_path.rglob("*")) == []


def test_response_size_limit_is_enforced(tmp_path: Path):
    extractor = PublicWebsiteExtractor(
        policy(max_response_bytes=3), tmp_path,
        opener=lambda *_args, **_kwargs: FakeResponse(b"1234"),
        robots_checker=lambda *_: True,
    )
    with pytest.raises(ExtractionError, match="byte limit"):
        extractor.extract("https://example.org/page")


def test_cross_host_redirect_is_rejected(tmp_path: Path):
    extractor = PublicWebsiteExtractor(
        policy(), tmp_path,
        opener=lambda *_args, **_kwargs: FakeResponse(
            b"payload", url="https://other.example/page"
        ),
        robots_checker=lambda *_: True,
    )
    with pytest.raises(ExtractionError, match="not allowlisted"):
        extractor.extract("https://example.org/page")


def test_retries_only_transient_http_errors(tmp_path: Path):
    calls = []
    def opener(*_args, **_kwargs):
        calls.append(True)
        if len(calls) == 1:
            raise HTTPError("https://example.org/page", 503, "busy", {}, None)
        return FakeResponse(b'{"ok":true}', "application/json")
    extractor = PublicWebsiteExtractor(
        policy(), tmp_path, opener=opener, robots_checker=lambda *_: True,
        sleeper=lambda _delay: None,
    )
    result = extractor.extract("https://example.org/page")
    assert len(calls) == 2
    assert result.json_data == {"ok": True}


def test_loads_unique_configured_sources():
    config = Path(__file__).resolve().parents[1] / "config" / "website_extraction_sources.toml"
    policies = load_source_policies(config)
    assert set(policies) == {"openfootball", "openligadb", "statsbomb"}
    assert policies["openfootball"].allowed_hosts == ("raw.githubusercontent.com",)
    assert policies["openligadb"].allowed_hosts == ("api.openligadb.de",)
    assert policies["statsbomb"].operation == "noncommercial_research"


def test_cli_writes_failure_report_when_extraction_fails(tmp_path: Path, monkeypatch):
    import sys
    import openfooty.website_extraction as extraction

    class BrokenExtractor:
        def __init__(self, *_args, **_kwargs):
            pass

        def extract(self, _url):
            raise ExtractionError("simulated upstream failure")

    monkeypatch.setattr(extraction, "PublicWebsiteExtractor", BrokenExtractor)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty-extract-public-source",
            "openfootball",
            "https://raw.githubusercontent.com/example/fixture.json",
            "--evidence-dir",
            str(tmp_path),
        ],
    )
    with pytest.raises(SystemExit) as error:
        extraction.main()
    assert error.value.code == 2

    reports = list((tmp_path / "openfootball").glob("failure_*.json"))
    assert len(reports) == 1
    report = json.loads(reports[0].read_text(encoding="utf-8"))
    assert report["status"] == "FAILED"
    assert report["error"] == "simulated upstream failure"
    assert report["raw_evidence_preserved"] is False
    assert report["prediction_use_authorized"] is False
