# OpenLigaDB qualification probe

## Purpose

OpenLigaDB is a candidate no-key public football-data API. It is not a website-page adapter and must remain a separate, read-only source candidate until the project owner accepts the broader source scope and the data passes independent reconciliation.

The probe is deliberately not an ingestion adapter. It does not write CSV files, create canonical team/competition links, or make any competition prediction-ready.

## Run

A GitHub Actions workflow named **Qualify OpenLigaDB Source** runs weekly on Sunday at 07:30 UTC, on main-branch changes to the probe/workflow/tests, and can also be started manually with `workflow_dispatch`. It uploads the JSON report as a 90-day artifact, including a report from a failed probe where available.

From the repository root:

```bash
python -m openfooty.openligadb_probe
```

The command makes one season-catalogue request and, for each configured candidate shortcut actually present in that catalogue, one season-match request. It prints a JSON report to stdout and exits nonzero if a requested candidate endpoint fails. The report includes deterministic SHA-256 hashes of the catalogue and each league payload, a complete compact inventory of the provider-returned season catalogue (league ID, name, shortcut, and season), a sample of provider-native match/team IDs, and a count of the provider's result-type IDs. These are evidence for repeat-run comparison and later semantic review; they do not establish that a score is a full-time result.

The probe currently checks season start year 2026 and the candidate shortcuts `pl`, `la1`, `bl1`, `it1`, `fr1`, `nl1`, and `pt1`. Availability is determined from the provider's live season catalogue; absent shortcuts are reported as unavailable, not guessed or substituted. The full catalogue inventory makes it possible to distinguish genuinely unsupported competitions from a mismatch in the candidate shortcut list.

## Provider conditions and risks

- API access is currently documented as free and without registration or an API key.
- Data is licensed under ODbL 1.0. Public attribution is required; redistribution of an adapted database invokes share-alike obligations.
- Team names, crests, logos, and externally hosted team images are not covered by the data licence.
- The provider asks consumers to poll `getlastchangedate` before downloading full data, cache responses, stagger requests, and use exponential backoff for HTTP 429/5xx.
- During live matches, the provider asks for no more than one request every 30–60 seconds per league; outside live matches, only a few requests per day are usually needed.
- Data is entered by registered users and is not editorially reviewed. The provider disclaims accuracy, completeness, and timeliness guarantees.

Official references:
- API documentation: https://api.openligadb.de/index.html
- Data licence: https://www.openligadb.de/en/license
- API terms: https://www.openligadb.de/en/terms-of-use

## Acceptance gate before adapter implementation

1. Run the probe and retain the raw report as a dated qualification artifact.
2. Verify current-season competition catalogue and source-native match/team/league identifiers.
3. Confirm the API's exact current-season fixture counts and distinguish future fixtures from finished matches.
4. Inspect result types and ensure final scores are taken only from the appropriate full-time result record; do not infer a score from a finished flag.
5. Reconcile a representative sample of fixtures, kickoff instants, teams, and final scores against a genuinely independent, permitted reference.
6. Repeat the probe on separate days to measure update latency and missing-result behaviour.
7. Document ODbL attribution and share-alike handling before redistributing any adapted database.
8. Only then propose a separate adapter. Keep the provider at `discovered` or `access_checked` until all evidence passes.

A probe success is not source validation. No OpenLigaDB record may enter the prediction pipeline solely because the API returned HTTP 200 or a structurally valid JSON response.
