# Dropbox report backup

The Dropbox Report Backup workflow runs daily at 05:35 UTC and can also be
started manually from GitHub Actions. It uploads a timestamped ZIP to
/OpenFooty-Data-Engine/Backups. Each archive contains a JSON manifest with
file paths, byte sizes and SHA-256 hashes. The archive name includes a hash
prefix; uploads use Dropbox add mode and never overwrite an existing backup.

## Initial scope and data-rights boundary

Only project-generated files deliberately placed in these directories are
eligible:

- reports/dropbox-eligible/
- diagnostics/dropbox-eligible/

The following remain excluded: data/processed/, data/quarantine/,
data/candidates/, and data/cache/. Provider observations, raw payloads and
canonical CSV datasets are not copied by this workflow. The current source
register does not establish blanket retention or redistribution permission
for those datasets. The backup allowlist must only be expanded after a
documented source-specific review confirms that the proposed storage and
intended access are permitted. Dropbox storage is not a way to bypass source
terms or downstream-use gates.

An empty allowlist is a successful no-op. No collection command is run by this
workflow. It only backs up files already present in the repository checkout.

## One-time GitHub secret setup

In repository Settings -> Secrets and variables -> Actions, add:

- DROPBOX_APP_KEY
- DROPBOX_APP_SECRET
- DROPBOX_REFRESH_TOKEN

Create a Dropbox app with the minimum required file-content permission for
the destination folder. Generate an OAuth refresh token for that app. Store
all three values only in GitHub Actions secrets; never commit them or paste
them into chat. The workflow exchanges the refresh token for a short-lived
access token at runtime. No Dropbox credential is required for tests.

If the secrets are absent, the workflow skips the upload safely. If Dropbox
rejects an upload, the workflow fails and reports the API error. Backups are
timestamped and append-only; this initial version does not delete old
Dropbox backups automatically.

## Local validation

    python scripts/dropbox_backup.py
    pytest tests/test_dropbox_backup.py

The local command creates a dry-run archive only when eligible files exist.
--upload enables Dropbox API upload and should be used only with credentials
held in environment variables.
