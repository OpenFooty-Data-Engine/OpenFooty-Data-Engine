# SportsAPI Pro stratified fixture sample — 20 November 2026

## Status

**Sample selection completed offline; independent fixture verification has not started.**

The sample was generated from the private full-pagination artifact for workflow run [#44799888244](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44799888244). The sample-generation process made zero provider requests.

## Sample frame and selection

| Measure | Result |
|---|---:|
| Eligible events on 21 Nov 2026 UTC | 6,149 |
| Non-empty country/category × prominence-decile × status strata | 548 |
| Selected events | 548 |
| ISO alpha-2 countries represented | 139 / 139 |
| Country/category strata represented | 143 / 143 |
| Unique competitions in frame | 1,340 |
| Unique competitions represented in sample | 534 |
| Sample share of eligible frame | 8.9% |

Frame SHA-256: `9cbb5feff69bd5fa9a0b3f72a2434754a0bb64bacd93fd8c5cc1682810f507e1`

Private manifest SHA-256: `6488f806166d4c100b0ea827009c3c988792e4840bbcd5886e02c8b155d26435`

Sampling seed: `20261120`

## Status representation

| Status | Eligible frame | Sample |
|---|---:|---:|
| Not started | 6,098 | 512 |
| Postponed | 21 | 18 |
| Canceled | 17 | 11 |
| Finished | 13 | 7 |
| **Total** | **6,149** | **548** |

## Country-code exceptions

32 events in the eligible frame do not contain an ISO alpha-2 country code. They remain in separate UNMAPPED category strata; no country is inferred.

| Provider category label | Frame events | Sample events |
|---|---:|---:|
| International Youth | 14 | 2 |
| World | 11 | 1 |
| Europe Amateur | 6 | 2 |
| South America | 1 | 1 |
| **Total** | **32** | **6** |

The sample includes all 139 country codes and all four unmapped category strata.

## Temporal status anomaly

The qualification snapshot was captured at 2026-11-20 19:15:07 UTC. Thirteen events on the requested 21 Nov UTC date were marked finished/Ended even though their kickoff timestamps were later than the capture time. Seven of these events appear in the selected sample. They remain flagged as temporal status anomalies; the provider's raw status and kickoff timestamp are not overwritten.

## Sampling method

One unique tournament is selected uniformly within each non-empty country-stratum × provider-prominence-decile × status stratum. One event is then selected uniformly from that tournament's eligible events in the stratum.

For an event in stratum (h), with (C_h) competitions and (N_{h,j}) eligible events in its selected competition (j):

[
P(	ext{event selected}) = \frac{1}{C_h N_{h,j}}
]

The design weight is the reciprocal of this probability. The manifest records the stratum sizes, inclusion probability and weight for each selected event.

**Tier caveat:** provider `uniqueTournament.userCount` is used only to create a popularity/prominence decile. It is not an official sporting tier, league division or competitive-quality ranking.

## Verification state and limits

- All 548 sample rows are marked `PENDING_INDEPENDENT_VERIFICATION`.
- No fixture in this sample is yet counted as independently confirmed.
- The sample is designed for weighted analysis; an accuracy percentage or confidence interval must wait until evidence is collected and adjudicated.
- Provider source independence must be checked before two sources are counted as separate confirmations.
- The event-level manifest contains provider identifiers and fixture details. It is retained separately as private evidence and is not committed to the repository.
- The manual Actions workflow's first attempt downloaded the source artifact but failed before sample generation because the package was not installed. PR #256 added the install step. This report was generated offline from the downloaded private artifact; no successful Actions sample artifact is claimed.

## Safety

SportsAPI Pro remains qualification-only. This sample does not authorize canonical ingestion, redistribution, or prediction-model use.
