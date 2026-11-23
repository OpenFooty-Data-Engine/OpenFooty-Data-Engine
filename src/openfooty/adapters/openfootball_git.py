"""Keyless retrieval of CC0 OpenFootball files through public Git transport."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any


class SourceFetchError(RuntimeError):
    """Raised when the public source repository cannot be retrieved safely."""


class OpenFootballGitSource:
    REPOSITORY_URL = "https://github.com/openfootball/football.json.git"
    SOURCE_ID = "openfootball_football_json"

    def __init__(
        self,
        cache_root: str | Path = "data/cache/sources",
        *,
        max_attempts: int = 3,
        sleeper=time.sleep,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.cache_root = Path(cache_root)
        self.repository_dir = self.cache_root / "openfootball-football-json"
        self.max_attempts = max_attempts
        self.sleeper = sleeper

    @staticmethod
    def validate_relative_path(path: str) -> PurePosixPath:
        relative = PurePosixPath(path)
        if relative.is_absolute() or not relative.parts or ".." in relative.parts:
            raise ValueError(f"Unsafe source file path: {path}")
        if not relative.parts[0].startswith(("20", "19")):
            raise ValueError("OpenFootball file path must start with a season folder")
        if relative.suffix.lower() != ".json":
            raise ValueError("Only JSON season files are supported by this adapter")
        return relative

    def _run_git(self, arguments: list[str]) -> None:
        last_error = None
        for attempt in range(self.max_attempts):
            try:
                subprocess.run(
                    ["git", *arguments],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                return
            except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                last_error = error
                if attempt + 1 < self.max_attempts:
                    delay = min(2 ** attempt, 8)
                    self.sleeper(delay)
        raise SourceFetchError(
            f"Public Git source retrieval failed after {self.max_attempts} attempts: {last_error}"
        ) from last_error

    def prepare_season(self, season_folder: str, ref: str = "master") -> None:
        folder = PurePosixPath(season_folder)
        if folder.is_absolute() or len(folder.parts) != 1 or ".." in folder.parts:
            raise ValueError(f"Invalid season folder: {season_folder}")
        if not ref or any(char in ref for char in " /\\"):
            raise ValueError(f"Invalid Git ref: {ref}")

        self.cache_root.mkdir(parents=True, exist_ok=True)
        if not (self.repository_dir / ".git").is_dir():
            if self.repository_dir.exists():
                raise SourceFetchError(
                    f"Cache path exists but is not a Git checkout: {self.repository_dir}"
                )
            self._run_git([
                "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                "--branch", ref, self.REPOSITORY_URL, str(self.repository_dir),
            ])
        else:
            self._run_git([
                "-C", str(self.repository_dir), "fetch", "--depth", "1", "origin", ref,
            ])
            self._run_git([
                "-C", str(self.repository_dir), "reset", "--hard", "FETCH_HEAD",
            ])

        self._run_git([
            "-C", str(self.repository_dir), "sparse-checkout", "set", season_folder,
        ])

    def fetch_raw_file(self, path: str, ref: str = "master") -> bytes:
        """Return exact checked-out source bytes for immutable evidence retention."""
        relative = self.validate_relative_path(path)
        self.prepare_season(relative.parts[0], ref=ref)
        target = self.repository_dir.joinpath(*relative.parts)
        if not target.is_file():
            raise SourceFetchError(f"Source file not found after checkout: {path}")
        try:
            return target.read_bytes()
        except OSError as error:
            raise SourceFetchError(f"Unable to read source bytes {path}: {error}") from error

    def fetch_json_file(self, path: str, ref: str = "master") -> dict[str, Any]:
        try:
            payload = json.loads(self.fetch_raw_file(path, ref=ref).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise SourceFetchError(f"Unable to parse source JSON {path}: {error}") from error
        if not isinstance(payload, dict) or not isinstance(payload.get("matches"), list):
            raise SourceFetchError(f"Unexpected OpenFootball JSON structure: {path}")
        return payload

    @staticmethod
    def source_url(path: str, ref: str = "master") -> str:
        relative = OpenFootballGitSource.validate_relative_path(path)
        return (
            "https://github.com/openfootball/football.json/blob/"
            f"{ref}/{'/'.join(relative.parts)}"
        )

    @staticmethod
    def retrieved_at_utc() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
