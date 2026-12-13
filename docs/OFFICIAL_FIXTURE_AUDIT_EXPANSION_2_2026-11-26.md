# Official fixture corroboration expansion 2 — 26 November 2026

## Decision

**PASS for an additional official-fixture sample only.** This audit adds 30 upcoming 2026/27 fixtures across five more target competitions. It does not qualify any provider for production or model use.

## Summary

| Measure | Result |
|---|---:|
| Additional unique fixtures | 30 |
| Additional target competitions | 5 |
| Provider observations | 39 |
| Exact ordered home/away matches | 30/30 |
| Exact UTC kickoff matches | 30/30 |
| Kickoff conflicts | 0 |

Across the three official fixture samples, OpenFooty now has **90 unique fixtures across 15 of 20 target competitions**, backed by **177 provider observations**, with no exact kickoff conflicts in the audited samples.

## Evidence and method

- Qualification workflow: [run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID 15145726727.
- Snapshot generated: 2026-11-26T18:45:33.249062Z.
- Retained artifact SHA-256: f6d8830cea7db7ad3bc6709a2ee4d5a1823ea39213eb6f517f7e8b19b6cc5431.
- Each fixture was matched by ordered home/away identity. Official local kickoff was converted using the listed IANA timezone and compared with provider UTC kickoff.
- Provider-native event IDs, provider team IDs/names, raw filenames, response URLs, retrieval timestamps and response SHA-256 hashes are preserved in the JSON audit.
- The sample was selected from the retained qualification artifact. No new API calls were made for this audit.

## Fixture sample

### Serie B

Official source: [Lega B / Lega Nazionale Professionisti B — Serie BKT calendar](https://www.legab.it/seriebkt/calendario). Timezone: Europe/Rome (CET, UTC+1).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 28 Nov 15:00 | 14:00Z | Ascoli – Virtus Entella | DataSportsAPI 1221756; Highlightly 1362982808 |
| 28 Nov 15:00 | 14:00Z | Carrarese – Juve Stabia | DataSportsAPI 1221757; Highlightly 1362983659 |
| 28 Nov 15:00 | 14:00Z | Empoli – Hellas Verona | DataSportsAPI 1221755; Highlightly 1362985361 |
| 28 Nov 17:15 | 16:15Z | L.R. Vicenza – Cesena | DataSportsAPI 1221758; Highlightly 1362986212 |
| 28 Nov 19:30 | 18:30Z | Palermo – Benevento | DataSportsAPI 1221759; Highlightly 1362987914 |
| 29 Nov 15:00 | 14:00Z | Modena – Padova | DataSportsAPI 1221760 |

### UEFA Europa League

Official source: [UEFA — 2026/27 league-phase fixtures](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-uefa-europa-league-all-the-league-phase-fixtures-and-re/) and [Matchday 5 briefing](https://www.uefa.com/uefaeuropaleague/news/02ab-221b7fac106f-ef047ae48cd4-1000--europa-league-matchday-5-briefing-bournemouth-and-olympiacos-chasing-top-marks-celtic-and-milan-on-comeback-trail/). Timezone: Europe/Paris (CET, UTC+1); selected kickoffs are 21:00 CET.

| Local kickoff | UTC kickoff | Official fixture | DataSportsAPI event ID |
|---|---|---|---|
| 26 Nov 21:00 | 20:00Z | AC Sparta Praha – AZ Alkmaar | 669867 |
| 26 Nov 21:00 | 20:00Z | Crystal Palace – Real Sociedad | 247025 |
| 26 Nov 21:00 | 20:00Z | Ferencváros TC – NK Celje | 669868 |
| 26 Nov 21:00 | 20:00Z | Juventus – Omonia Nicosia | 247113 |
| 26 Nov 21:00 | 20:00Z | NEC Nijmegen – Stade Rennais | 247415 |
| 26 Nov 21:00 | 20:00Z | OFI Crete – RSC Anderlecht | 669869 |

### UEFA Conference League

Official source: [UEFA — 2026/27 league-phase fixtures](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/) and [Matchday 4 briefing](https://www.uefa.com/uefaconferenceleague/news/02ab-221b8c38a899-8ff9a785da68-1000--conference-league-matchday-4-briefing-brighton-face-test-monaco-and-trabzonspor-travel/). Timezone: Europe/Paris (CET, UTC+1); selected kickoffs are 21:00 CET.

| Local kickoff | UTC kickoff | Official fixture | DataSportsAPI event ID |
|---|---|---|---|
| 26 Nov 21:00 | 20:00Z | FC Nordsjælland – Panathinaikos FC | 622162 |
| 26 Nov 21:00 | 20:00Z | FK Borac Banja Luka – Atalanta | 247102 |
| 26 Nov 21:00 | 20:00Z | HNK Hajduk Split – Sint-Truidense VV | 670415 |
| 26 Nov 21:00 | 20:00Z | Inter Club d'Escaldes – FC København | 670416 |
| 26 Nov 21:00 | 20:00Z | KAA Gent – FK Crvena zvezda | 670417 |
| 26 Nov 21:00 | 20:00Z | CSKA Sofia – Trabzonspor | 670414 |

### Eredivisie

Official source: [KNVB — Eredivisie programme](https://www.knvb.nl/competities/eredivisie/programma) and [official match appointments](https://www.knvb.nl/downloads/bestand/30396/aanstellingen27-30november). Timezone: Europe/Amsterdam (CET, UTC+1).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 20:00 | 19:00Z | FC Groningen – Willem II | Highlightly 1320955322; football-data.org 558820 |
| 28 Nov 16:30 | 15:30Z | Excelsior – Telstar | Highlightly 1320953620; football-data.org 558825 |
| 28 Nov 18:45 | 17:45Z | PSV – Go Ahead Eagles | Highlightly 1320957024; football-data.org 558826 |
| 28 Nov 21:00 | 20:00Z | SC Cambuur-Leeuwarden – Sparta Rotterdam | Highlightly 1320951918; football-data.org 558819 |
| 29 Nov 12:15 | 11:15Z | ADO Den Haag – FC Utrecht | football-data.org 558827 |
| 29 Nov 14:30 | 13:30Z | Feyenoord Rotterdam – AFC Ajax | football-data.org 558824 |

### Saudi Pro League

Official source: [Saudi Pro League — fixtures and results](https://www.spl.com.sa/en/fixtures-results) and [official Matchweek 13 schedule PDF](https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf). Timezone: Asia/Riyadh (AST, UTC+3).

| Local kickoff | UTC kickoff | Official fixture | DataSportsAPI event ID |
|---|---|---|---|
| 27 Nov 15:15 | 12:15Z | Al-Kholood – Al-Khaleej | 1085949 |
| 27 Nov 17:20 | 14:20Z | Al-Qadsiah – Al-Fayha | 1085950 |
| 27 Nov 20:30 | 17:30Z | Al-Ittihad – NEOM SC | 1085951 |
| 28 Nov 15:15 | 12:15Z | Al-Hazem – Al-Nassr | 1085952 |
| 28 Nov 17:20 | 14:20Z | Al-Ettifaq – Al-Hilal | 1084837 |
| 28 Nov 20:30 | 17:30Z | Al-Ahli – Al-Taawoun | 1085953 |

## Interpretation and limits

- This is a sample, not a census of any competition or all 20 target competitions.
- It validates upcoming fixture identity and kickoff only; it is not a completed-result or historical-score validation.
- UEFA league-phase matches in this sample are one-provider observations; their official schedule corroboration does not establish independent provider agreement.
- Cross-provider agreement does not establish independent upstream origins. Provider lineage remains unresolved.
- All observations remain quarantined. No canonical ingestion, source promotion, training, scoring or prediction activation is authorized.
- No automatic fuzzy identity links or canonical team IDs were created.

Machine-readable evidence: [official fixture audit expansion 2 JSON](../data/verification/official_fixture_audit_expansion_2_2026-11-26.json).
