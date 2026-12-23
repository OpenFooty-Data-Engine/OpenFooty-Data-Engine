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


CREATE TABLE openfooty.evidence_observation_fetch_attestations (
    observation_id UUID PRIMARY KEY REFERENCES openfooty.ingestion_item_observations(observation_id),
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id),
    requested_url TEXT NOT NULL,
    final_url TEXT NOT NULL,
    http_status SMALLINT NOT NULL CHECK (http_status=200),
    content_type TEXT NOT NULL,
    raw_response TEXT NOT NULL CHECK (length(raw_response) BETWEEN 20 AND 1000000),
    response_text TEXT NOT NULL,
    raw_response_sha256 CHAR(64) NOT NULL CHECK (raw_response_sha256 ~ '^[0-9a-f]{64}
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

DO $observation_attestation_patch$
DECLARE
    v_definition TEXT;
    v_anchor TEXT := $observation_attestation_anchor$    INSERT INTO openfooty.evidence_fetch_attestations(
        evidence_id,requested_url,final_url,http_status,content_type,raw_response,response_text,
        raw_response_sha256,matched_quote,attested_numeric_value,fetcher_version
    )
    VALUES(v_observation.evidence_id,v_observation.source_url,p_final_url,p_http_status,
           p_content_type,p_raw_response,v_response_normalized,v_response_hash,v_quote,v_value,p_fetcher_version)
    ON CONFLICT(evidence_id) DO NOTHING;

    SELECT * INTO v_existing FROM openfooty.evidence_fetch_attestations
     WHERE evidence_id=v_observation.evidence_id;
    IF v_existing.raw_response_sha256 IS DISTINCT FROM v_response_hash
       OR v_existing.requested_url IS DISTINCT FROM v_observation.source_url
       OR v_existing.final_url IS DISTINCT FROM p_final_url THEN
        RAISE EXCEPTION 'evidence already has a different source fetch attestation';
    END IF;

$observation_attestation_anchor$;
    v_replacement TEXT := $observation_attestation_replacement$
    INSERT INTO openfooty.evidence_observation_fetch_attestations(
        observation_id,evidence_id,requested_url,final_url,http_status,content_type,raw_response,response_text,
        raw_response_sha256,matched_quote,attested_numeric_value,fetcher_version
    )
    VALUES(v_observation.observation_id,v_observation.evidence_id,v_observation.source_url,p_final_url,p_http_status,
           p_content_type,p_raw_response,v_response_normalized,v_response_hash,v_quote,v_value,p_fetcher_version)
    ON CONFLICT(observation_id) DO NOTHING;

    SELECT * INTO v_existing FROM openfooty.evidence_observation_fetch_attestations
     WHERE observation_id=v_observation.observation_id;
    IF v_existing.evidence_id IS DISTINCT FROM v_observation.evidence_id
       OR v_existing.raw_response_sha256 IS DISTINCT FROM v_response_hash
       OR v_existing.requested_url IS DISTINCT FROM v_observation.source_url
       OR v_existing.final_url IS DISTINCT FROM p_final_url
       OR v_existing.attested_numeric_value IS DISTINCT FROM v_value THEN
        RAISE EXCEPTION 'observation already has a different source fetch attestation';
    END IF;

$observation_attestation_replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)'::regprocedure
    ) INTO v_definition;
    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate evidence-level attestation write block';
    END IF;
    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$observation_attestation_patch$;

DO $candidate_verifier_patch$
DECLARE
    v_definition TEXT;
    v_select_anchor TEXT := $candidate_select_anchor$        SELECT l.evidence_id,l.source_id,l.natural_key,e.structured_claim,e.content_sha256,e.classification,
               COALESCE(e.observed_at,e.retrieved_at) AS evidence_time,
               c.content_sha256 AS capture_sha256,c.raw_content,
               a.raw_response,a.response_text,a.raw_response_sha256,a.requested_url,a.final_url,
               a.matched_quote,a.attested_numeric_value
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
          LEFT JOIN openfooty.evidence_content_captures c ON c.evidence_id=e.evidence_id
          LEFT JOIN openfooty.evidence_fetch_attestations a ON a.evidence_id=e.evidence_id
         WHERE l.candidate_group_id=p_candidate_group_id
         ORDER BY l.evidence_id$candidate_select_anchor$;
    v_select_replacement TEXT := $candidate_select_replacement$        SELECT l.observation_id,l.evidence_id,l.source_id,l.natural_key,e.structured_claim,e.content_sha256,e.classification,
               COALESCE(e.observed_at,e.retrieved_at) AS evidence_time,
               c.content_sha256 AS capture_sha256,c.raw_content,
               a.raw_response,a.response_text,a.raw_response_sha256,a.requested_url,a.final_url,
               a.matched_quote,a.attested_numeric_value
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
          LEFT JOIN openfooty.evidence_content_captures c ON c.evidence_id=e.evidence_id
          LEFT JOIN openfooty.evidence_observation_fetch_attestations a ON a.observation_id=l.observation_id
         WHERE l.candidate_group_id=p_candidate_group_id
         ORDER BY l.observation_id$candidate_select_replacement$;
    v_claim_anchor TEXT := $candidate_claim_anchor$        IF v_link.structured_claim->>'numeric_value' IS DISTINCT FROM v_group.normalized_numeric_value::text THEN
            v_reason := 'EVIDENCE_CLAIM_DOES_NOT_MATCH_CANDIDATE';
            EXIT;
        END IF;$candidate_claim_anchor$;
    v_claim_replacement TEXT := $candidate_claim_replacement$        v_claimed_value := CASE
            WHEN v_link.structured_claim->>'home_team_key'=v_link.natural_key->>'team_key'
                 AND COALESCE(v_link.structured_claim->>'home_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
       OR position('.*?</script>' IN v_definition)>0
       OR position('evidence_observation_fetch_attestations' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 attestation function postflight failed';
    END IF;

    SELECT pg_get_functiondef(
        'openfooty.verify_team_statistic_candidate_group(uuid)'::regprocedure
    ) INTO v_definition;
    IF position('evidence_observation_fetch_attestations' IN v_definition)=0
       OR position('v_claimed_value' IN v_definition)=0
       OR position('l.observation_id' IN v_definition)=0 THEN
        RAISE EXCEPTION 'Migration 040 candidate verifier postflight failed';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('040','Support side-specific team statistic values in source-fetch attestations');

COMMIT;
),
    matched_quote TEXT NOT NULL CHECK (length(matched_quote) BETWEEN 20 AND 4000),
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX evidence_observation_fetch_attestations_evidence_idx
    ON openfooty.evidence_observation_fetch_attestations(evidence_id);

INSERT INTO openfooty.evidence_observation_fetch_attestations(
    observation_id,evidence_id,requested_url,final_url,http_status,content_type,
    raw_response,response_text,raw_response_sha256,matched_quote,
    attested_numeric_value,fetcher_version,fetched_at
)
SELECT o.observation_id,a.evidence_id,a.requested_url,a.final_url,a.http_status,a.content_type,
       a.raw_response,a.response_text,a.raw_response_sha256,a.matched_quote,
       a.attested_numeric_value,a.fetcher_version,a.fetched_at
  FROM openfooty.evidence_fetch_attestations a
  JOIN openfooty.ingestion_item_observations o ON o.evidence_id=a.evidence_id
 WHERE COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

   AND (o.candidate_payload->>'numeric_value')::numeric=a.attested_numeric_value
ON CONFLICT(observation_id) DO NOTHING;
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

                THEN (v_link.structured_claim->>'home_value')::numeric
            WHEN v_link.structured_claim->>'away_team_key'=v_link.natural_key->>'team_key'
                 AND COALESCE(v_link.structured_claim->>'away_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
),
    matched_quote TEXT NOT NULL CHECK (length(matched_quote) BETWEEN 20 AND 4000),
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX evidence_observation_fetch_attestations_evidence_idx
    ON openfooty.evidence_observation_fetch_attestations(evidence_id);

INSERT INTO openfooty.evidence_observation_fetch_attestations(
    observation_id,evidence_id,requested_url,final_url,http_status,content_type,
    raw_response,response_text,raw_response_sha256,matched_quote,
    attested_numeric_value,fetcher_version,fetched_at
)
SELECT o.observation_id,a.evidence_id,a.requested_url,a.final_url,a.http_status,a.content_type,
       a.raw_response,a.response_text,a.raw_response_sha256,a.matched_quote,
       a.attested_numeric_value,a.fetcher_version,a.fetched_at
  FROM openfooty.evidence_fetch_attestations a
  JOIN openfooty.ingestion_item_observations o ON o.evidence_id=a.evidence_id
 WHERE COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

   AND (o.candidate_payload->>'numeric_value')::numeric=a.attested_numeric_value
ON CONFLICT(observation_id) DO NOTHING;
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

                THEN (v_link.structured_claim->>'away_value')::numeric
            WHEN COALESCE(v_link.structured_claim->>'team_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
),
    matched_quote TEXT NOT NULL CHECK (length(matched_quote) BETWEEN 20 AND 4000),
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX evidence_observation_fetch_attestations_evidence_idx
    ON openfooty.evidence_observation_fetch_attestations(evidence_id);

INSERT INTO openfooty.evidence_observation_fetch_attestations(
    observation_id,evidence_id,requested_url,final_url,http_status,content_type,
    raw_response,response_text,raw_response_sha256,matched_quote,
    attested_numeric_value,fetcher_version,fetched_at
)
SELECT o.observation_id,a.evidence_id,a.requested_url,a.final_url,a.http_status,a.content_type,
       a.raw_response,a.response_text,a.raw_response_sha256,a.matched_quote,
       a.attested_numeric_value,a.fetcher_version,a.fetched_at
  FROM openfooty.evidence_fetch_attestations a
  JOIN openfooty.ingestion_item_observations o ON o.evidence_id=a.evidence_id
 WHERE COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

   AND (o.candidate_payload->>'numeric_value')::numeric=a.attested_numeric_value
ON CONFLICT(observation_id) DO NOTHING;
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

                THEN (v_link.structured_claim->>'team_value')::numeric
            WHEN COALESCE(v_link.structured_claim->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
),
    matched_quote TEXT NOT NULL CHECK (length(matched_quote) BETWEEN 20 AND 4000),
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX evidence_observation_fetch_attestations_evidence_idx
    ON openfooty.evidence_observation_fetch_attestations(evidence_id);

INSERT INTO openfooty.evidence_observation_fetch_attestations(
    observation_id,evidence_id,requested_url,final_url,http_status,content_type,
    raw_response,response_text,raw_response_sha256,matched_quote,
    attested_numeric_value,fetcher_version,fetched_at
)
SELECT o.observation_id,a.evidence_id,a.requested_url,a.final_url,a.http_status,a.content_type,
       a.raw_response,a.response_text,a.raw_response_sha256,a.matched_quote,
       a.attested_numeric_value,a.fetcher_version,a.fetched_at
  FROM openfooty.evidence_fetch_attestations a
  JOIN openfooty.ingestion_item_observations o ON o.evidence_id=a.evidence_id
 WHERE COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

   AND (o.candidate_payload->>'numeric_value')::numeric=a.attested_numeric_value
ON CONFLICT(observation_id) DO NOTHING;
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

                THEN (v_link.structured_claim->>'numeric_value')::numeric
            ELSE NULL
        END;
        IF v_claimed_value IS DISTINCT FROM v_group.normalized_numeric_value THEN
            v_reason := 'EVIDENCE_CLAIM_DOES_NOT_MATCH_CANDIDATE';
            EXIT;
        END IF;$candidate_claim_replacement$;
BEGIN
    SELECT pg_get_functiondef(
        'openfooty.verify_team_statistic_candidate_group(uuid)'::regprocedure
    ) INTO v_definition;
    IF position(v_select_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate candidate verifier evidence query';
    END IF;
    IF position(v_claim_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate candidate verifier claim check';
    END IF;
    v_definition := replace(v_definition,v_select_anchor,v_select_replacement);
    v_definition := replace(v_definition,v_claim_anchor,v_claim_replacement);
    IF position('    v_claimed_value NUMERIC;' IN v_definition)=0 THEN
        IF position('    v_count INTEGER := 0;' IN v_definition)=0 THEN
            RAISE EXCEPTION 'Could not locate candidate verifier variable declaration';
        END IF;
        v_definition := replace(v_definition,'    v_count INTEGER := 0;','    v_count INTEGER := 0;' || chr(10) || '    v_claimed_value NUMERIC;');
    END IF;
    EXECUTE v_definition;
END
$candidate_verifier_patch$;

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
),
    matched_quote TEXT NOT NULL CHECK (length(matched_quote) BETWEEN 20 AND 4000),
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX evidence_observation_fetch_attestations_evidence_idx
    ON openfooty.evidence_observation_fetch_attestations(evidence_id);

INSERT INTO openfooty.evidence_observation_fetch_attestations(
    observation_id,evidence_id,requested_url,final_url,http_status,content_type,
    raw_response,response_text,raw_response_sha256,matched_quote,
    attested_numeric_value,fetcher_version,fetched_at
)
SELECT o.observation_id,a.evidence_id,a.requested_url,a.final_url,a.http_status,a.content_type,
       a.raw_response,a.response_text,a.raw_response_sha256,a.matched_quote,
       a.attested_numeric_value,a.fetcher_version,a.fetched_at
  FROM openfooty.evidence_fetch_attestations a
  JOIN openfooty.ingestion_item_observations o ON o.evidence_id=a.evidence_id
 WHERE COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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

   AND (o.candidate_payload->>'numeric_value')::numeric=a.attested_numeric_value
ON CONFLICT(observation_id) DO NOTHING;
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
    END;

    IF v_claimed_value IS DISTINCT FROM v_value
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;
$replacement$;

    v_html_anchor TEXT := $html_anchor$    IF lower(p_content_type) LIKE 'text/html%' THEN
        v_response_normalized := regexp_replace(p_raw_response,'<script[^>]*>.*?</script>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<style[^>]*>.*?</style>',' ','gis');
        v_response_normalized := regexp_replace(v_response_normalized,'<!--.*?-->',' ','gs');
        v_response_normalized := regexp_replace(v_response_normalized,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;','"');
        v_response_normalized := replace(v_response_normalized,'&#39;', '''');
        v_response_normalized := replace(v_response_normalized,'&apos;', '''');
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
    ELSE
        v_response_normalized := p_raw_response;
    END IF;$html_anchor$;
    v_html_replacement TEXT := $html_replacement$
    IF lower(p_content_type) LIKE 'text/html%' THEN
        -- The Worker checks the quote against visible text. SQL strips markup
        -- deterministically and decodes the common entities without a greedy
        -- cross-script regular expression.
        v_response_normalized := regexp_replace(p_raw_response,'<[^>]+>',' ','g');
        v_response_normalized := replace(v_response_normalized,'&nbsp;',' ');
        v_response_normalized := replace(v_response_normalized,'&amp;','&');
        v_response_normalized := replace(v_response_normalized,'&quot;',chr(34));
        v_response_normalized := replace(v_response_normalized,'&#39;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&apos;',chr(39));
        v_response_normalized := replace(v_response_normalized,'&lt;','<');
        v_response_normalized := replace(v_response_normalized,'&gt;','>');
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
