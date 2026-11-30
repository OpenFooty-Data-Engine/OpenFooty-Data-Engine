# Official club-profile identity review — 30 November 2026

**Bounded result: seven sporting-club identities reviewed; seven OpenFootball source links approved; seven official profile links added; seven official display aliases accepted. No provider API crosswalk links were approved.**

## Decisions

The seven candidates were reviewed individually against their retained official 2026/27 competition membership and official club-profile evidence. The official profiles were also rechecked where current pages were available.

| Canonical sporting club | Official display alias | Competition | Scope decision |
|---|---|---|---|
| FC Internazionale Milano | Inter | Serie A 2026/27 | IT, men's senior first team |
| AC Milan | Milan | Serie A 2026/27 | IT, men's senior first team |
| SSC Napoli | Napoli | Serie A 2026/27 | IT, men's senior first team |
| Académico de Viseu FC | Académico | Liga Portugal Betclic 2026/27 | PT, men's senior first team |
| RC Celta de Vigo | Celta | LALIGA EA SPORTS 2026/27 | ES, men's senior first team |
| Real Racing Club de Santander | R. Racing Club | LALIGA 2026/27 | ES, men's senior first team |
| RC Deportivo La Coruña | RC Deportivo | LALIGA 2026/27 | ES, men's senior first team |

The seven original OpenFootball source links are now approved using the already-confirmed 2026/27 official membership plus the corresponding official profile. Seven new official-profile source links and seven accepted official-display aliases were added.

## Legal-entity boundaries

The canonical entity remains the sporting club. The decision does not merge a club with a SAD/corporate legal entity:

- Académico's official profile gives the registered name Académico de Viseu Futebol Clube – Futebol, SAD.
- Celta's official club material identifies Real Club Celta de Vigo, S.A.D.
- Racing's official profile and club pages identify Real Racing Club SAD.
- Deportivo's official profile identifies Real Club Deportivo de A Coruña SAD.
- For Inter, Milan and Napoli, the official short display name and club profile are supported; full legal-name equivalence is not asserted.

No separate legal-entity records were created and canonical_club_id remains null for all seven.

## Registry result

| Measure | Before | After |
|---|---:|---:|
| Canonical teams | 156 | 156 |
| Teams with evidence-reviewed identity | 0 | 7 |
| Source-seeded identities still unreviewed | 156 | 149 |
| Source links | 156 | 163 |
| Approved source links | 0 | 14 |
| Accepted official aliases | 0 | 7 |
| Confirmed season memberships | 156 | 156 |
| Provider API links approved | 0 | 0 |

Association scope remains null because the reviewed profile evidence does not establish the national-association field in the identity registry. Upstream lineage is not assessed. The other 149 canonical teams and all provider API crosswalk candidates remain unreviewed or pending.

## Evidence and audit trail

The append-only decision ledger is official_club_profile_decisions.v1.json. The registry snapshot records the seven identity status changes, 14 source-link decisions, seven alias decisions and corresponding identity events. The original candidate evidence file and membership decisions were left unchanged.

No provider API calls, fixture writes, prediction writes, or bulk mapping approvals were performed.
