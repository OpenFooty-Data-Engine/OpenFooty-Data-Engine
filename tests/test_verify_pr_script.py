import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_pr.sh"


def _repository_with_fake_python(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repository = tmp_path / "repo"
    repository.mkdir()
    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    subprocess.run(["git", "-C", str(repository), "config", "user.name", "OpenFooty Tests"], check=True)
    subprocess.run(["git", "-C", str(repository), "config", "user.email", "tests@example.invalid"], check=True)
    (repository / "tracked.txt").write_text("test fixture\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "tracked.txt"], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-q", "-m", "test fixture"],
        check=True,
    )

    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_python = fake_bin / "python"
    fake_python.write_text(
        """#!/usr/bin/env bash
if [[ "$1" == "--version" ]]; then
  echo "Python 3.12.0"
  exit 0
fi
if [[ "$1 $2" == "-m pytest" ]]; then
  echo "fake pytest output"
  exit "\${FAKE_PYTEST_RC:-0}"
fi
if [[ "$1 $2" == "-m ruff" ]]; then
  echo "fake ruff output"
  exit "\${FAKE_RUFF_RC:-0}"
fi
exit 99
""",
        encoding="utf-8",
    )
    fake_python.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
    return repository, env


def test_verify_pr_script_persists_successful_check_logs(tmp_path):
    repository, env = _repository_with_fake_python(tmp_path)

    result = subprocess.run(
        ["bash", str(SCRIPT), "207"],
        cwd=repository,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    output_dirs = list((repository / "verification-results" / "pr-207").iterdir())
    assert len(output_dirs) == 1
    output = output_dirs[0]
    summary = (output / "summary.md").read_text(encoding="utf-8")
    assert "Tested commit:" in summary
    assert "## Overall result" in summary
    assert "**PASS**" in summary
    assert "- Exit code: 0" in summary
    assert "fake pytest output" in (output / "pytest.log").read_text(encoding="utf-8")
    assert "fake ruff output" in (output / "ruff.log").read_text(encoding="utf-8")


def test_verify_pr_script_records_failures_and_still_runs_both_checks(tmp_path):
    repository, env = _repository_with_fake_python(tmp_path)
    env["FAKE_PYTEST_RC"] = "4"
    env["FAKE_RUFF_RC"] = "1"

    result = subprocess.run(
        ["bash", str(SCRIPT), "208"],
        cwd=repository,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 1
    output_dirs = list((repository / "verification-results" / "pr-208").iterdir())
    assert len(output_dirs) == 1
    output = output_dirs[0]
    summary = (output / "summary.md").read_text(encoding="utf-8")
    assert "**FAIL**" in summary
    assert "- Exit code: 4" in summary
    assert "- Exit code: 1" in summary
    assert "fake pytest output" in (output / "pytest.log").read_text(encoding="utf-8")
    assert "fake ruff output" in (output / "ruff.log").read_text(encoding="utf-8")


def test_verify_pr_script_rejects_non_numeric_pr_number():
    result = subprocess.run(
        ["bash", str(SCRIPT), "not-a-pr"],
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 2
    assert "Usage:" in result.stderr
