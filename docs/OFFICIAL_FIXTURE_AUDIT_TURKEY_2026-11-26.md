# Türkiye Süper Lig official fixture corroboration — 26 November 2026

## Decision

**PASS for a six-fixture official schedule corroboration sample.** This resolves a region-aware competition-name gap in the retained provider snapshot: DataSportsAPI labels the competition "Trendyol Süper Lig", while Highlightly labels it "Süper Lig". The TFF schedule establishes the competition and Türkiye region. No global provider mapping is activated by this audit.

## Summary

| Measure | Result |
|---|---:|
| Unique fixtures | 6 |
| Provider observations | 9 |
| Exact ordered home/away matches | 6/6 |
| Exact UTC kickoff matches | 6/6 |
| Kickoff conflicts | 0 |

Official source: [Turkish Football Federation — Trendyol Süper Lig Matchweek 13 programme](https://www.tff.org/default.aspx?ftxtID=2966&pageID=600), published 26 November 2026. Local kickoff times are Türkiye time (Europe/Istanbul, UTC+3).

| Local kickoff | UTC kickoff | Official fixture | Provider event IDs |
|---|---|---|---|
| 27 Nov 20:00 | 17:00Z | Corendon Alanyaspor – Tümosan Konyaspor | DataSportsAPI 661774; Highlightly 1348389009 |
| 27 Nov 20:00 | 17:00Z | Çaykur Rizespor A.Ş. – Kasımpaşa A.Ş. | DataSportsAPI 661775; Highlightly 1348394966 |
| 28 Nov 16:00 | 13:00Z | Samsunspor A.Ş. – Gençlerbirliği | DataSportsAPI 661776 |
| 28 Nov 19:00 | 16:00Z | Gaziantep Futbol Kulübü A.Ş. – Amed Sportif Faaliyetler | DataSportsAPI 661777; Highlightly 1348393264 |
| 29 Nov 13:30 | 10:30Z | Arca Çorum FK – Kocaelispor | DataSportsAPI 661778 |
| 29 Nov 16:00 | 13:00Z | Eyüpspor – İstanbul Başakşehir FK | DataSportsAPI 661779 |

## Interpretation and limits

- This sample establishes event identity and kickoff only; it does not validate scores or historical performance.
- The competition mapping remains region-qualified: target competition Süper Lig, region Türkiye. Do not conflate it with Turkish amateur Süper Amatör leagues or other similarly named competitions.
- The two-provider matches do not establish independent upstream lineage.
- Provider observations remain quarantined. No canonical ingestion, source promotion, automatic alias links or prediction use is authorized.
- The raw provider observations are unchanged. The JSON audit preserves provider-native event/team IDs and response hashes, URLs and retrieval timestamps.

Machine-readable evidence: [official fixture audit JSON](../data/verification/official_fixture_audit_turkey_2026-11-26.json).
