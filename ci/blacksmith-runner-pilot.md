# Blacksmith runner pilot

This documentation-only change exists to trigger the repository's existing test and lint workflow on a dedicated pull request after the Blacksmith GitHub App and repository runner-label variable are configured.

Pilot scope:
- Run only the existing `test` job on the Blacksmith managed Ubuntu runner.
- Keep fork-originated pull requests on GitHub-hosted runners.
- Do not migrate collection or scheduled workflows during this pilot.
- Verify pytest, Ruff, commit SHA, GitHub check status and job logs before expanding use.
- Each run publishes `openfooty-ci-results-<run-id>-attempt-<attempt>` as a 90-day GitHub Actions artifact containing `ci-report.json`, pytest output/JUnit XML, and Ruff JSON/text output.
- The GitHub Actions run summary shows the overall result, commit SHA, runner name, Python version, and pytest/Ruff exit codes.

- Fake-fetch OpenLigaDB adapter tests use a temporary test-only source-control config with the OpenLigaDB switch enabled; the committed production source switch remains OFF and the fixture never enables live network retrieval.

- Latest verified Blacksmith CI run: 758 tests passed, Ruff passed, overall PASS; artifact `openfooty-ci-results-45602518493-attempt-1` was downloaded and inspected.
