# PitchAPI primary match-statistics decision

Date: 2026-12-19

## Decision

PitchAPI is the primary per-match statistics source. SportsAPI Pro is the
secondary bounded fallback. ESPN remains the tertiary fallback and independent
cross-check.

The decision is based on a live, read-only probe and on the existing canonical
gates, not on provider row counts.

## Why PitchAPI

- `GET /v1/date/{date}` returned finished matches.
- `GET /v1/leagues` returned 77 competitions.
- `GET /v1/leagues/l_4WFCIZ/matches?season=2026/2027&status=all` returned 380
  Premier League fixtures, 150 finished.
- `GET /v1/matches/{id}/stats` returned 7 groups and 43 items across `All`,
  `FirstHalf` and `SecondHalf`.
- `GET /v1/matches/{id}/lineups` returned confirmed lineups, formations,
  starters and coaches.
- `GET /v1/matches/{id}/events` returned goals, substitutions and cards.

The statistics include possession, shots, shots on target, corners, fouls,
passes, xG and xG on target. PitchAPI covers 18 of the 20 target competitions
under current-season labels. AFCON is absent; the World Cup entry is historical
only.

## Why SportsAPI Pro is secondary

The repository secret `SPORTSAPI_PRO_API_KEY` is valid. A bounded probe returned
291 schedule events and a 27.6 KB statistics payload with 40+ metrics. The
documented free plan is 100 requests/day, which is tight for a full daily sweep
across all target competitions. SportsAPI Pro therefore remains a fallback and a
bounded competition-specific collector, not the sole source.

## Why ESPN is tertiary

ESPN already has an append-only summary archive and a working canonical
ingestion path. It remains useful for independent score and statistic
cross-checks. Its team-summary metric set is smaller than PitchAPI's match
statistics set.

## Implementation

- Collector: `src/openfooty/adapters/pitchapi.py`
- Canonical ingestion: `src/openfooty/pitchapi_statistics_ingestion.py`
- CLI: `openfooty ingest-pitchapi-statistics`
- Competition map: `config/pitchapi_competitions.json`
- Collection workflow: `.github/workflows/collect-pitchapi-match-statistics.yml`
- Daily ingestion: `.github/workflows/collect-football-data.yml`
- Source controls: `config/source_controls.json`
- Provider policy: `config/provider_policy.json`
- Tests: `tests/test_pitchapi_statistics_ingestion.py`

The collector writes raw league and match-statistics responses to the
`pitchapi-statistics-archive` branch. The normalized export is uploaded as a
90-day artifact. The daily canonical workflow downloads the latest successful
export and runs the ingestion command.

## Canonical gates

PitchAPI rows are written only when:

1. Competition and season IDs match a canonical fixture.
2. The fixture date matches exactly, or one unambiguous fixture matches within
   one day.
3. Both team identities match by reviewed `pitchapi` alias, exact normalized
   name, or a unique normalized club-name identity (club tokens such as `FC`,
   `SV`, `US`, `Calcio` and leading numbers are ignored).
4. Any existing canonical score agrees with the PitchAPI score.
5. The statistic key does not already exist with a different canonical value.

Unmatched, ambiguous, score-conflicting and statistic-conflicting records are
reported and not written. The ingestion step never creates fixtures, teams,
results, identities, predictions or training rows.

## Operational limits

- PitchAPI quota headers were not returned in the probe. Confirm the account
  plan limit before increasing the default 120-request run budget.
- The current team crosswalk uses exact names, normalized club names and
  reviewed aliases. It is not yet a full 20-competition crosswalk. In a live
  154-observation run it matched 65 canonical fixtures and prepared 4,810
  statistics rows; 89 observations remained quarantined because the canonical
  snapshot had no fixture for that date/competition or the names were still
  ambiguous.
- The collector currently fetches team statistics only. Lineups and events are
  available but not yet promoted into canonical availability or event datasets.
- SportsAPI Pro collection remains disabled until its collector and ingestion
  path are implemented and tested.
- AFCON is not covered by PitchAPI.


## PR-07 gate record (2026-12-19)

Status: **PARTIAL — additional acquisition not authorised.**

- PitchAPI quota headers were absent from the live probe. The account plan,
  request ceiling and historical depth are not verified in this execution.
- Shared lineage is not established for every competition. Two providers that
  return the same upstream feed count as one lineage, not as independent
  corroboration.
- Cornerflick is the verified zero-cost path: no API key, resumable state, nine
  competitions, and canonical promotion with conflicts reported rather than
  overwritten.
- Consequence: PR-05 does not start. PitchAPI remains optional breadth until the
  quota, cost and lineage evidence is recorded. No paid collection is a
  prerequisite for progress.
- Recorded decision: `config/statistics_source_decisions.v1.json`.
