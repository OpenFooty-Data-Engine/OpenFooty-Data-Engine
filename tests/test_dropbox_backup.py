import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import pytest
from scripts.dropbox_backup import build_archive, eligible_files, load_config, run

def make_root(tmp_path: Path) -> Path:
    root = tmp_path
    for folder in ("config", "reports/dropbox-eligible", "diagnostics/dropbox-eligible",
                   "data/processed", "data/quarantine"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    (root / "config/dropbox_backup.json").write_text(json.dumps({
        "version": 1, "eligible_roots": ["reports/dropbox-eligible", "diagnostics/dropbox-eligible"],
        "excluded_roots": ["data/processed", "data/quarantine"]}), encoding="utf-8")
    return root

def test_only_explicit_report_roots_are_included(tmp_path):
    root = make_root(tmp_path)
    allowed = root / "reports/dropbox-eligible/summary.md"
    allowed.write_text("project-authored report", encoding="utf-8")
    (root / "data/processed/fixtures.csv").write_text("source data", encoding="utf-8")
    (root / "data/quarantine/raw.json").write_text("raw payload", encoding="utf-8")
    assert eligible_files(root, load_config(root)) == [allowed]

def test_archive_contains_manifest_and_file_hashes(tmp_path):
    root = make_root(tmp_path)
    report = root / "diagnostics/dropbox-eligible/audit.json"
    report.write_text('{"status":"ok"}', encoding="utf-8")
    archive_path = tmp_path / "backup.zip"
    manifest = build_archive(root, [report], archive_path, "2026-11-23T12:00:00+00:00")
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.namelist() == ["diagnostics/dropbox-eligible/audit.json", "BACKUP_MANIFEST.json"]
        embedded = json.loads(archive.read("BACKUP_MANIFEST.json"))
    assert embedded["files"][0]["sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()
    assert manifest["archive_sha256"] == hashlib.sha256(archive_path.read_bytes()).hexdigest()

def test_empty_allowlist_is_successful_noop(tmp_path, capsys):
    root = make_root(tmp_path)
    assert run(root, upload=True, now=datetime(2026, 11, 23, tzinfo=timezone.utc)) == 0
    assert "no files in the explicit report allowlist" in capsys.readouterr().out

def test_symlink_is_rejected(tmp_path):
    root = make_root(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    (root / "reports/dropbox-eligible/leak.txt").symlink_to(outside)
    with pytest.raises(ValueError, match="symlinks"):
        eligible_files(root, load_config(root))

def test_parent_traversal_root_is_rejected(tmp_path):
    root = make_root(tmp_path)
    (root / "config/dropbox_backup.json").write_text(json.dumps({
        "version": 1, "eligible_roots": ["../secrets"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe eligible root"):
        load_config(root)
