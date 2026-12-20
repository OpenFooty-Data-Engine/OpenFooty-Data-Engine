# ANDE venue and kickoff-timezone evidence plan

**Status:** design only. No network request, allowlist change or canonical write is
authorised by this document.

This plan covers the two fixture facts the pinned OpenFootball LaLiga snapshot does
not publish: the actual stadium for a fixture and the IANA timezone for its local
kickoff clock. They are separate evidence tracks and must never be merged.

## Scope

The committed snapshot leaves every LaLiga fixture without a venue and without a
timezone. The current submission records make that explicit:

| Batch | Fixtures | Venue unknown | Timezone unknown | Kickoff unknown |
| --- | ---: | ---: | ---: | ---: |
| `ANDE-ES-LALIGA-2026-27-MD1` | 6 | 6 | 6 | 0 |
| `ANDE-ES-LALIGA-2026-27-MD1B` | 4 | 4 | 4 | 0 |
| `ANDE-ES-LALIGA-2026-27-MD2` | 10 | 10 | 10 | 0 |
| `ANDE-ES-LALIGA-2026-27-MD3` | 10 | 10 | 10 | 0 |
| `ANDE-ES-LALIGA-2026-27-MD4` | 10 | 10 | 10 | 1 |
| `ANDE-ES-LALIGA-2026-27-MD5` | 10 | 10 | 10 | 0 |
| `ANDE-ES-LALIGA-2026-27-MD6` | 10 | 10 | 10 | 1 |
| `ANDE-ES-LALIGA-2026-27-MD7` | 10 | 10 | 10 | 1 |
| **Total** | **70** | **70** | **70** | **3** |

Those blanks are unresolved observations, not zeros and not defaults. The MD6
fixture without a result also has no full-time or half-time score; its result
rows stay blank.

## Track V — venue

Track V establishes the stadium used for a specific fixture and the relationship
between that stadium and the two teams.

Required fields:

- `venue` — the fixture-level stadium assignment;
- `venue_id` and `venue_name` — a stable venue identity, not a free-text alias;
- `team_home_venues` — each team's registered home ground or grounds, with
  `PRIMARY` / `SECONDARY` classification;
- `venue_classification` — `HOME`, `AWAY` or `SECONDARY`, with
  `venue_owner_team_id`;
- `is_neutral_venue` — independent of `SECONDARY`; a secondary ground is not
  automatically neutral and a neutral fixture is not automatically secondary;
- stadium address and WGS84 coordinates, with coordinate precision and datum
  recorded;
- `team_home_venue_conflicts` when two teams claim the same `PRIMARY` ground.

Venue rules:

- A fixture venue is not inferred from the home team's usual stadium.
- `SECONDARY` requires an explicit relationship to the ground, not merely a
  different stadium name.
- A ground shared by two clubs is a conflict for `PRIMARY` ownership until the
  evidence establishes the arrangement.
- Coordinates are supporting location evidence; they do not establish which team
  hosted a fixture.

## Track T — timezone

Track T establishes the IANA zone for a fixture's local kickoff clock. A local
clock alone is never enough.

Required fields:

- `kickoff_timezone` — an IANA zone such as `Europe/Madrid`;
- the supporting quote must carry an explicit UTC offset or an explicit IANA zone;
- a daylight-saving check at the kickoff instant, rejecting ambiguous folds and
  gaps;
- the tz database version used for the check;
- historical offset validation for past fixtures, using the offset that applied
  at the kickoff instant rather than the offset that applies today.

Timezone rules:

- Never infer a zone from a country, competition, club or stadium name.
- Never treat a timezone-less local clock as UTC.
- An offset-only quote can establish the offset for that instant, but not a
  permanent IANA zone unless the source also names the zone.
- A fixture moved across a daylight-saving boundary needs fresh evidence.

## Evidence requirements for both tracks

Every accepted observation must satisfy the existing ANDE evidence contract:

- an allowlisted HTTPS host from `config/completion_evidence_hosts.json`;
- a verbatim quote containing the value, except for identity or enum fields where
  the contract permits a structured identity;
- source id, source name, independence group, publication date and retrieval
  timestamp;
- a second source in a different independence group before any promotion;
- conflicts are reported, not resolved by majority vote;
- an unsupported value stays `UNRESOLVED`;
- venue classification never sets `kickoff_timezone`;
- timezone verification never sets venue fields.

The existing `data_evidence` and observation records remain the only route into
canonical data. A venue or timezone observation cannot be promoted by the AI
provider or by a CSV submission alone.

## Candidate source classes

These are classes to qualify, not pages to fetch in this phase:

| Class | Examples | Intended use | Limit |
| --- | --- | --- | --- |
| Competition official | `www.laliga.com` | Fixture venue and kickoff, already allowlisted | Competition-level authority; check the specific fixture page |
| Club official | `www.realmadrid.com`, `www.fcbarcelona.com` | Registered ground and address, already allowlisted | Club-level authority; other LaLiga clubs need an owner-approved allowlist addition |
| Venue/coordinate reference | `www.wikidata.org`, `query.wikidata.org` | Coordinates and addresses as research cross-checks | Historical-only, lower authority; not sole evidence |
| Independent verification | One club page plus one competition page | Confirm the same venue or zone from different independence groups | Two sources must be genuinely independent |

No source is assumed to publish a field merely because the host is allowlisted.
Each candidate must be qualified for the competition, season, field and page type
before it can supply evidence.

## Delivery and approval gates

1. Inventory fixtures missing venue or timezone and teams without registered
   grounds. The table above is the starting inventory.
2. Qualify candidate sources: what each actually publishes, robots rules, terms
   and request budget. This is a desk review; no page fetch.
3. Design discovery patterns and the evidence schema for each field.
4. Owner review of this design.
5. Only after written owner approval, run a bounded, robots-aware dry run that
   writes evidence reports only.
6. Any canonical change goes through a separate promotion gate.

## Authorization boundary

No network discovery, allowlist edit or canonical-data change is authorised by
this plan. The next action is owner review of the design and the source
qualification criteria. No network call was made to prepare this document.

## References

- `docs/ande/ANDE_BATCH_CONTRACT.md`
- `docs/ande/ANDE_RESEARCH_POLICIES.md`
- `src/openfooty/venue_classification.py`
- `src/openfooty/evidence_discovery.py`
- `config/evidence_sources.json`
- `config/completion_evidence_hosts.json`
