# Free-tier provider qualification schedule

The free-tier provider qualification workflow runs once daily at 03:17 UTC and can also be started manually with GitHub Actions workflow_dispatch.

It intentionally does not run on every push. Provider quotas are daily and shared across runs; triggering a 45-request provider probe after every code merge can exhaust the free tier and make later evidence incomplete. Code changes are validated by the normal CI test workflow. The provider qualification workflow is reserved for the daily evidence snapshot or an explicitly requested manual run.

The workflow:
- queries the upcoming date window first;
- respects the configured local request caps and provider limits;
- stops without retry on HTTP 401, 403 or 429;
- preserves raw responses, retrieval timestamps and SHA-256 hashes;
- generates the row-level reconciliation and 20-competition activity matrix;
- uploads the full diagnostic artifact.

No minimum fixture count applies. Daily fixture counts describe actual competition activity only.
