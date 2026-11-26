# Official fixture corroboration expansion — 26 November 2026

## Decision

**PASS for an additional stratified official-fixture corroboration sample only.** This adds 30 upcoming 2026/27 fixtures across five target competitions not represented in the original sample. It does not qualify any provider for production or model use.

## Summary

| Measure | Result |
|---|---:|
| Additional unique fixtures | 30 |
| Additional target competitions | 5 |
| Provider observations | 60 |
| Exact ordered home/away matches | 30/30 |
| Exact UTC kickoff matches | 30/30 |
| Kickoff conflicts | 0 |

Combined with the earlier sample, the project now has **60 unique upcoming fixtures across 10 target competitions**, backed by **138 provider observations**, with no exact kickoff conflicts in either audited sample.

## Evidence and method

- Qualification workflow: [run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID `15145726727`.
- Snapshot generated: `2026-11-26T18:45:33.249062Z`.
- Retained artifact SHA-256: `f6d8830cea7db7ad3bc6709a2ee4d5a1823ea39213eb6f517f7e8b19b6cc5431`.
- Each fixture was matched by ordered home/away identity. Official local kickoff was converted using the stated IANA timezone and compared with provider UTC kickoff.
- Provider-native event IDs, provider team IDs and names, raw filenames, response URLs, retrieval timestamps and response SHA-256 hashes are preserved in the JSON audit.
- The sample was selected from the retained artifact. No new API calls were made for this audit.

## Fixture sample

### 2. Bundesliga

Official source: [DFB Datencenter / DFL — Matchday 13](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/13). Timezone: Europe/Berlin (CET, UTC+1).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 18:30 | 17:30Z | 1. FC Heidenheim – 1. FC Nürnberg | DataSportsAPI `1221774`; Highlightly `1341385279` |
| 27 Nov 18:30 | 17:30Z | VfL Bochum – SV Darmstadt 98 | DataSportsAPI `1221775`; Highlightly `1341382726` |
| 28 Nov 13:00 | 12:00Z | Hertha BSC – Karlsruher SC | DataSportsAPI `1221777` |
| 28 Nov 13:00 | 12:00Z | SG Dynamo Dresden – FC St. Pauli | DataSportsAPI `1221776` |
| 28 Nov 13:00 | 12:00Z | Holstein Kiel – 1. FC Kaiserslautern | DataSportsAPI `1221778` |
| 28 Nov 20:30 | 19:30Z | VfL Osnabrück – Hannover 96 | DataSportsAPI `1221779`; Highlightly `1341389534` |

### Segunda División

Official source: [LALIGA — Matchday 16 schedule](https://www.laliga.com/donde-ver-laliga-hypermotion). Timezone: Europe/Madrid (CET, UTC+1).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 20:30 | 19:30Z | CD Leganés – CE Sabadell | DataSportsAPI `932728`; Highlightly `1336107377` |
| 28 Nov 14:00 | 13:00Z | UD Las Palmas – FC Andorra | DataSportsAPI `1221732` |
| 28 Nov 16:15 | 15:15Z | Albacete BP – CD Tenerife | DataSportsAPI `1221734`; Highlightly `1336101420` |
| 28 Nov 16:15 | 15:15Z | CD Eldense – Girona FC | DataSportsAPI `1221733`; Highlightly `1336104824` |
| 28 Nov 18:30 | 17:30Z | SD Eibar – Burgos CF | DataSportsAPI `1221735`; Highlightly `1336103973` |
| 28 Nov 21:00 | 20:00Z | Real Valladolid CF – Real Sociedad B | DataSportsAPI `1221736`; Highlightly `1336109930` |

### Ligue 1

Official source: [Ligue 1 / LFP — Matchday 12 schedule](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027). Timezone: Europe/Paris (CET, UTC+1).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 20:45 | 19:45Z | Stade Brestois 29 – Paris FC | DataSportsAPI `237667`; Highlightly `1321459114`; football-data.org `559616` |
| 28 Nov 17:15 | 16:15Z | Angers SCO – RC Lens | DataSportsAPI `237552`; Highlightly `1321457412`; football-data.org `559612` |
| 28 Nov 20:45 | 19:45Z | Le Havre AC – RC Strasbourg Alsace | DataSportsAPI `237817`; Highlightly `1321459965`; football-data.org `559613` |
| 28 Nov 20:45 | 19:45Z | Le Mans FC – LOSC Lille | DataSportsAPI `237583`; Highlightly `1321460816`; football-data.org `559617` |
| 28 Nov 20:45 | 19:45Z | OGC Nice – ES Troyes AC | DataSportsAPI `237766`; Highlightly `1321462518`; football-data.org `559620` |
| 28 Nov 20:45 | 19:45Z | Paris Saint-Germain FC – FC Lorient | DataSportsAPI `237690`; Highlightly `1321463369`; football-data.org `559614` |

### Scottish Premiership

Official source: [Scottish Professional Football League — Premiership fixtures](https://spfl.co.uk/league/premiership). Timezone: Europe/London (GMT, UTC+0).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 28 Nov 15:00 | 15:00Z | Aberdeen – Dundee FC | DataSportsAPI `657939`; Highlightly `1324762696` |
| 28 Nov 15:00 | 15:00Z | Dundee United – St. Johnstone | DataSportsAPI `657940`; Highlightly `1324763547` |
| 28 Nov 15:00 | 15:00Z | Rangers – Falkirk FC | DataSportsAPI `657941`; Highlightly `1324766100` |
| 28 Nov 15:00 | 15:00Z | St. Mirren – Kilmarnock | DataSportsAPI `657942`; Highlightly `1324766951` |
| 28 Nov 17:45 | 17:45Z | Motherwell – Hibernian | DataSportsAPI `657943`; Highlightly `1324765249` |
| 29 Nov 15:00 | 15:00Z | Heart of Midlothian – Celtic | DataSportsAPI `657944` |

### Primeira Liga

Official source: [Liga Portugal — Jornada 12 schedule](https://www.ligaportugal.pt/noticias/28531/horarios-definidos-ate-a-12.a-jornada). Timezone: Europe/Lisbon (WET, UTC+0).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 20:15 | 20:15Z | CS Marítimo – CD Nacional | Highlightly `1340794685`; football-data.org `567361` |
| 28 Nov 15:30 | 15:30Z | FC Arouca – Rio Ave FC | Highlightly `1340790430`; football-data.org `567362` |
| 28 Nov 15:30 | 15:30Z | Moreirense FC – CD Santa Clara | Highlightly `1340795536`; football-data.org `567357` |
| 28 Nov 18:00 | 18:00Z | Académico de Viseu FC – FC Alverca | Highlightly `1340789579`; football-data.org `567364` |
| 28 Nov 20:30 | 20:30Z | Vitória SC – CF Estrela Amadora | Highlightly `1340796387`; football-data.org `567356` |
| 29 Nov 18:00 | 18:00Z | Gil Vicente FC – GD Estoril Praia | football-data.org `567363` |

## Interpretation and limits

- This is a sample, not a census of any competition or of all 20 target competitions.
- It validates upcoming fixture identity and kickoff only; it is not a completed-result or historical-score validation.
- Cross-provider agreement does not establish independent upstream origins. Provider lineage remains unresolved.
- All observations remain quarantined. No canonical ingestion, source promotion, training, scoring or prediction activation is authorized.
- No automatic fuzzy identity links or canonical team IDs were created.

Machine-readable evidence: [official fixture audit expansion JSON](../data/verification/official_fixture_audit_expansion_2026-11-26.json).
