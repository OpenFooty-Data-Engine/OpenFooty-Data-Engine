# Official fixture corroboration audit — 26 November 2026

## Result

**PASS for the stratified official-fixture corroboration sample only.** Thirty upcoming fixtures were checked against official competition schedules across five target competitions. Every selected event has exact ordered home/away identity after event-level name review and exact UTC kickoff agreement.

| Measure | Result |
|---|---:|
| Unique fixtures checked | 30 |
| Target competitions | 5 |
| Fixtures per competition | 6 |
| Provider observations | 78 |
| DataSportsAPI observations | 30 |
| football-data.org observations | 29 |
| Highlightly observations | 19 |
| Observations with raw response provenance | 78 / 78 |
| Kickoff conflicts in selected sample | 0 |
| Automatic fuzzy links created | 0 |
| Canonical team IDs assigned | 0 |

## Fixture evidence

All times below show the official local kickoff and the exact UTC instant shared by the selected provider observations.

### Premier League

Official source: [Premier League November fixture amendments](https://www.premierleague.com/en/news/4725574). The source states times are GMT and default to 15:00 unless otherwise stated.

| Fixture | Local | UTC |
|---|---:|---:|
| Nottingham Forest v Chelsea | 27 Nov 20:00 | 20:00Z |
| Leeds United v Coventry City | 28 Nov 15:00 | 15:00Z |
| Manchester United v Brentford | 28 Nov 15:00 | 15:00Z |
| Ipswich Town v Aston Villa | 28 Nov 17:30 | 17:30Z |
| Everton v Liverpool | 29 Nov 12:00 | 12:00Z |
| Brighton & Hove Albion v Newcastle United | 29 Nov 14:05 | 14:05Z |

### Bundesliga

Official source: [DFL / Bundesliga fixtures export](https://products.bundesliga.com/fixtures), which publishes both CET and UTC kickoff times.

| Fixture | Local (CET) | UTC |
|---|---:|---:|
| SV Werder Bremen v Borussia Mönchengladbach | 27 Nov 20:30 | 19:30Z |
| 1. FSV Mainz 05 v 1. FC Union Berlin | 28 Nov 15:30 | 14:30Z |
| Hamburger SV v FC Bayern München | 28 Nov 15:30 | 14:30Z |
| 1. FC Köln v SV Elversberg | 28 Nov 15:30 | 14:30Z |
| SC Paderborn 07 v FC Schalke 04 | 28 Nov 15:30 | 14:30Z |
| VfB Stuttgart v Eintracht Frankfurt | 28 Nov 18:30 | 17:30Z |

### Serie A

Official source: [Lega Serie A matchday 13 referee appointments](https://en.legaseriea.it/serie-a/news/the-referees-for-the-13th-round-x6016).

| Fixture | Local (CET) | UTC |
|---|---:|---:|
| Venezia v Bologna | 27 Nov 20:45 | 19:45Z |
| Frosinone v Parma | 28 Nov 15:00 | 14:00Z |
| Torino v Lazio | 28 Nov 18:00 | 17:00Z |
| Inter v Genoa | 28 Nov 20:45 | 19:45Z |
| Udinese v Fiorentina | 29 Nov 12:30 | 11:30Z |
| Sassuolo v Napoli | 29 Nov 15:00 | 14:00Z |

### La Liga

Official source: [LALIGA 2026/27 schedule](https://www.laliga.com/en-GB/laliga-easports).

| Fixture | Local (CET) | UTC |
|---|---:|---:|
| Levante UD v Real Racing Club | 27 Nov 21:00 | 20:00Z |
| Real Betis v Rayo Vallecano | 28 Nov 14:00 | 13:00Z |
| Málaga CF v Athletic Club | 28 Nov 16:15 | 15:15Z |
| Elche CF v Atlético de Madrid | 28 Nov 18:30 | 17:30Z |
| Real Madrid v Deportivo Alavés | 28 Nov 21:00 | 20:00Z |
| Valencia CF v CA Osasuna | 29 Nov 14:00 | 13:00Z |

### Championship

Official source: [EFL referee appointments, 27 November–6 December](https://www.efl.com/news/2026/november/26/referee-appointments--27-november---6-december/).

| Fixture | Local (GMT) | UTC |
|---|---:|---:|
| Southampton v Middlesbrough | 27 Nov 20:00 | 20:00Z |
| Blackburn Rovers v Charlton Athletic | 28 Nov 12:30 | 12:30Z |
| Lincoln City v Wolverhampton Wanderers | 28 Nov 12:30 | 12:30Z |
| Preston North End v Norwich City | 28 Nov 12:30 | 12:30Z |
| Birmingham City v Bolton Wanderers | 28 Nov 15:00 | 15:00Z |
| Derby County v Watford | 28 Nov 15:00 | 15:00Z |

## Method and provenance

1. Started from the retained qualification snapshot generated at `2026-11-26T18:45:33.249062Z`: [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID `15145726727`.
2. Selected six fixtures from each of five competitions.
3. Required exact target competition, ordered home/away identity after explicit event-level spelling review, and exact UTC kickoff. No kickoff tolerance or fuzzy auto-linking was used.
4. Matched every provider observation back to its raw response filename, request URL, retrieval timestamp and SHA-256 response hash. The machine-readable register contains the raw response manifest and provider-native event, competition, season and team IDs.
5. Converted official local kickoff times using the relevant IANA timezone: Europe/London (GMT) or Europe/Berlin, Europe/Rome and Europe/Madrid (CET, UTC+1).

## Interpretation and limits

- This is a 30-fixture stratified sample, not a census of all observations or all 20 target competitions.
- Official schedule agreement confirms event context and kickoff; it does **not** establish independent provider upstream lineage or the provenance of every field.
- Provider rows remain quarantined. This audit does not authorize canonical ingestion, source promotion, training, model activation or prediction readiness.
- Raw provider rows were not modified. Native IDs, source provenance and hashes remain intact.
- Event-level name review does not create reusable canonical team aliases or authorize automatic fuzzy matching.
- The source qualification snapshot was quota-limited and must not be treated as a complete provider capability measurement.

Machine-readable evidence: [`data/verification/official_fixture_audit_2026-11-26.json`](../data/verification/official_fixture_audit_2026-11-26.json).
