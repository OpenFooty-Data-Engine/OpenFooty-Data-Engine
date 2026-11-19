# Persisting local PR verification results

Run the helper from the repository root while the PR branch/commit being tested is checked out:

```bash
bash scripts/verify_pr.sh 207
```

The script runs the full pytest suite and Ruff, capturing each command's complete output and exit code. It creates a timestamped directory:

```
verification-results/
  pr-207/
    YYYYMMDDTHHMMSSZ/
      summary.md
      pytest.log
      ruff.log
```

Use the actual PR number for each run (for example, `208`). The summary records the exact commit SHA and explicitly labels the evidence as local Codespaces verification, not GitHub Actions.

## Publish the evidence to GitHub

After the script finishes, inspect the generated summary and logs. Then commit only the result directory to a dedicated evidence branch (not to the PR's source branch):

```bash
git status --short
git switch main
git pull --ff-only origin main
git switch -c evidence/pr-207-codespaces-YYYYMMDDTHHMMSSZ
git add verification-results/pr-207/YYYYMMDDTHHMMSSZ
git commit -m "test: record Codespaces verification for PR 207"
git push -u origin HEAD
```

Replace the timestamp in the commands with the directory actually created. Repeat with a separate evidence branch for PR 208. Do not commit generated logs containing secrets, credentials, private URLs, or other sensitive environment output. The helper captures only test and lint output; review it before publishing.

A non-zero exit code means at least one check failed. Do not treat a saved report as a pass unless its summary says PASS and both exit codes are zero.
