#!/usr/bin/env python3
"""Recompute every artifact checksum in a manifest and compare it to the record."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def sha256_hex(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--backup-dir", required=True, type=Path)
    args = parser.parse_args(argv)

    manifest = json.loads(args.manifest.read_text())
    failures = []
    handled = 0
    for db_name, entry in manifest.get("databases", {}).items():
        artifact = entry.get("artifact") or {}
        filename = artifact.get("filename")
        if not filename:
            continue
        path = args.backup_dir / filename
        if not path.exists():
            failures.append(f"{filename}: missing")
            continue
        actual = sha256_hex(path)
        ok = actual == artifact.get("sha256")
        handled += 1
        print(f"{filename}: {'PASS' if ok else 'FAIL'} ({actual[:16]}…)")
        if not ok:
            failures.append(filename)

    print(f"{handled} artifact(s) verified; {len(failures)} failure(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())