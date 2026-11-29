# API Ninjas team identity evidence audit — 29 November 2026

## Scope

Offline consistency review of the retained 27 November candidate queue:

- Source: data/verification/api_ninjas_team_identity_queue_2026-11-27.json
- Queue generated: 2026-11-27T18:50:49.026332Z
- Season scope: 2026-27
- Input fixture observations: 119
- Unique API Ninjas team IDs: 238
- No provider calls were made for this audit.

This review checks the structure and consistency of existing official-event evidence attached to the 149 single-name candidate rows. It does not assign canonical IDs, promote mappings or establish provider independence.

## Results

| Measure | Result |
|---|---:|
| Single official-name candidates | 149 |
| Candidates with exactly one distinct official team name | 149/149 |
| Candidates with at least one official-event evidence row | 149/149 |
| Candidate evidence rows | 229 |
| Evidence rows labelled same event + exact UTC kickoff | 206 |
| Evidence rows labelled same ordered event + exact UTC kickoff | 23 |
| Candidate team IDs with evidence from multiple providers | 64 |
| Candidate team IDs with evidence from one provider only | 85 |
| Candidate team IDs with repeated same-fixture evidence across providers | 62 |
| Same official fixture label with conflicting recorded UTC kickoffs | 0 |
| Candidate team IDs represented by multiple distinct official fixture contexts | 12 |
| Candidate rows with more than one official publisher | 0 |
| Canonical team IDs assigned | 0 |

The 12 rows represented by multiple fixture contexts are team-level cross-checks across different matches. They are not kickoff conflicts. For every repeated official fixture label in this queue, the recorded UTC kickoff values agree.

## Candidate coverage by competition

| Provider competition code | Candidate team IDs |
|---|---:|
| championship | 21 |
| epl | 18 |
| laliga | 13 |
| scottishpremiership | 12 |
| seriea | 12 |
| ligue1 | 11 |
| serieb | 11 |
| bundesliga | 10 |
| eredivisie | 10 |
| laliga2 | 9 |
| saudiproleague | 6 |
| superlig | 6 |
| bundesliga2 | 6 |
| primeiraliga | 4 |
| **Total** | **149** |

The queue covers 14 competitions. It is not full 20-competition team coverage.

## Interpretation

1. The 149 single-name candidates are internally well-formed review candidates: each has one official team-name candidate and at least one attached official fixture-context evidence row.
2. The evidence comprises 229 records. 64 team IDs have evidence from multiple data providers; 85 have only one provider represented.
3. All 149 candidate team IDs' evidence points to one official publisher per candidate. Multiple data providers referencing the same official schedule page do not create multiple independent official publishers and do not prove that those data providers have independent upstream origins.
4. The 62 repeated same-fixture evidence groups show exact recorded kickoff agreement between provider observations and the official fixture context. They strengthen the candidate review but do not replace season-scoped canonical team mapping.
5. The 12 multi-fixture candidates are expected team-level evidence across different events; no same-fixture kickoff conflict was found.
6. The other 77 provider team IDs remain without an exact official-name candidate in the bounded alias register. The 12 MLS IDs remain outside the 20-competition project registry.

## Next review action

Manually review the 149 candidates in competition batches, starting with candidates supported by multiple providers and exact ordered event/kickoff context. For each candidate, verify the season, official club identity, event context and provider team ID continuity. Record an explicit reviewer decision and evidence reference before creating a canonical crosswalk. Keep the 77 no-candidate IDs unresolved until official evidence is found. Do not use fuzzy name similarity as a substitute.

## Reproduction logic

The counts above were derived from the committed JSON queue using these rules:

- Select items whose resolution status is single_official_name_candidate_manual_review.
- Count unique official team names, provider IDs and official publishers within each item.
- Count evidence rows by official event-context label.
- Group evidence by official fixture label; compare distinct kickoff_utc values only within the same fixture label. Different fixture labels for the same team are separate events, not conflicting kickoff times.
- Count a team as multi-provider only when its candidate evidence names more than one provider.
- Do not convert candidate counts into canonical mappings.

## Decision

**MANUAL REVIEW QUEUE IS STRUCTURALLY SUPPORTED; CANONICAL IDENTITY REMAINS UNRESOLVED.**

No canonical team IDs, provider links, canonical fixtures or prediction-ready records were created. No source priority, model settings, training, prediction or ledger behavior changed.
