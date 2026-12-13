# Three-agent review and merge system

This repository uses three isolated roles:

- **Engineering** may inspect the repository, prepare bounded patches, and open pull requests. It cannot approve or merge.
- **Independent Auditor** reviews the exact PR head SHA and complete changed-file patches. It may submit an approval only when all project checks pass, no secret or protected/sensitive path finding exists, the PR is open and same-repository, and the author is not the Auditor App. Its short-lived GitHub App token is scoped to this repository and `pull-requests: write` only.
- **Evidence Review** prepares SHA-bound evidence packets only. It cannot approve, edit source, or merge.

The Auditor cannot merge, change repository settings, bypass branch protection, or approve its own control-plane implementation. The separate merge gate remains responsible for requesting auto-merge after evidence and required checks are verified.

Required repository secrets: `OPENFOOTY_AUDITOR_APP_ID` and `OPENFOOTY_AUDITOR_PRIVATE_KEY`. The GitHub App must be installed on this repository with Pull requests: read and write. The workflow mints a short-lived token for this repository only and revokes it after the job.

The Auditor runs on pull-request events and again after the repository's `Tests` workflow succeeds, so an early pending-check result cannot become an approval. Fork PRs, sensitive data/catalogue changes, provider/identity evidence changes, control-plane changes, incomplete patches, failed/skipped checks, and stale SHAs remain unapproved.
