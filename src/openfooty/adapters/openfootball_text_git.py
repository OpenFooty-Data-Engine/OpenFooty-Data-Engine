"""Keyless retrieval of CC0 OpenFootball Football.TXT files from public Git repos."""

from __future__ import annotations

import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


class OpenFootballTextFetchError(RuntimeError):
    """Raised when a public Football.TXT repository cannot be retrieved safely."""


class OpenFootballTextGitSource:
    """Fetch allow-listed OpenFootball repositories without API keys or HTML scraping."""

    ORG = "openfootball"

    def __init__(self, cache_root: str | Path = "data/cache/sources"):
        self.cache_root = Path(cache_root)

    @staticmethod
    def validate_repository(repository: str) -> str:
        if not re.fullmatch(r"openfootball/[a-zA-Z0-9._-]+", repository):
            raise ValueError(f"Unsupported OpenFootball repository: {repository}")
        return repository

    @staticmethod
    def validate_path(path: str) -> PurePosixPath:
        relative = PurePosixPath(path)
        if (
            relative.is_absolute()
            or not relative.parts
            or ".." in relative.parts
            or relative.suffix.lower() != ".txt"
        ):
            raise ValueError(f"Unsafe or unsupported Football.TXT path: {path}")
        return relative

    @staticmethod
    def validate_ref(ref: str) -> str:
        if not ref or ref.startswith("-") or any(char in ref for char in " /\\\0"):
            raise ValueError(f"Invalid Git ref: {ref}")
        return ref

    @staticmethod
    def _git(arguments: list[str]) -> str:
        try:
            result = subprocess.run(
                ["git", *arguments],
                check=True,
                capture_output=True,
                text=True,
                timeout=180,
            )
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            raise OpenFootballTextFetchError(f"Public Git retrieval failed: {error}") from error
        return result.stdout.strip()

    def fetch_text_file(self, repository: str, path: str, ref: str = "master") -> str:
        repository = self.validate_repository(repository)
        relative = self.validate_path(path)
        ref = self.validate_ref(ref)
        checkout = self.cache_root / repository.replace("/", "-")
        remote = f"https://github.com/{repository}.git"

        self.cache_root.mkdir(parents=True, exist_ok=True)
        if not (checkout / ".git").is_dir():
            if checkout.exists():
                raise OpenFootballTextFetchError(
                    f"Cache path exists but is not a Git checkout: {checkout}"
                )
            self._git([
                "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                "--branch", ref, remote, str(checkout),
            ])
        else:
            self._git(["-C", str(checkout), "fetch", "--depth", "1", "origin", ref])
            self._git(["-C", str(checkout), "reset", "--hard", "FETCH_HEAD"])

        parent = relative.parent.as_posix()
        self._git(["-C", str(checkout), "sparse-checkout", "add", parent])
        target = checkout.joinpath(*relative.parts)
        if not target.is_file():
            raise OpenFootballTextFetchError(f"Source file not found: {repository}/{path}")
        try:
            return target.read_text(encoding="utf-8-sig")
        except OSError as error:
            raise OpenFootballTextFetchError(f"Unable to read {repository}/{path}: {error}") from error

    @staticmethod
    def source_url(repository: str, path: str, ref: str = "master") -> str:
        repository = OpenFootballTextGitSource.validate_repository(repository)
        relative = OpenFootballTextGitSource.validate_path(path)
        ref = OpenFootballTextGitSource.validate_ref(ref)
        return f"https://raw.githubusercontent.com/{repository}/{ref}/{relative.as_posix()}"

    @staticmethod
    def retrieved_at_utc() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    def file_last_commit_at(
        self, repository: str, path: str, ref: str = "master"
    ) -> str:
        repository = self.validate_repository(repository)
        relative = self.validate_path(path)
        ref = self.validate_ref(ref)
        checkout = self.cache_root / repository.replace("/", "-")
        if not (checkout / ".git").is_dir():
            raise OpenFootballTextFetchError(f"Repository has not been fetched: {repository}")

        # A depth-1 clone cannot reveal the last commit that changed an individual
        # file; git log would incorrectly report the shallow HEAD. Fetch history
        # before using path-specific commit time as freshness evidence.
        is_shallow = self._git([
            "-C", str(checkout), "rev-parse", "--is-shallow-repository"
        ])
        if is_shallow == "true":
            self._git(["-C", str(checkout), "fetch", "--unshallow", "origin", ref])
        return self._git([
            "-C", str(checkout), "log", "-1", "--format=%cI", "--", relative.as_posix()
        ])

    def commit_sha(self, repository: str) -> str:
        repository = self.validate_repository(repository)
        checkout = self.cache_root / repository.replace("/", "-")
        if not (checkout / ".git").is_dir():
            raise OpenFootballTextFetchError(f"Repository has not been fetched: {repository}")
        return self._git(["-C", str(checkout), "rev-parse", "HEAD"])
