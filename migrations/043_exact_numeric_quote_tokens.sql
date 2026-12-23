-- OpenFooty migration 043: require whole numeric tokens in source quotes.
--
-- Substring checks such as position('1' in '10 shots') can attest a value
-- that the source never reported. This migration centralizes numeric-token
-- matching in PostgreSQL so the queue filter and immutable attestation agree.
-- It also aligns the retry backoff ceiling with the documented 24-hour maximum.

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

    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;
    IF position('quote_contains_numeric_token' IN v_definition)=0
       OR position('position(v_value::text in v_quote)' IN v_definition)>0 THEN
        RAISE EXCEPTION 'Attestation function still uses substring-only numeric validation';
    END IF;

    SELECT pg_get_functiondef(
        'openfooty.record_source_fetch_failure(uuid,text)'::regprocedure
    ) INTO v_definition;
    IF position('LEAST(current_retry.attempts,7)' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Retry backoff 24-hour ceiling was not applied';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('043','Require exact numeric tokens in source quotes and align retry backoff ceiling');

COMMIT;
