# DataSportsAPI Liverpool pre-match availability comparison — 28 November 2026

## Decision

**One pre-kickoff team sample is officially corroborated at the positive-injury-record level.** This does not qualify the provider's complete availability feed, establish the status of players without injury objects, or authorize an availability impact score.

## Fixture and retained artifact

- Competition: Premier League
- Team: Liverpool FC
- Provider team ID: `57363`
- Fixture: Everton v Liverpool
- Provider event ID: `235408`
- Kickoff: `2026-11-29T12:00:00Z`
- Raw squad file: `raw/squad_Premier League_57363.raw`
- Raw response SHA-256: `739590d666e3c0d190c84b676accd2cd39909e8c397b2168949f02c227bf2d15`
- Raw response retrieved: `2026-11-28T04:58:32.934948Z`
- Time from retrieval to kickoff: 31 hours, 1 minute, 27 seconds
- Workflow run: [46109721054](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054)
- Artifact ID: `15248712565`
- Archive SHA-256: `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`

The raw response is strictly pre-kickoff. It contains 31 player records, four listed injury objects and zero suspension entries.

## Player-level comparison

| Player | Retained DataSportsAPI observation | Official Liverpool pre-match evidence | Assessment |
|---|---|---|---|
| Hugo Ekitiké | Achilles tendon injury; `out`; since 14 Apr; updated 11 Sep | Club team news describes the Achilles injury as long-term recovery | Broad status corroborated |
| Cody Gakpo | Muscle injury; `out`; since 22 Nov; updated 28 Nov 04:00:46Z | Manager said he remained sidelined and ruled him out for the Everton fixture | Status corroborated |
| Ryan Gravenberch | Heel injury; `dayToDay`; updated 28 Nov 04:00:46Z | Manager described him as a doubt / likely unavailable, with uncertainty | Broad status corroborated; provider label is not an exact official category |
| Víctor Muñoz | Knock injury; `dayToDay`; updated 28 Nov 04:01:07Z | Club reported no structural knee disruption, but a significant knock; still being assessed and not ruled out | Broad status corroborated |

Official references:
- [Everton v Liverpool: Merseyside derby team news](https://lfcbeta.liverpoolfc.com/news/everton-v-liverpool-merseyside-derby-team-news-112026) — Liverpool FC, 27 November 2026.
- [Pre-Everton injury update: Victor Munoz, Cody Gakpo and Ryan Gravenberch](https://www.liverpoolfc.com/news/pre-everton-injury-update-victor-munoz-cody-gakpo-and-ryan-gravenberch) — Liverpool FC, 27 November 2026.

The official pre-match team news also says no Liverpool players were currently suspended. This corroborates the zero-entry observation for this particular team and date; it does not prove universal completeness of the provider's suspension coverage.

## Controls and limitations

- All four injury records are positive observations; this sample does not validate absence of injury for the other 27 players.
- Provider `expectedReturn` dates are not treated as confirmed return-to-play dates.
- The provider's upstream source lineage is not established by this comparison; agreement with an official club announcement does not prove source independence.
- Status labels are not converted into probabilities, expected minutes, player values or a team-impact score.
- The sample covers one team and one fixture only; it is not representative of all competitions.
- Preserve raw provider observations and source timestamps. No corrections or imputations were made.
- No canonical write, source promotion, feature activation, training, prediction or model-weight change occurred.

**Layer 8 remains partial.** Continue naturally retained snapshots and timestamp-compatible official checks. Keep missing injury objects and empty suspension arrays unknown unless source coverage is independently established.
