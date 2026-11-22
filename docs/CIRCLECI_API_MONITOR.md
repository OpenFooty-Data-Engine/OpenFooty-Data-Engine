# CircleCI API monitoring

This integration uses a read-scoped CircleCI personal API token from GitHub Actions.
It does not require a CircleCI connector inside ChatGPT.

## Configure the secret

1. Open the repository's **Settings → Secrets and variables → Actions**.
2. Select **New repository secret**.
3. Set the name to `CIRCLECI_API_TOKEN`.
4. Paste the read-scoped CircleCI personal token into the secret value field and save.
5. Do not add the token to a workflow file, repository variable, issue, commit, or chat.

The workflow uses the project slug `gh/CyGhJa002/OpenFooty-Data-Engine` and checks
the `main` branch by default. If CircleCI Project Settings shows a different
slug, update `CIRCLECI_PROJECT_SLUG` in
`.github/workflows/circleci-api-monitor.yml`.

## Run it

After the workflow is merged and the secret is configured, open **Actions → CircleCI
API monitor → Run workflow**. It also runs daily at 06:15 UTC.

The workflow collects recent pipeline, workflow and job metadata, and failed step
names where CircleCI's legacy build-detail endpoint makes them available. It
publishes:
- a 30-day GitHub Actions artifact for each run; and
- the latest JSON and Markdown reports under
  `ci-reports/circleci-monitor/latest/`.

The report includes CircleCI job links so full console output can be opened in
CircleCI using the user's normal access controls.

## Data handling

Raw console output is deliberately **not copied** into GitHub reports. Build logs
can contain credentials, private URLs, personal data, or other sensitive values.
The monitor records statuses, timestamps, IDs, failed step names and job links,
not raw stdout/stderr or expiring presigned log URLs.

The CircleCI token is read-only and is passed only as the
`CIRCLECI_API_TOKEN` Actions secret. GitHub Actions uses its repository-scoped
`GITHUB_TOKEN` to update the existing `ci-reports` branch. The workflow does not
trigger or rerun CircleCI jobs, approve jobs, cancel jobs, or change project
settings.
