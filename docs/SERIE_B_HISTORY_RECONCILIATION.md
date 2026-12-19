# Serie B historical reconciliation and opponent-history diagnosis

Status date: 19 December 2026. This document records two read-only diagnostics
for the Serie B reconstruction. Neither diagnostic writes canonical fixtures,
results, teams, statistics or predictions.

## 1. Football Charts historical overlay

Command:

```bash
openfooty reconcile-serie-b-history \
  --football-charts-csv /path/to/football_charts_matches.csv \
  --data-dir data/processed \
  --output diagnostics/serie_b_history \
  --espn-crosscheck
```

The command verifies the pinned file SHA-256
`08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10`, reads the
canonical `it-serie-b:2025-26` fixtures and results, and writes:

- `serie_b_history_reconciliation_<timestamp>.json` and `.md`;
- `serie_b_history_candidate_overlay_<timestamp>.json` for eligible rows;
- `serie_b_history_kickoff_review_<timestamp>.json` for kickoff conflicts.

Measured result from the pinned archive:

| Measure | Result |
|---|---:|
| Football Charts Serie B 2025/26 rows | 390 |
| Canonical 2025/26 fixtures | 380 |
| Eligible result/kickoff candidates | 199 |
| Kickoff conflicts | 179 |
| Unresolved rows (play-off fixtures absent from canonical schedule) | 12 |
| Score conflicts | 0 |
| Canonical writes | 0 |

All 378 matched rows agree on the final score. The 12 unresolved rows are
post-season play-off matches that are not in the canonical regular-season
fixture set; they are not silently attached to a regular-season fixture.

### Kickoff finding

For 178 of the 179 kickoff conflicts, the independent ESPN public `ita.2`
scoreboard agrees with the Football Charts UTC kickoff and disagrees with the
canonical OpenFootball-derived UTC kickoff. The canonical local clock is one
hour early for those fixtures. One row, Südtirol vs Avellino on 2025-11-29,
matches neither source exactly (ESPN 14:30Z, Football Charts 14:00Z, canonical
13:00Z) and remains unresolved.

The kickoff review overlay is therefore evidence for an owner-approved
correction, not an automatic rewrite. The original canonical rows and raw
OpenFootball payloads remain unchanged.

## 2. Opponent-history eligibility

Command:

```bash
openfooty sos-eligibility-report \
  --data-dir data/processed \
  --team-registry data/identity/forward_owner_approved_2026-12-19/identity_registry.v1.snapshot.json \
  --competition it-serie-b \
  --season it-serie-b:2026-27 \
  --previous-season it-serie-b:2025-26 \
  --output diagnostics/sos
```

Measured result for the ten scheduled Serie B 2026/27 targets in the current
canonical snapshot:

| Measure | Result |
|---|---:|
| Target fixtures | 10 |
| Built SOS features | 9 |
| Blocked target (official team identity unresolved) | 1 |
| Opponent slots assessed | 130 |
| Opponent slots below the ten-match minimum | 75 |
| Target-team history matches missing | 50 |
| History rows passing identity, kickoff, result and provenance gates | 114 |
| History rows with missing kickoff time | 9 |
| History rows with unresolved team identity | 9 |

The report keeps the ten-match requirement unchanged. It identifies the exact
opponents and the exclusion reasons behind each shortfall, including missing
results, missing kickoff times, unapproved identity links and rows retrieved
after the forecast cutoff.

## 3. Identity gaps exposed

The forward identity registry has approved 2025/26 OpenFootball links for 16 of
20 Serie B clubs. The missing clubs are Delfino Pescara, AC Reggiana 1919,
Spezia Calcio and SSC Bari. Every history fixture involving one of those clubs is
excluded from the SOS evidence. The current 2026/27 official registry also
lacks both team links for one scheduled target fixture.

These are identity-review actions, not threshold changes. Do not lower the
ten-match minimum and do not impute missing history.

## 4. Guardrails

- No provider request is made by the SOS report.
- The Football Charts reconciliation makes no provider request unless
  `--espn-crosscheck` is explicitly supplied.
- No canonical dataset is written by either report.
- Conflicts remain conflicts. Unresolved rows remain unresolved.
- The existing prediction-readiness thresholds are unchanged.
