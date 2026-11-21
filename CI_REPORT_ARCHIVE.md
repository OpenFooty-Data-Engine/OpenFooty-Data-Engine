# CircleCI report archive

This branch stores the latest machine-readable CI reports published by CircleCI.

- `latest/junit.xml` — pytest JUnit test report.
- `latest/ruff-report.json` — Ruff JSON diagnostics.
- `latest/run-metadata.json` — commit, workflow, build number, and publication timestamp.

Publishing is enabled only when the CircleCI project environment variable
`GH_REPORTS_TOKEN` is configured. Use a fine-grained GitHub token restricted
to this repository with **Contents: read and write** permission. Never put the
token in source files, commit it, or print it in build logs.

The CircleCI workflow excludes this branch to prevent report publication from
triggering another build. CircleCI artifacts remain available if publishing is
not configured or a publication attempt fails.
