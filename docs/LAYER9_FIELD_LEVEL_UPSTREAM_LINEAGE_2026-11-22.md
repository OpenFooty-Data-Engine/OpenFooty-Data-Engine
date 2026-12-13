# Layer 9 field-level upstream lineage note — 22 November 2026

## Finding

The retained Nantes–Grenoble rescheduling observations came from the official FC Nantes and Grenoble Foot 38 websites. Both club notices explicitly attribute the schedule change to the Ligue de Football Professionnel (LFP). The LFP's own official notice confirms the same decision: the match originally scheduled for Saturday 21 November was moved to Monday 23 November at 20:45.

Evidence:
- [LFP official rescheduling notice](https://www.lfp.fr/article/fc-nantes-grenoble-foot-38-decale-au-lundi-23-novembre-a-20-h-45)
- [FC Nantes club notice](https://www.fcnantes.com/articles/article2809.php?num=49929)
- [Grenoble Foot 38 club notice](https://gf38.fr/fc-nantes-gf38-la-rencontre-reprogrammee-au-lundi-23-novembre-a-20h45/)

The two club pages are separate publishers, but the rescheduling decision is attributed to the same competition organizer. They therefore must not be counted as independent upstream evidence for the kickoff change.

## Data treatment

The public evidence packet records the field-level lineage on the `kickoff_utc` observations from both clubs and the `status` observation from FC Nantes:

- `upstream_family_id`: `lfp-official`
- `upstream_lineage_status`: `documented_shared_upstream`
- `upstream_lineage_basis_url`: the LFP notice above

The original publisher IDs, publisher family IDs, URLs, observations and retrieval timestamps are retained. The shared upstream annotation applies only to the rescheduling/status evidence; it does not reassign the clubs' separate home-team, away-team, competition or venue observations.

The cross-check engine now groups a field's evidence by `upstream_family_id` when that attribution is documented. Otherwise it uses the existing `source_family_id`. This avoids counting multiple downstream reports of one organizer decision as independent corroboration.

## Qualification impact

This is one field-level lineage resolution, not proof that the two clubs are independent sources for other data. It does not promote any source family to `verified_independent`, resolve unrelated identities, authorize canonical ingestion, or enable predictions. The remaining source pairs retain unknown lineage until supported by equivalent evidence.
