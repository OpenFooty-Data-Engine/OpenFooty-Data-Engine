"""Runtime-gated 11footy release retrieval helpers."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

from . import source_control

API_ROOT = "https://api.github.com/repos/fm-devlab/11footy-dataset"
ASSET_ROOT = "https://github.com/fm-devlab/11footy-dataset/releases/download"
ASSETS = ("england.premier-league.csv.zip", "SHA256SUMS", "SHA256SUMS.sig")
USER_AGENT = "OpenFooty-Data-Engine/0.1 (11footy release qualification)"


def request_bytes(url: str, *, opener: Callable = urlopen, timeout: int = 30,
                  control_path: str | Path | None = None,
                  operation: str = "qualification") -> tuple[int, dict[str, str], bytes]:
    """Gate immediately before transport; return status, headers and body."""
    source_control.require_source_operation(
        "11footy", operation, path=control_path or source_control.CONFIG_PATH
    )
    request = Request(url, headers={"Accept": "*/*", "User-Agent": USER_AGENT}, method="GET")
    with opener(request, timeout=timeout) as response:
        return response.status, dict(response.headers.items()), response.read()


def download_release_assets(tag: str, output_dir: Path, *, opener: Callable = urlopen,
                            control_path: str | Path | None = None) -> list[dict]:
    source_control.require_source_operation(
        "11footy", "download", path=control_path or source_control.CONFIG_PATH
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    evidence = []
    for filename in ASSETS:
        url = f"{ASSET_ROOT}/{tag}/{filename}"
        status, _headers, body = request_bytes(
            url, opener=opener, control_path=control_path, operation="download"
        )
        if status != 200 or not body:
            raise RuntimeError(f"11footy asset retrieval failed for {filename}: HTTP {status}")
        path = output_dir / filename
        path.write_bytes(body)
        evidence.append({"name": filename, "http_status": status,
                         "bytes": len(body), "path": str(path)})
    return evidence


def fetch_release_metadata(tag: str, *, opener: Callable = urlopen,
                            control_path: str | Path | None = None) -> dict:
    url = f"{API_ROOT}/releases/tags/{tag}"
    status, _, body = request_bytes(url, opener=opener, control_path=control_path)
    if status != 200:
        raise RuntimeError(f"11footy release metadata failed: HTTP {status}")
    payload = json.loads(body.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("assets"), list):
        raise ValueError("11footy release metadata has an unexpected structure")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Gated 11footy release retrieval")
    sub = parser.add_subparsers(dest="action", required=True)
    download = sub.add_parser("download")
    download.add_argument("tag")
    download.add_argument("output_dir")
    metadata = sub.add_parser("metadata")
    metadata.add_argument("tag")
    metadata.add_argument("output_file")
    args = parser.parse_args()
    try:
        if args.action == "download":
            result = download_release_assets(args.tag, Path(args.output_dir))
            print(json.dumps({"status": "RETRIEVED", "assets": result}, indent=2))
        else:
            result = fetch_release_metadata(args.tag)
            output = Path(args.output_file)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"status": "RETRIEVED", "output": str(output)}, indent=2))
    except (source_control.SourceControlError, OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"status": getattr(exc, "status", "FAILED"),
                          "error": str(exc), "provider_requests_sent": 0}, indent=2))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
