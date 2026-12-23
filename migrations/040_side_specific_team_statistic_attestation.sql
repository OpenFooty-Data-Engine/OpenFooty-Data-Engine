-- OpenFooty migration 040: attest side-specific team-statistic claims safely.
--
-- Some valid source captures store home_value and away_value with their
-- corresponding team keys rather than a single numeric_value. The previous
-- attestation function rejected these otherwise verifiable observations.
--
-- This migration changes only the attestation validation function. It does not
-- edit evidence, retry state, candidate groups, canonical statistics, or data.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='039') THEN
        RAISE EXCEPTION 'Migration 040 requires migration 039 to be applied first';
    END IF;
    IF EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='040') THEN
        RAISE EXCEPTION 'Migration 040 is already recorded';
    END IF;
    IF to_regprocedure('openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)') IS NULL THEN
        RAISE EXCEPTION 'Expected source-fetch attestation function is missing';
    END IF;
END
$preflight$;

DO $attestation_patch$
DECLARE
    v_definition TEXT;
    v_select_anchor TEXT := $anchor$
    SELECT o.observation_id,o.perimeter,o.candidate_payload,e.evidence_id,e.source_id,
           e.source_url,e.structured_claim,s.base_url
$anchor$;
    v_select_replacement TEXT := $replacement$
    SELECT o.observation_id,o.perimeter,o.natural_key,o.candidate_payload,e.evidence_id,e.source_id,
           e.source_url,e.structured_claim,s.base_url
$replacement$;
    v_value_anchor TEXT := $anchor$
    IF v_observation.structured_claim->>'numeric_value' IS DISTINCT FROM v_value::text
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$anchor$;
    v_value_replacement TEXT := $replacement$
    -- Claims may be represented as one team value or as a home/away pair.
    -- For paired claims, bind the candidate to its explicit team key; never
    -- accept the other side's value merely because it appears in the quote.
    v_claimed_value := CASE
        WHEN v_observation.structured_claim->>'home_team_key' = v_observation.natural_key->>'team_key'
             AND COALESCE(v_observation.structured_claim->>'home_value','') ~ '^-?[0-9]+(\.[0-9]+)?
        ELSE NULL
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;
$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker has already matched the quote against visible page text.
        -- PostgreSQL's ARE handling of .*? can span script blocks and erase visible content.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;
$html_replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected observation SELECT in attestation function';
    END IF;
    IF position(v_value_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected numeric claim check in attestation function';
    END IF;
    IF position(v_html_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected HTML normalization block in attestation function';
    END IF;

    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_value_anchor,v_value_replacement);
    v_definition := replace(v_definition,v_html_anchor,v_html_replacement);

    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_value NUMERIC;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate the expected numeric variable declaration';
        END IF;
        v_definition := replace(
            v_definition,
            '    v_value NUMERIC;',
            '    v_value NUMERIC;' || chr(10) || '    v_claimed_value NUMERIC;'
        );
    END IF;

    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position('o.natural_key' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('home_team_key' IN v_definition)=0
       OR position('away_team_key' IN v_definition)=0
       OR position('<[^>]+>' IN v_definition)=0
       OR position('.*?</script>' IN v_definition)>0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;

            THEN (v_observation.structured_claim->>'home_value')::numeric
        WHEN v_observation.structured_claim->>'away_team_key' = v_observation.natural_key->>'team_key'
             AND COALESCE(v_observation.structured_claim->>'away_value','') ~ '^-?[0-9]+(\.[0-9]+)?
        ELSE NULL
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected observation SELECT in attestation function';
    END IF;
    IF position(v_value_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected numeric claim check in attestation function';
    END IF;

    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_value_anchor,v_value_replacement);

    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_value NUMERIC;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate the expected numeric variable declaration';
        END IF;
        v_definition := replace(
            v_definition,
            '    v_value NUMERIC;',
            '    v_value NUMERIC;' || chr(10) || '    v_claimed_value NUMERIC;'
        );
    END IF;

    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position('o.natural_key' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('home_team_key' IN v_definition)=0
       OR position('away_team_key' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;

            THEN (v_observation.structured_claim->>'away_value')::numeric
        WHEN COALESCE(v_observation.structured_claim->>'team_value','') ~ '^-?[0-9]+(\.[0-9]+)?
        ELSE NULL
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected observation SELECT in attestation function';
    END IF;
    IF position(v_value_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected numeric claim check in attestation function';
    END IF;

    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_value_anchor,v_value_replacement);

    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_value NUMERIC;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate the expected numeric variable declaration';
        END IF;
        v_definition := replace(
            v_definition,
            '    v_value NUMERIC;',
            '    v_value NUMERIC;' || chr(10) || '    v_claimed_value NUMERIC;'
        );
    END IF;

    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position('o.natural_key' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('home_team_key' IN v_definition)=0
       OR position('away_team_key' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;

            THEN (v_observation.structured_claim->>'team_value')::numeric
        WHEN COALESCE(v_observation.structured_claim->>'numeric_value','') ~ '^-?[0-9]+(\.[0-9]+)?
        ELSE NULL
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected observation SELECT in attestation function';
    END IF;
    IF position(v_value_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected numeric claim check in attestation function';
    END IF;

    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_value_anchor,v_value_replacement);

    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_value NUMERIC;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate the expected numeric variable declaration';
        END IF;
        v_definition := replace(
            v_definition,
            '    v_value NUMERIC;',
            '    v_value NUMERIC;' || chr(10) || '    v_claimed_value NUMERIC;'
        );
    END IF;

    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position('o.natural_key' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('home_team_key' IN v_definition)=0
       OR position('away_team_key' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;

            THEN (v_observation.structured_claim->>'numeric_value')::numeric
        ELSE NULL
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected observation SELECT in attestation function';
    END IF;
    IF position(v_value_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected numeric claim check in attestation function';
    END IF;

    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_value_anchor,v_value_replacement);

    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_value NUMERIC;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate the expected numeric variable declaration';
        END IF;
        v_definition := replace(
            v_definition,
            '    v_value NUMERIC;',
            '    v_value NUMERIC;' || chr(10) || '    v_claimed_value NUMERIC;'
        );
    END IF;

    EXECUTE v_definition;
END
$attestation_patch$;

DO $postflight$
DECLARE
    v_definition TEXT;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position('o.natural_key' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('home_team_key' IN v_definition)=0
       OR position('away_team_key' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;
