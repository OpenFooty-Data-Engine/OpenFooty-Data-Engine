-- OpenFooty migration 042: accept concise, exact tabular evidence quotes.
--
-- A source table row can be a complete, unambiguous quote even when it is
-- shorter than 20 characters (for example: "1 Yellow cards 1"). The quote
-- must still be present verbatim in the fetched response, contain the
-- candidate value, and pass side-specific team/value verification.
-- Raw response minimum size remains unchanged.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='041') THEN
        RAISE EXCEPTION 'Migration 042 requires migration 041 to be applied first';
    END IF;
    IF EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='042') THEN
        RAISE EXCEPTION 'Migration 042 is already recorded';
    END IF;
    IF to_regprocedure('openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)') IS NULL THEN
        RAISE EXCEPTION 'Expected source-fetch attestation function is missing';
    END IF;
END
$preflight$;

ALTER TABLE openfooty.evidence_observation_fetch_attestations
    DROP CONSTRAINT evidence_observation_fetch_attestations_matched_quote_check;

ALTER TABLE openfooty.evidence_observation_fetch_attestations
    ADD CONSTRAINT evidence_observation_fetch_attestations_matched_quote_check
    CHECK (length(matched_quote) BETWEEN 12 AND 4000);

DO $attestation_patch$
DECLARE
    v_definition TEXT;
    v_anchor TEXT := $anchor$length(COALESCE(v_quote,''))<20 OR length(v_quote)>4000$anchor$;
    v_replacement TEXT := $replacement$length(COALESCE(v_quote,''))<12 OR length(v_quote)>4000$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate expected 20-character quote minimum';
    END IF;

    v_definition := replace(v_definition,v_anchor,v_replacement);
    v_definition := replace(v_definition,
        'source quote of 20-4000 characters',
        'source quote of 12-4000 characters');
    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
    v_constraint TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    SELECT pg_get_constraintdef(oid) INTO v_constraint
      FROM pg_constraint
     WHERE conrelid='openfooty.evidence_observation_fetch_attestations'::regclass
       AND conname='evidence_observation_fetch_attestations_matched_quote_check';

    IF position('))<12' IN v_definition)=0
       OR position('>= 12' IN v_constraint)=0 OR position('<= 4000' IN v_constraint)=0
       OR position('length(p_raw_response)<20' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 042 postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('042','Allow concise exact tabular quotes for observation-scoped evidence attestation');

COMMIT;
