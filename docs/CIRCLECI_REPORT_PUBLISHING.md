# CircleCI report publishing

CircleCI retains the JUnit and Ruff reports as build artifacts. When the
optional GitHub publisher is configured, it also updates the latest reports
on the dedicated `ci-reports` branch:

- `latest/junit.xml`
- `latest/ruff-report.json`
- `circleci-monitor/latest/circleci-status.json`
- `circleci-monitor/latest/README.md`
- `latest/run-metadata.json`

The metadata file records the repository, commit, branch, workflow/build
identifiers, publication timestamp, and list of reports published.

## One-time secure setup

1. In GitHub, create a **fine-grained personal access token** restricted to
   the repository used by the CircleCI project.
2. Grant only **Repository permissions → Contents → Read and write**. No
   Actions, Administration, Issues, or workflow permissions are required.
3. In CircleCI, open the project's **Project Settings → Environment Variables**.
4. Add the variable `GH_REPORTS_TOKEN` and paste the token into CircleCI's
   secret-value field. Do not paste it into chat, source files, or commit history.
5. Trigger a new CircleCI build on `main`. On success, open the
   `ci-reports` branch in the same repository.

The `ci-reports` branch is excluded from the build workflow, preventing report
commits from triggering another build.

## Safety and retention

- The publisher uses GitHub's HTTPS Contents API and sends the token only in the
  Authorization header; it never prints or writes the token.
- Only the fixed report paths listed above are updated.
- The publisher is optional. If `GH_REPORTS_TOKEN` is absent, it logs a clear
  skip and exits successfully; CircleCI artifacts remain the fallback. The
  workflow invokes the publisher directly so this optional skip is treated as
  success.
- If the token is configured but publication fails, the publisher reports the
  error and the CI job fails visibly rather than claiming the reports were
  published.
- This is a rolling latest-report archive, not an unlimited historical store.
  CircleCI's artifact retention remains the historical record.
