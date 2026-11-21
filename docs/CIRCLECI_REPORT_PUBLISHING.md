# CircleCI report publishing

CircleCI continues to retain the JUnit and Ruff reports as build artifacts. To
also make the latest reports directly browsable in GitHub, the pipeline has an
optional publisher that writes to the dedicated `ci-reports` branch:

- `latest/junit.xml`
- `latest/ruff-report.json`
- `latest/run-metadata.json`

## One-time secure setup

1. In GitHub, create a **fine-grained personal access token** restricted to
   `CyGhJa002/OpenFooty-Data-Engine`.
2. Grant only **Repository permissions → Contents → Read and write**. No
   Actions, Administration, Issues, or workflow permissions are required.
3. In CircleCI, open the project's **Project Settings → Environment Variables**.
4. Add the variable `GH_REPORTS_TOKEN` and paste the token into CircleCI's
   secret-value field. Do not paste it into chat, source files, or commit history.
5. Trigger a new CircleCI build on `main`. On success, open the
   [ci-reports branch](https://github.com/CyGhJa002/OpenFooty-Data-Engine/tree/ci-reports).

The `ci-reports` branch is excluded from the build workflow, preventing report
commits from triggering another build.

## Safety and retention

- The publisher uses GitHub's HTTPS Contents API and sends the token only in the
  Authorization header; it never prints or writes the token.
- Only the three fixed paths under `latest/` are updated.
- The publisher is optional. If `GH_REPORTS_TOKEN` is absent, it logs a clear
  skip and exits successfully; CircleCI artifacts remain the fallback.
- A publishing/API error is reported in the CircleCI job log. The CI test and
  lint results remain authoritative; report publication is not a test gate.
- This is a rolling latest-report archive, not an unlimited historical store.
  CircleCI's artifact retention remains the historical record.
