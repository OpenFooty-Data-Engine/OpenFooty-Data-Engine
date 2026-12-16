from io import BytesIO
from urllib.error import HTTPError

import pytest

from openfooty.evidence_retrieval import (
    EvidenceRetrievalError,
    retrieve_evidence,
    verify_candidate_evidence,
    write_evidence_verification,
)


class FakeResponse:
    def __init__(self, body: bytes, *, status=200, content_type="text/html; charset=utf-8", url="https://www.premierleague.com/news/1"):
        self._body = BytesIO(body)
        self.status = status
        self.headers = {"Content-Type": content_type}
        self._url = url

    def read(self, size=-1):
        return self._body.read(size)

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_retrieves_page_and_verifies_quote_in_html(tmp_path):
    body = b"<html><body><p>Kick-off is <b>15:00</b> UTC+0 at the stadium.</p></body></html>"
    result = retrieve_evidence(
        "https://www.premierleague.com/news/1",
        "Kick-off is 15:00 UTC+0",
        tmp_path,
        opener=lambda *a, **k: FakeResponse(body),
    )
    assert result.status == "VERIFIED"
    assert result.quote_found is True
    assert result.content_sha256
    assert result.artifact_path and result.artifact_path.endswith(".raw")
    assert (tmp_path / result.artifact_path.split("/")[-1]).exists()


def test_missing_quote_is_not_verified(tmp_path):
    result = retrieve_evidence(
        "https://www.premierleague.com/news/1",
        "Kick-off is 19:45 UTC+0",
        tmp_path,
        opener=lambda *a, **k: FakeResponse(b"<html><body>Different text</body></html>"),
    )
    assert result.status == "QUOTE_NOT_FOUND"
    assert result.quote_found is False


def test_non_allowlisted_and_aggregator_hosts_are_rejected(tmp_path):
    with pytest.raises(EvidenceRetrievalError, match="not allowlisted"):
        retrieve_evidence("https://example.com/page", "quote", tmp_path)
    with pytest.raises(EvidenceRetrievalError, match="aggregator"):
        retrieve_evidence("https://www.sofascore.com/page", "quote", tmp_path)


def test_http_error_is_recorded_without_claiming_verification(tmp_path):
    def opener(*args, **kwargs):
        raise HTTPError("https://www.premierleague.com/news/1", 404, "Not Found", {}, BytesIO(b"missing"))

    result = retrieve_evidence(
        "https://www.premierleague.com/news/1", "quote", tmp_path, opener=opener,
    )
    assert result.status == "HTTP_ERROR"
    assert result.http_status == 404
    assert result.quote_found is False


def test_oversized_content_is_rejected(tmp_path):
    result = retrieve_evidence(
        "https://www.premierleague.com/news/1",
        "quote",
        tmp_path,
        opener=lambda *a, **k: FakeResponse(b"x" * 50),
        max_bytes=10,
    )
    assert result.status == "CONTENT_TOO_LARGE"


def test_batch_artifact_is_content_addressed_and_candidate_envelope_is_returned(tmp_path):
    candidate = {
        "candidate_id": "c1",
        "entity_key": "fixture:1",
        "field_name": "venue",
        "source_url": "https://www.premierleague.com/news/1",
        "quoted_evidence": "Venue: Stadium",
    }
    verification = verify_candidate_evidence(
        candidate, tmp_path, opener=lambda *a, **k: FakeResponse(b"<p>Venue: Stadium</p>"),
    )
    path = write_evidence_verification([candidate], [verification], tmp_path)
    assert path.exists()
    assert verification["status"] == "VERIFIED"
    assert path.read_text(encoding="utf-8").count("VERIFIED") == 1


def test_https_downgrade_in_final_url_is_not_treated_as_verified(tmp_path):
    result = retrieve_evidence(
        "https://www.premierleague.com/news/1",
        "quote",
        tmp_path,
        opener=lambda *a, **k: FakeResponse(
            b"<p>quote</p>", url="http://www.premierleague.com/news/1"
        ),
    )
    assert result.status == "HTTP_ERROR"
    assert result.reason == "REDIRECT_HOST_NOT_ALLOWED"
    assert result.quote_found is False


def test_batch_verification_records_invalid_citations_without_aborting(tmp_path):
    from openfooty.evidence_retrieval import verify_candidates

    results = verify_candidates(
        [
            {"candidate_id": "bad", "source_url": "http://example.com", "quoted_evidence": "x"},
            {"candidate_id": "good", "source_url": "https://www.premierleague.com/news/1", "quoted_evidence": "Venue"},
        ],
        tmp_path,
        opener=lambda *a, **k: FakeResponse(b"<p>Venue</p>"),
    )
    assert [row["status"] for row in results] == ["INVALID_CITATION", "VERIFIED"]


def test_repeated_retrieval_reuses_content_addressed_artifacts(tmp_path):
    body = b"<p>Venue: Stadium</p>"
    first = retrieve_evidence(
        "https://www.premierleague.com/news/1", "Venue: Stadium", tmp_path,
        opener=lambda *a, **k: FakeResponse(body),
    )
    second = retrieve_evidence(
        "https://www.premierleague.com/news/1", "Venue: Stadium", tmp_path,
        opener=lambda *a, **k: FakeResponse(body),
    )
    assert first.status == second.status == "VERIFIED"
    assert first.artifact_path == second.artifact_path
    assert len(list(tmp_path.glob("evidence_*.raw"))) == 1
    assert len(list(tmp_path.glob("evidence_*.json"))) == 1
