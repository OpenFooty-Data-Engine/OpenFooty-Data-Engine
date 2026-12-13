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

 
## Third official-source case — Santiago Mascotelos vs FC Marinhas

The public evidence packet now includes sample event `17102202`:

- Provider row: Santiago Mascotelos vs FC Marinhas; A.F. Braga Pro-nacional; `2026-11-21T15:00:00Z`; status `notstarted`.
- Official AF Braga programme: https://afbraga.fpf.pt/DesktopModules/InstitutionalDocuments/DownloadFiles.ashx?IdDoc=195482

AF Braga's Nota Informativa Nº 11, dated 20 November and explicitly updated at 18:00, lists fixture 111.01.085.0 as Santiago Mascotelos FC vs FC Marinhas in Pró-Nacional Seniores at 15:00 on 21 November. The venue is in Candoso Santiago, mainland Portugal (UTC+00:00), so the official time converts to 15:00 UTC. The programme was updated before the provider snapshot at 19:15:07Z on 20 November.

Field outcomes: home `alias_only`; away `match`; competition `alias_only`; country `match`; kickoff UTC `match`; status `match` with `scheduled` adjudication. The AF Braga publisher family remains `unknown` for upstream independence; no independent-source credit is awarded.

 
## Fourth official-source case — Lusitano FC VRSA vs GD Lagoa

The public evidence packet now includes sample event `17596855`:

- Provider row: Lusitano FC VRSA vs GD Lagoa; A.F. Algarve Taça Distrital; `2026-11-21T15:00:00Z`; status `notstarted`.
- Official updated match list (18-Nov): https://afalgarve.pt/wp-content/uploads/2026/10/Jogos-20-26-nov-3.pdf
- Official referee appointments: https://afalgarve.pt/wp-content/uploads/2026/11/nom-19.pdf
- Earlier official programme (3-Nov): https://afalgarve.pt/wp-content/uploads/2026/11/CO-47.pdf

The 18-Nov updated match list and referee appointments both identify fixture 100.02.005.0 as Lusitano FC vs GD Lagoa at 15:00 on 21 November. The earlier 3-Nov programme lists the same fixture code and pairing on 22 November at 15:00; the later 18-Nov schedule supersedes that date. Vila Real de Santo António is on mainland Portugal time (UTC+00:00), so the updated 15:00 kickoff equals 15:00 UTC.

Field outcomes: home `alias_only`; away `match`; competition `alias_only`; country `match`; kickoff UTC `match`; status `match` with `scheduled` adjudication. The old 22-Nov entry is preserved as schedule history and linked to the updated 21-Nov event using the identical official fixture code. AF Algarve's upstream independence remains unknown.

 
## Sixth official-source case — Paio Pires FC U16 vs Charneca U16

The public evidence packet now includes sample event `17558211`:

- Provider row: Paio Pires FC U16 vs Charneca U16; U16 AFS Divisão Elite Setúbal; `2026-11-21T15:00:00Z`; provider status `canceled`.
- Official AF Setúbal season schedule: https://afsetubal.fpf.pt/DesktopModules/AssociationsDocuments/DownloadFiles.ashx?IdDoc=190751
- Official AF Setúbal withdrawal notice: https://afsetubal.fpf.pt/DesktopModules/InstitutionalDocuments/DownloadFiles.ashx?IdDoc=195061

The season schedule lists fixture 125.00.062.0 for 21 November at 15:00. The later AFS Nota Informativa n.º 091, dated 12 November, states that Paio Pires FC withdrew from Campeonato Elite Sub-16 for 2026/27. The withdrawal notice predates the provider snapshot on 20 November and supports the provider's `canceled` status. The older fixture listing is retained as the original schedule, not treated as proof that the match was played.

Field outcomes: home `alias_only`; away `alias_only`; competition `alias_only`; country `match`; kickoff UTC `match`; status `match` with `cancelled` adjudication. The withdrawal notice is competition-level rather than a fixture-specific cancellation notice, so its event context remains `not_assessed`. AF Setúbal's upstream independence remains unknown.

 
## Seventh official-source case — Botafogo U20 vs Vasco da Gama U20

The public evidence packet now includes sample event `17562262`:

- Provider row: Botafogo U20 vs Vasco da Gama U20; U20 Carioca, Série A, Playoffs; `2026-11-21T18:00:00Z`; status `notstarted`.
- Official FFERJ match centre: https://www.fferj.com.br/partidas/6537
- Official FFERJ match report: https://www.fferj.com.br/noticias/meninos-da-colina-saem-na-frente-na-decisao-do-carioca-sub-20

FFERJ records S.A.F Botafogo 0–1 Vasco da Gama S.A.F on 21 November 2026 at 15:00 at Nilton Santos, and identifies the competition as Estadual, Série A, Sub-20. Rio de Janeiro was on BRT (UTC−03:00), converting 15:00 local to 18:00 UTC, exactly matching the provider timestamp. The provider snapshot preceded kickoff, so `notstarted` was appropriate at snapshot time.

Field outcomes: home `alias_only`; away `alias_only`; competition `alias_only`; country `match`; kickoff UTC `match`; status `match` with `scheduled` adjudication. The match centre and news report are from the same FFERJ publisher family, which remains unknown for upstream independence.
