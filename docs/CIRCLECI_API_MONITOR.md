# CircleCI-native testing and monitoring

The project runs tests, Ruff lint checks, and CircleCI history monitoring directly
on CircleCI. This workflow does **not** depend on GitHub Actions runners.

## Configure CircleCI environment variables

Open the CircleCI project connected to `jacksonader003-ship-it/OpenFooty-Data-Engine`, then go to
**Project Settings → Environment Variables**.

1. Add `CIRCLECI_API_TOKEN` and paste the read-scoped CircleCI personal API
   token. This is required for the monitoring report. Do not put the token in
   source files, commits, issues, or chat.
2. Optionally add `GH_REPORTS_TOKEN`, a GitHub fine-grained personal access
   token with **Contents: Read and write** access to this repository. This lets
   CircleCI publish reports to the existing `ci-reports` branch. Without it,
   the reports remain available as CircleCI artifacts.

A GitHub Actions secret is not automatically available to CircleCI. The
read-scoped token previously added as the GitHub Actions secret must also be
added to CircleCI Project Settings under the same variable name.

## What runs

- The `build-and-test` workflow runs on pushes and pull requests.
- A scheduled run executes daily at **06:15 UTC** on `main`.
- The test job installs the project and development dependencies, runs
  `pytest`, runs Ruff, and collects recent CircleCI pipeline/workflow/job
  metadata when `CIRCLECI_API_TOKEN` is configured.
- JUnit, Ruff, and CircleCI monitoring reports are stored as CircleCI
  artifacts. When `GH_REPORTS_TOKEN` is configured, available reports are
  also published to `ci-reports/latest/` and
  `ci-reports/circleci-monitor/latest/`.

If `CIRCLECI_API_TOKEN` is missing, the test and lint steps still run; the
monitoring step records a `SKIPPED.txt` artifact instead of pretending that a
monitoring report was generated.

## Data handling

The monitor stores pipeline, workflow, and job statuses, timestamps,
identifiers, failed step names, and CircleCI job links. It deliberately does
not copy raw console output or expiring log URLs into GitHub reports, because
logs can contain credentials, private URLs, or personal data.

The CircleCI API token is read-only. The optional GitHub token is used only by
the report publisher to update files on the dedicated `ci-reports` branch.
