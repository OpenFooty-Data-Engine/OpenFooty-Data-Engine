import gzip
from io import BytesIO
from urllib.error import HTTPError

from openfooty.sitemap_discovery import (
    ACCESS_DENIED,
    SIZE_LIMIT_EXCEEDED,
    discover_sitemap_urls,
    fetch_sitemap,
    read_robots_sitemaps,
)


class Response:
    def __init__(self, url, body, *, headers=None):
        self.status = 200
        self._url = url
        self._body = BytesIO(body)
        self.headers = {"Content-Type": "application/xml", **(headers or {})}

    def read(self, size=-1):
        return self._body.read(size)

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _opener(pages):
    def open_request(request, timeout=20):
        url = request.full_url
        if url not in pages:
            raise HTTPError(url, 404, "Not Found", {}, BytesIO(b""))
        value = pages[url]
        if isinstance(value, HTTPError):
            raise value
        body, headers = value if isinstance(value, tuple) else (value, {})
        return Response(url, body, headers=headers)
    return open_request


def test_sitemap_index_is_gzipped_and_followed_to_child(tmp_path):
    child = "https://www.premierleague.com/sitemap-matches.xml"
    page = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    index = gzip.compress(
        f"<sitemapindex><sitemap><loc>{child}</loc></sitemap></sitemapindex>".encode()
    )
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            index, {"Content-Encoding": "gzip"}
        ),
        child: f"<urlset><url><loc>{page}</loc></url></urlset>".encode(),
    }
    result = discover_sitemap_urls(
        ["https://www.premierleague.com/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=_opener(pages),
        robots_checker=lambda _url: True,
    )
    assert result["urls"] == [page]
    assert result["summary"]["sitemaps_fetched"] == 2
    assert result["documents"][0]["compressed_bytes"] > 0
    assert result["documents"][0]["decompressed_bytes"] > result["documents"][0]["compressed_bytes"] // 2


def test_404_tries_alternative_sitemap_paths(tmp_path):
    page = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            f"<urlset><url><loc>{page}</loc></url></urlset>".encode()
        ),
    }
    result = discover_sitemap_urls(
        ["https://www.premierleague.com/missing-sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=_opener(pages),
        robots_checker=lambda _url: True,
    )
    assert result["urls"] == [page]
    assert result["failures"][0]["status"] == "SITEMAP_NOT_FOUND"


def test_configured_sitemap_404_does_not_try_generic_alternatives(tmp_path):
    requested = []

    def opener(request, timeout=20):
        requested.append(request.full_url)
        raise HTTPError(request.full_url, 404, "Not Found", {}, BytesIO(b""))

    result = discover_sitemap_urls(
        ["https://www.premierleague.com/news/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=opener,
        robots_checker=lambda _url: True,
        fallback_paths=False,
    )

    assert requested == ["https://www.premierleague.com/news/sitemap.xml"]
    assert result["failures"][0]["status"] == "SITEMAP_NOT_FOUND"
    assert result["summary"]["sitemaps_fetched"] == 0


def test_403_is_recorded_without_trying_alternatives(tmp_path):
    requested = []

    def opener(request, timeout=20):
        requested.append(request.full_url)
        raise HTTPError(request.full_url, 403, "Forbidden", {}, BytesIO(b""))

    result = discover_sitemap_urls(
        ["https://www.premierleague.com/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=opener,
        robots_checker=lambda _url: True,
    )
    assert requested == ["https://www.premierleague.com/sitemap.xml"]
    assert result["failures"][0]["status"] == ACCESS_DENIED
    assert result["summary"]["sitemaps_fetched"] == 0


def test_oversized_sitemap_is_rejected(tmp_path):
    pages = {"https://www.premierleague.com/sitemap.xml": b"<urlset>" + b"x" * 100}
    result = discover_sitemap_urls(
        ["https://www.premierleague.com/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=_opener(pages),
        robots_checker=lambda _url: True,
        max_bytes=20,
    )
    assert result["failures"][0]["status"] == SIZE_LIMIT_EXCEEDED


def test_invalid_sitemap_has_no_urls(tmp_path):
    pages = {"https://www.premierleague.com/sitemap.xml": b"<html>not a sitemap</html>"}
    result = discover_sitemap_urls(
        ["https://www.premierleague.com/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=_opener(pages),
        robots_checker=lambda _url: True,
    )
    assert result["urls"] == []
    assert result["failures"][0]["status"] == "INVALID_SITEMAP"


def test_robots_sitemap_declarations_are_read(tmp_path):
    robots = b"User-agent: *\nAllow: /\nSitemap: https://www.premierleague.com/sitemap.xml\n"
    pages = {"https://www.premierleague.com/robots.txt": robots}
    assert read_robots_sitemaps(
        "https://www.premierleague.com/robots.txt",
        allowed_hosts=("www.premierleague.com",),
        opener=_opener(pages),
    ) == ("https://www.premierleague.com/sitemap.xml",)


def test_content_length_over_cap_is_rejected_before_body_read(tmp_path):
    class LargeResponse(Response):
        def __init__(self):
            super().__init__(
                "https://www.premierleague.com/sitemap.xml", b"",
                headers={"Content-Length": "999999"},
            )

    try:
        fetch_sitemap(
            "https://www.premierleague.com/sitemap.xml",
            allowed_hosts=("www.premierleague.com",),
            source_id="premierleague",
            output_dir=tmp_path,
            opener=lambda *_a, **_k: LargeResponse(),
            robots_checker=lambda _url: True,
            max_bytes=10,
        )
    except Exception as exc:
        assert getattr(exc, "status", "") == SIZE_LIMIT_EXCEEDED
    else:
        raise AssertionError("oversized Content-Length was accepted")


def test_robots_timeout_is_a_recorded_failure_not_a_crash(tmp_path):
    pages = {"https://www.premierleague.com/sitemap.xml": b"<urlset></urlset>"}

    def robots(_url):
        raise TimeoutError("read timed out")

    result = discover_sitemap_urls(
        ["https://www.premierleague.com/sitemap.xml"],
        source_id="premierleague",
        allowed_hosts=("www.premierleague.com",),
        output_dir=tmp_path,
        opener=_opener(pages),
        robots_checker=robots,
    )
    assert result["failures"][0]["status"] == "NETWORK_ERROR"
    assert result["summary"]["sitemaps_fetched"] == 0
