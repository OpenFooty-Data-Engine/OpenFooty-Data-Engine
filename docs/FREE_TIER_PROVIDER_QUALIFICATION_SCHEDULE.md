# Free-tier provider qualification schedule

The free-tier provider qualification workflow runs once daily at 03:17 UTC and can also be started manually with GitHub Actions workflow_dispatch.

It intentionally does not run on every push. Provider quotas are daily and shared across runs; triggering a 45-request provider probe after every code merge can exhaust the free tier and make later evidence incomplete. Code changes are validated by the normal CI test workflow. The provider qualification workflow is reserved for the daily evidence snapshot or an explicitly requested manual run.

## Request allocation

The DataSportsAPI and Highlightly 45-request local caps are partitioned so that historical results are not starved by upcoming-fixture pagination:

| Provider | Upcoming window | Recent-results window | Total local cap |
|---|---:|---:|---:|
| DataSportsAPI | 30 requests | 15 requests | 45 |
| Highlightly | 30 requests | 15 requests | 45 |
| football-data.org | 1 catalogue + 1 upcoming | 1 recent | 3 |

The upcoming window is queried first. The reserved recent budget is then used for the preceding seven UTC dates. If an upcoming window consumes its allocation, the collector proceeds to the recent window rather than using the remaining total cap for more upcoming pagination. Any date cut short by pagination is explicitly marked incomplete. This does not increase the total request cap or authorize retries.

The workflow:
- queries the upcoming date window first;
- reserves a fixed request budget for recent completed results;
- respects the configured local request caps and provider limits;
- stops without retry on HTTP 401, 403 or 429;
- preserves raw responses, retrieval timestamps and SHA-256 hashes;
- generates the row-level reconciliation and 20-competition activity matrix;
- uploads the full diagnostic artifact.

No minimum fixture count applies. Daily fixture counts describe actual competition activity only.

## Recent-result evidence diagnostics

Each qualification report now separates recent and upcoming observations by provider using UTC kickoff dates. It also records:
- recent rows with both score fields present;
- the subset with valid native identity and UTC time;
- target competitions represented in each provider's recent window;
- counts of the exact provider-native lifecycle values.

A score pair is only a field-presence diagnostic. It is not treated as proof that a match is completed or final, and it says nothing about score accuracy. Provider-native lifecycle evidence must be inspected and each score must be independently checked against official results. No lifecycle values are normalized into a shared finality state by this diagnostic.
