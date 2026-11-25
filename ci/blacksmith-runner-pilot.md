# Blacksmith runner pilot

This documentation-only change exists to trigger the repository's existing test and lint workflow on a dedicated pull request after the Blacksmith GitHub App and repository runner-label variable are configured.

Pilot scope:
- Run only the existing `test` job on the Blacksmith managed Ubuntu runner.
- Keep fork-originated pull requests on GitHub-hosted runners.
- Do not migrate collection or scheduled workflows during this pilot.
- Verify pytest, Ruff, commit SHA, GitHub check status and job logs before expanding use.
