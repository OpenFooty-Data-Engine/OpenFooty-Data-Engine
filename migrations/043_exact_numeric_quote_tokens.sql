-- OpenFooty migration 043: require whole numeric tokens in source quotes.
--
-- Substring checks such as position('1' in '10 shots') can attest a value
-- that the source never reported. This migration centralizes numeric-token
-- matching in PostgreSQL so the queue filter and immutable attestation agree.
-- It also aligns HTML entity normalization and the 24-hour retry ceiling.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='042') THEN
        RAISE EXCEPTION 'Migration 043 requires migration 042 to be applied first';
    END IF;
    IF EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='043') THEN
        RAISE EXCEPTION 'Migration 043 is already recorded';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_evidence_verifier') THEN
        RAISE EXCEPTION 'Expected least-privilege evidence verifier role is missing';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker') THEN
        RAISE EXCEPTION 'Expected Cloudflare ingestion login is missing';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_proc p
         WHERE p.oid='openfooty.stage_ai_ingestion_batch(uuid,jsonb)'::regprocedure
           AND p.prosecdef
           AND pg_get_userbyid(p.proowner)='openfooty_owner'
    ) THEN
        RAISE EXCEPTION 'Staging function must remain SECURITY DEFINER and owned by openfooty_owner before table grants are revoked';
    END IF;
END
$preflight$;

CREATE FUNCTION openfooty.quote_contains_numeric_token(p_quote text, p_value numeric)
RETURNS boolean
LANGUAGE sql
IMMUTABLE
STRICT
PARALLEL SAFE
SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
    SELECT EXISTS (
        SELECT 1
          FROM regexp_matches(
              p_quote,
              '(^|[^[:alnum:]_])([+-]?[0-9]+(,[0-9]{3})*([.][0-9]+)?)([^[:alnum:]_]|$)',
              'g'
          ) AS matched
         WHERE replace(matched[2], ',', '')::numeric = p_value
    );
$function$;

REVOKE ALL ON FUNCTION openfooty.quote_contains_numeric_token(text,numeric) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.quote_contains_numeric_token(text,numeric)
    TO openfooty_evidence_verifier;

CREATE FUNCTION openfooty.decode_html_numeric_entities(p_text text)
RETURNS text
LANGUAGE plpgsql
IMMUTABLE
STRICT
PARALLEL SAFE
SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
    v_result text := p_text;
    v_match text[];
    v_codepoint numeric;
    v_hex text;
    v_index integer;
    v_digit integer;
    v_character text;
BEGIN
    FOR v_match IN
        SELECT regexp_matches(p_text, '&#([0-9]{1,10});|&#x([0-9a-f]{1,8});', 'gi')
    LOOP
        IF v_match[1] IS NOT NULL THEN
            v_codepoint := v_match[1]::numeric;
        ELSE
            v_hex := lower(v_match[2]);
            v_codepoint := 0;
            FOR v_index IN 1..length(v_hex) LOOP
                v_digit := strpos('0123456789abcdef', substr(v_hex,v_index,1))-1;
                v_codepoint := v_codepoint*16+v_digit;
            END LOOP;
        END IF;

        IF v_codepoint = 160 THEN
            -- Match the Worker's explicit &#160; -> ordinary-space handling.
            v_character := ' ';
        ELSIF v_codepoint BETWEEN 1 AND 1114111
              AND NOT (v_codepoint BETWEEN 55296 AND 57343) THEN
            v_character := chr(v_codepoint::integer);
        ELSE
            v_character := ' ';
        END IF;

        IF v_match[1] IS NOT NULL THEN
            v_result := replace(v_result, '&#'||v_match[1]||';', v_character);
        ELSE
            v_result := replace(v_result, '&#x'||v_match[2]||';', v_character);
            v_result := replace(v_result, '&#X'||v_match[2]||';', v_character);
        END IF;
    END LOOP;

    RETURN v_result;
END
$function$;

REVOKE ALL ON FUNCTION openfooty.decode_html_numeric_entities(text) FROM PUBLIC;

DO $attestation_patch$
DECLARE
    v_definition text;
    v_anchor text := $anchor$position(v_value::text in v_quote)=0$anchor$;
    v_replacement text := $replacement$NOT openfooty.quote_contains_numeric_token(v_quote,v_value)$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the old substring-only quote check';
    END IF;

    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$attestation_patch$;

DO $paired_team_claim_patch$
DECLARE
    v_definition text;
    v_anchor text := $anchor$v_claimed_value := CASE
        WHEN v_observation.structured_claim->>'home_team_key' = v_observation.natural_key->>'team_key'
             AND COALESCE(v_observation.structured_claim->>'home_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'home_value')::numeric
        WHEN v_observation.structured_claim->>'away_team_key' = v_observation.natural_key->>'team_key'
             AND COALESCE(v_observation.structured_claim->>'away_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'away_value')::numeric
        WHEN COALESCE(v_observation.structured_claim->>'team_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'team_value')::numeric
        WHEN COALESCE(v_observation.structured_claim->>'numeric_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'numeric_value')::numeric
        ELSE NULL
    END;$anchor$;
    v_replacement text := $replacement$v_claimed_value := CASE
        WHEN v_observation.structured_claim->>'home_team_key' IS NOT NULL
          OR v_observation.structured_claim->>'away_team_key' IS NOT NULL
          OR v_observation.structured_claim->>'home_value' IS NOT NULL
          OR v_observation.structured_claim->>'away_value' IS NOT NULL
        THEN CASE
            WHEN v_observation.structured_claim->>'home_team_key' = v_observation.natural_key->>'team_key'
                 AND COALESCE(v_observation.structured_claim->>'home_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
                THEN (v_observation.structured_claim->>'home_value')::numeric
            WHEN v_observation.structured_claim->>'away_team_key' = v_observation.natural_key->>'team_key'
                 AND COALESCE(v_observation.structured_claim->>'away_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
                THEN (v_observation.structured_claim->>'away_value')::numeric
            ELSE NULL
        END
        WHEN COALESCE(v_observation.structured_claim->>'team_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'team_value')::numeric
        WHEN COALESCE(v_observation.structured_claim->>'numeric_value','') ~ '^-?[0-9]+(\.[0-9]+)?$'
            THEN (v_observation.structured_claim->>'numeric_value')::numeric
        ELSE NULL
    END;$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the legacy paired-team claim fallback';
    END IF;

    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$paired_team_claim_patch$;

DO $html_entity_normalization_patch$
DECLARE
    v_definition text;
    v_anchor text := $anchor$v_response_normalized := replace(v_response_normalized,'&gt;','>');$anchor$;
    v_replacement text := $replacement$v_response_normalized := replace(v_response_normalized,'&gt;','>');
        v_response_normalized := openfooty.decode_html_numeric_entities(v_response_normalized);$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the HTML entity normalization anchor';
    END IF;

    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$html_entity_normalization_patch$;

DO $retry_backoff_patch$
DECLARE
    v_definition text;
    v_anchor text := $anchor$LEAST(current_retry.attempts,6)$anchor$;
    v_replacement text := $replacement$LEAST(current_retry.attempts,7)$replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.record_source_fetch_failure(uuid,text)'::regprocedure
    ) INTO v_definition;

    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the retry backoff exponent cap';
    END IF;

    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$retry_backoff_patch$;

DO $postflight$
DECLARE
    v_definition text;
BEGIN
    IF openfooty.quote_contains_numeric_token('The team recorded 10 shots',1) THEN
        RAISE EXCEPTION 'Numeric-token check incorrectly accepted 1 inside 10';
    END IF;
    IF NOT openfooty.quote_contains_numeric_token('The team recorded 10 shots',10) THEN
        RAISE EXCEPTION 'Numeric-token check rejected exact integer token';
    END IF;
    IF openfooty.quote_contains_numeric_token('The team recorded 1.5 shots',1) THEN
        RAISE EXCEPTION 'Numeric-token check incorrectly accepted 1 inside 1.5';
    END IF;
    IF NOT openfooty.quote_contains_numeric_token('The team recorded 1.5 shots',1.5) THEN
        RAISE EXCEPTION 'Numeric-token check rejected exact decimal token';
    END IF;
    IF NOT openfooty.quote_contains_numeric_token('The team recorded 1,234 shots',1234) THEN
        RAISE EXCEPTION 'Numeric-token check rejected grouped integer token';
    END IF;

    IF openfooty.decode_html_numeric_entities('Home &#49;') <> 'Home 1' THEN
        RAISE EXCEPTION 'Decimal HTML numeric entity decoding failed';
    END IF;
    IF openfooty.decode_html_numeric_entities('Home &#x31;') <> 'Home 1' THEN
        RAISE EXCEPTION 'Hexadecimal HTML numeric entity decoding failed';
    END IF;
    IF openfooty.decode_html_numeric_entities('Home&#160;team') <> 'Home team' THEN
        RAISE EXCEPTION 'Non-breaking-space HTML entity decoding failed';
    END IF;

    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;
    IF position('quote_contains_numeric_token' IN v_definition)=0
       OR position('decode_html_numeric_entities' IN v_definition)=0
       OR position('position(v_value::text in v_quote)' IN v_definition)>0
       OR position($guard$home_team_key' IS NOT NULL$guard$ IN v_definition)=0 THEN
        RAISE EXCEPTION 'Attestation function does not use the hardened quote and team-side checks';
    END IF;

    SELECT pg_get_functiondef(
        'openfooty.record_source_fetch_failure(uuid,text)'::regprocedure
    ) INTO v_definition;
    IF position('LEAST(current_retry.attempts,7)' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Retry backoff 24-hour ceiling was not applied';
    END IF;

END
$postflight$;

-- The Worker invokes only this SECURITY DEFINER staging function. Direct
-- reads of canonical, evidence and prediction tables are not required.
REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA openfooty FROM openfooty_cloudflare_worker;
REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA openfooty FROM openfooty_cloudflare_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE openfooty_owner IN SCHEMA openfooty
    REVOKE ALL ON TABLES FROM openfooty_cloudflare_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE openfooty_owner IN SCHEMA openfooty
    REVOKE ALL ON SEQUENCES FROM openfooty_cloudflare_worker;

DO $privilege_postflight$
BEGIN
    IF NOT has_schema_privilege('openfooty_cloudflare_worker','openfooty','USAGE')
       OR has_schema_privilege('openfooty_cloudflare_worker','openfooty','CREATE')
       OR NOT has_function_privilege('openfooty_cloudflare_worker',
          'openfooty.stage_ai_ingestion_batch(uuid,jsonb)','EXECUTE') THEN
        RAISE EXCEPTION 'Cloudflare ingestion role has an invalid schema or staging capability';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_proc p
        JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname='openfooty' AND p.prosecdef
          AND p.oid <> 'openfooty.stage_ai_ingestion_batch(uuid,jsonb)'::regprocedure
          AND has_function_privilege('openfooty_cloudflare_worker',p.oid,'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'Cloudflare ingestion role can execute an unexpected SECURITY DEFINER function';
    END IF;
    IF has_function_privilege('openfooty_cloudflare_worker',
          'openfooty.promote_ingestion_batch(uuid)','EXECUTE')
       OR has_function_privilege('openfooty_cloudflare_worker',
          'openfooty.promote_verified_ingestion_batch(uuid)','EXECUTE')
       OR has_function_privilege('openfooty_cloudflare_worker',
          'openfooty.promote_verified_team_statistic_candidate_group(uuid)','EXECUTE') THEN
        RAISE EXCEPTION 'Cloudflare ingestion role must remain staging-only';
    END IF;
    IF EXISTS (
        SELECT 1
          FROM pg_class c
          JOIN pg_namespace n ON n.oid=c.relnamespace
         WHERE n.nspname='openfooty'
           AND c.relkind IN ('r','p','v','m','f')
           AND (
                has_table_privilege('openfooty_cloudflare_worker',c.oid,'SELECT')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'INSERT')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'UPDATE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'DELETE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'TRUNCATE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'REFERENCES')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'TRIGGER')
           )
    ) THEN
        RAISE EXCEPTION 'Cloudflare ingestion role still has effective direct table read access';
    END IF;
    IF EXISTS (
        SELECT 1
          FROM pg_class c
          JOIN pg_namespace n ON n.oid=c.relnamespace
         WHERE n.nspname='openfooty' AND c.relkind='S'
           AND (has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'USAGE')
             OR has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'SELECT')
             OR has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'UPDATE'))
    ) THEN
        RAISE EXCEPTION 'Cloudflare ingestion role still has effective sequence privileges';
    END IF;
    IF EXISTS (
        SELECT 1
          FROM pg_default_acl d
          CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
         WHERE acl.grantee='openfooty_cloudflare_worker'::regrole
    ) THEN
        RAISE EXCEPTION 'Cloudflare ingestion role still has default privileges on future objects';
    END IF;
END
$privilege_postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('043','Evidence quote and team binding, HTML normalization, function-only Cloudflare access and fair retries');

COMMIT;
