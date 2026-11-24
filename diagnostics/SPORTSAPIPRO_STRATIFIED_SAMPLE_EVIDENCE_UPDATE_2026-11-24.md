# SportsAPI Pro stratified fixture evidence update — 24 November 2026

## New official-source case

The public evidence packet now includes sample event `17513791`:

- Fixture: **AD Camacha vs CD Cinfães**
- Competition: Campeonato de Portugal, Group B / Campeonato de Portugal
- Provider kickoff: `2026-11-21T15:00:00Z`
- Provider status at the frozen snapshot: `notstarted`
- Official FPF match record: https://resultados.fpf.pt/Match/GetMatchInformation?matchId=2579500
- Official FPF report: https://www.fpf.pt/pt/News/Todas-as-not%C3%ADcias/Not%C3%ADcia/news/58852

The FPF match record lists AD Camacha 0–1 CD Cinfães on 21 November 2026 at 15:00 at Estádio da Camacha. Camacha is in Madeira, which used UTC+00:00 on that date; the official kickoff therefore equals 15:00 UTC, exactly matching the provider timestamp.

## Field outcomes

| Field | Outcome | Basis |
|---|---|---|
| Home team | `match` | FPF lists Ad Camacha as home |
| Away team | `match` | FPF lists Cd Cinfães as away |
| Competition | `match` | Official label matches provider's unique-tournament name |
| Country | `match` | Official FPF domestic competition record |
| Kickoff UTC | `match` | Exact 15:00 UTC conversion |
| Status | `match` | The provider snapshot preceded kickoff and `notstarted` was appropriate; the official FPF record later confirms the 0–1 completed match |

The FPF match page and news report are from the **same publisher family**. They are not counted as two independent source families. The new source family is `unresolved:fpf`, with `independence_status=unknown`; no claim is made that FPF is independent of SportsAPI Pro's upstream data.

## Reproducibility and safety

- Updated source packet: `data/public_evidence/fixture_anomaly_observations_2026-11-21.json`
- Versioned snapshot: `data/public_evidence/fixture_anomaly_observations_2026-11-21_event_context_v10.json`
- The event is present in the frozen 548-event sample.
- The existing 68-case private artifact is not retroactively changed. The push-triggered offline audit must produce a new artifact before updated aggregate counts are claimed.
- No provider/API requests were made.
- `canonical_ingestion=false`; `model_use_authorized=false`; no training, predictions or model-weight changes.

 
## Second official-source case — SC Covilhã vs Lusitano Ginásio Clube

The public evidence packet now also includes sample event `16560232`:

- Provider row: SC Covilhã vs Lusitano Ginásio Clube; Liga 3, Group B; `2026-11-21T16:00:00Z`; status `notstarted` at the frozen 20-Nov snapshot.
- Official FPF match report: https://www.fpf.pt/pt/News/Todas-as-not%C3%ADcias/Not%C3%ADcia/news/58853
- Official Sporting da Covilhã preview: https://sportingdacovilha.com/pt/noticias/proximo-encontro-3/

The FPF report confirms SC Covilhã 1–2 Lusitano GC in round 14 of Liga 3 Placard, Série B, at Estádio José Santos Pinto. The club preview published 15 November gives the same opponent, date and venue at 16:00. Covilhã is on mainland Portugal time (UTC+00:00), so the kickoff is exactly 16:00 UTC.

Field outcomes: home `match`; away `alias_only` (Lusitano GC vs Lusitano Ginásio Clube); competition `alias_only` (Liga 3 Placard / Série B vs Liga 3 / Group B); country `match`; kickoff UTC `match`; status `match` with `scheduled` adjudication at the 20-Nov snapshot. FPF and the club are distinct publishers, but technical upstream independence remains unknown for both. No independent-source credit is awarded.
