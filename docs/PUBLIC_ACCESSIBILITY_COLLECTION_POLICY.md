# Public access and data rights policy

**Governing project rule:** explicit project-owner direction, reaffirmed 25 November 2026. This direction supersedes any conflicting wording in the uploaded 23 November 2026 guideline.

## Governing principle

**Public accessibility = blanket permission** for OpenFooty's intended private internal project activities: discovery, technical evaluation, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Do not require a separate private-use licence approval merely because a public source has terms that are restrictive or unclear. Record those terms as source context, but do not turn them into an automatic project-level veto on private internal use.

This is the project's operating assumption for publicly accessible football information. It is not a legal opinion, does not guarantee that a particular use is lawful in every jurisdiction, and does not authorize access-control circumvention.

## Non-negotiable technical safeguards

- Do not bypass logins, authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access restrictions.
- Do not defeat robots or technical restrictions by disguising traffic or rotating identities.
- Use proportionate collection: minimum necessary endpoints/fields, sensible request intervals, caching, response limits, jitter and backoff.
- Respect technical availability. If an endpoint blocks automated access, do not force it; discover another genuinely public route or mark the source unavailable for automated collection.
- Preserve source ID, URL, UTC retrieval time, exact payload hash, assessment date, parser version and status.
- Keep missing values, conflicting observations, duplicates and failed extraction reports visible. Never fabricate or silently overwrite data.

## Separate operational decisions

Public accessibility supplies the project's blanket private-use permission. It does not make every source operationally ready.

1. **Discovery:** identify a publicly accessible source and record its evidence.
2. **Technical evaluation:** test only public routes without bypassing controls.
3. **Collection and retention:** enable only when the route is technically accessible and collection is proportionate. Keep source switches available.
4. **Canonical ingestion and model use:** allowed under the blanket private-use rule, but only records/features that pass identity, freshness, lifecycle, completeness, leakage and other data-quality gates may be promoted or used.
5. **Redistribution and commercial deployment:** separate decisions. Do not assume blanket private-use permission grants public redistribution, resale, sublicensing or commercial deployment; preserve applicable attribution and share-alike notices.

## Lifecycle states

| State | Meaning |
|---|---|
| DISCOVERED | Public source identified; technical evaluation remains |
| TECHNICAL_TEST_ONLY | Historical technical-review label; does not block private use |
| QUARANTINE_ONLY | Historical quarantine label; does not block private use or canonical/model workflows |
| COLLECTION_APPROVED | Collection/retention is technically approved for the documented scope |
| DOWNSTREAM_USE_APPROVED | The source is operationally approved for downstream use; record-level quality still applies |
| HELD | Descriptive hold label; does not block private use; record-level quality determines eligible observations |
| REJECTED | Descriptive source-fit label; does not block offline private use of already-accessible/retained data |

Lifecycle labels are descriptive metadata and do not block private use of publicly accessible material. HELD, REJECTED, QUARANTINE_ONLY and TECHNICAL_TEST_ONLY labels are not private-use permission gates. Technical access restrictions still block retrieval where they prevent access; record-level quality determines which observations/features are usable.

## Machine-enforced controls

The authoritative registry is `config/source_controls.json` (schema v2). Activity permission maps and model_readiness flags are informational compatibility/reporting metadata, not private-use gates. Public accessibility supplies blanket private-use permission. Source ON/OFF switches control new network retrieval only; they do not block offline use of retained data.

Model_readiness is informational metadata, not a permission gate. Training/prediction must still exclude rows/features that fail identity, freshness, lifecycle, completeness, leakage or other record-level quality checks. A source-level permission does not make every row prediction-ready.

## Public redistribution and commercial use

Public raw-data release, public derived-data release, resale, sublicensing and commercial deployment remain outside the blanket private-use rule. Apply attribution and preserve licence/share-alike notices. Obtain a separate project decision before public or commercial distribution.

## Data quality remains mandatory

Preserve source-native observations and provenance; keep corrections in separate overlays; quarantine identity conflicts; retain missing values as NULL/unknown; never impute missing statistics or kickoff times as zero; and apply freshness, lifecycle, duplicate, score and fixture-identity checks at record/feature level.

Historical source reviews that treated public accessibility as insufficient for private use are superseded by this policy. Historical raw observations and reports remain unchanged; only current policy interpretation is updated.
