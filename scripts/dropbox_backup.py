"""Rights-gated Dropbox backup of explicitly allowlisted project reports."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

CONFIG_PATH = Path("config/dropbox_backup.json")
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024

def load_config(root: Path) -> dict[str, Any]:
    config = json.loads((root / CONFIG_PATH).read_text(encoding="utf-8"))
    if config.get("version") != 1 or not isinstance(config.get("eligible_roots"), list):
        raise ValueError("unsupported or malformed Dropbox backup configuration")
    for item in config["eligible_roots"]:
        path = PurePosixPath(str(item))
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise ValueError(f"unsafe eligible root: {item!r}")
    return config

def eligible_files(root: Path, config: dict[str, Any]) -> list[Path]:
    found: list[Path] = []
    for relative_root in config["eligible_roots"]:
        directory = root / PurePosixPath(relative_root)
        if not directory.exists():
            continue
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"eligible root must be a real directory: {relative_root}")
        for candidate in sorted(directory.rglob("*")):
            if candidate.is_symlink():
                raise ValueError(f"symlinks are not permitted in backups: {candidate}")
            if candidate.is_file() and not candidate.name.startswith("."):
                if not candidate.resolve().is_relative_to(root.resolve()):
                    raise ValueError(f"backup path escapes repository: {candidate}")
                found.append(candidate)
    return sorted(set(found), key=lambda p: p.relative_to(root).as_posix())

def build_archive(root: Path, files: list[Path], output: Path, generated_at: str) -> dict[str, Any]:
    entries = []
    for path in files:
        data = path.read_bytes()
        entries.append({"path": path.relative_to(root).as_posix(),
                        "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    manifest = {"format": "openfooty-dropbox-backup-v1", "generated_at_utc": generated_at,
                "file_count": len(entries), "files": entries}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, arcname=path.relative_to(root).as_posix())
        archive.writestr("BACKUP_MANIFEST.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    if output.stat().st_size > MAX_ARCHIVE_BYTES:
        output.unlink(missing_ok=True)
        raise ValueError(f"backup exceeds the {MAX_ARCHIVE_BYTES} byte upload safety limit")
    manifest["archive_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    manifest["archive_size_bytes"] = output.stat().st_size
    return manifest

def _request(url: str, data: bytes, headers: dict[str, str]) -> dict[str, Any]:
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError(f"Dropbox API returned HTTP {error.code}: {detail}") from error

def get_access_token(app_key: str, app_secret: str, refresh_token: str) -> str:
    import base64
    body = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": refresh_token}).encode()
    basic = base64.b64encode(f"{app_key}:{app_secret}".encode()).decode()
    result = _request("https://api.dropboxapi.com/oauth2/token", body, {
        "Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"})
    token = result.get("access_token")
    if not token:
        raise RuntimeError("Dropbox token response did not contain access_token")
    return str(token)

def upload_archive(token: str, archive: Path, destination: str) -> dict[str, Any]:
    if not destination.startswith("/") or ".." in PurePosixPath(destination).parts:
        raise ValueError("Dropbox destination must be an absolute safe path")
    args = {"path": destination, "mode": "add", "autorename": False,
            "mute": True, "strict_conflict": True}
    request = urllib.request.Request("https://content.dropboxapi.com/2/files/upload",
        data=archive.read_bytes(), headers={"Authorization": f"Bearer {token}",
        "Content-Type": "application/octet-stream",
        "Dropbox-API-Arg": json.dumps(args, separators=(",", ":"))}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError(f"Dropbox upload returned HTTP {error.code}: {detail}") from error

def run(root: Path, *, upload: bool, now: datetime | None = None) -> int:
    config = load_config(root)
    files = eligible_files(root, config)
    if not files:
        print("Dropbox backup skipped: no files in the explicit report allowlist.")
        return 0
    timestamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    stamp = timestamp.strftime("%Y%m%dT%H%M%SZ")
    archive_path = root / ".dropbox-backup-tmp" / f"openfooty-{stamp}.zip"
    manifest = build_archive(root, files, archive_path, timestamp.isoformat())
    print(f"Prepared {manifest['file_count']} eligible files; archive SHA-256: {manifest['archive_sha256']}")
    if not upload:
        print(f"Dry run only; archive created at {archive_path}")
        return 0
    keys = [os.environ.get(name, "") for name in
            ("DROPBOX_APP_KEY", "DROPBOX_APP_SECRET", "DROPBOX_REFRESH_TOKEN")]
    if not all(keys):
        archive_path.unlink(missing_ok=True)
        print("Dropbox upload skipped: required GitHub Actions secrets are not configured.")
        return 0
    folder = os.environ.get("DROPBOX_BACKUP_FOLDER", "/OpenFooty-Data-Engine/Backups").rstrip("/")
    destination = f"{folder}/openfooty-{stamp}-{manifest['archive_sha256'][:12]}.zip"
    token = get_access_token(*keys)
    result = upload_archive(token, archive_path, destination)
    archive_path.unlink(missing_ok=True)
    print(json.dumps({"uploaded": True, "path": result.get("path_display", destination),
        "size": result.get("size"), "content_hash": result.get("content_hash"),
        "archive_sha256": manifest["archive_sha256"]}, sort_keys=True))
    return 0

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--upload", action="store_true")
    args = parser.parse_args()
    try:
        return run(args.root.resolve(), upload=args.upload)
    except Exception as error:
        print(f"Dropbox backup failed: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
