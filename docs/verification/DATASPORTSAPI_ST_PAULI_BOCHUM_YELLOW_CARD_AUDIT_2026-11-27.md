# St. Pauli 2–0 Bochum — official yellow-card comparison, 27 November 2026

## Result

The Bundesliga's official Matchday 12 live ticker lists five yellow-card events. Official club squad pages identify four players as St. Pauli players and one as a Bochum player.

| Scope | DataSportsAPI | Official timeline | Result |
|---|---:|---:|---|
| St. Pauli (home) | 3 | 4 | Conflict |
| Bochum (away) | 2 | 1 | Conflict |
| Match total | 5 | 5 | Exact |

The match total agrees, but the home/away allocation does not. This is preserved as a provider conflict, not silently corrected.

## Official event evidence

- 7' — Tom Meyer, VfL Bochum
- 14' — Eric Smith, FC St. Pauli
- 45+1' — Abdoulie Ceesay, FC St. Pauli
- 90+2' — Sam Klein, FC St. Pauli
- 90+5' — Mansour Ouro-Tagba, FC St. Pauli

Sources:
- [Bundesliga official match live ticker](https://www.bundesliga.com/en/2bundesliga/matchday/2026-2027/12/fc-st-pauli-vs-vfl-bochum-1848/liveticker/)
- [FC St. Pauli official squad listing](https://www.bundesliga.com/en/2bundesliga/clubs/fc-st-pauli/stats)
- [VfL Bochum official squad listing](https://www.bundesliga.com/en/2bundesliga/clubs/vfl-bochum-1848/stats)

## Provider provenance

- Fixture: FC St. Pauli 2–0 VfL Bochum 1848, 21 November 2026, 19:30 UTC.
- DataSportsAPI event ID: `1059328`.
- Provider request: `https://api.datasportsapi.com/v2/fixtures/1059328/statistics`.
- Retrieved: `2026-11-27T07:12:59.560845Z`.
- Raw response SHA-256: `77633ad606a171b4a8fa37ad9b57359dab035b198201e32ef2c738e47fb16b2b`.

## Additional xG note

The Bundesliga match page reports official xGoals of 3.33–1.24; DataSportsAPI reports expectedGoals of 2.67–1.35. The provider's xG methodology is not documented, so these values are not treated as a direct comparison or scored as a conflict.

## Interpretation

- One fixture and one metric family only; this adds a fourth competition to the bounded official statistics sample.
- Match-total yellow cards agree, but team-level allocation conflicts.
- Do not alter the raw provider values. If later evidence explains the counting convention, record a separate adjudication overlay.
- No source promotion, canonical ingestion, feature activation, training or prediction follows from this sample.

Machine-readable evidence: [`datasportsapi_st_pauli_bochum_yellow_card_audit_2026-11-27.json`](../../data/verification/datasportsapi_st_pauli_bochum_yellow_card_audit_2026-11-27.json).
