-- OpenFooty migration 037: evidence-backed team-statistic candidate verification.
--
-- This migration adds a fail-closed verifier foundation. It deliberately does
-- not promote canonical records or change existing prediction data.
-- Requires migration 036 (idempotent staging) so raw evidence can be retained.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='036') THEN
        RAISE EXCEPTION 'Migration 037 requires migration 036 to be applied first';
    END IF;
END
$preflight$;

CREATE TABLE openfooty.source_authority_scopes (
    authority_scope_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id),
    perimeter TEXT NOT NULL CHECK (perimeter='team_statistic'),
    competition_key TEXT NOT NULL DEFAULT '*',
    season_key TEXT NOT NULL DEFAULT '*',
    metric_key TEXT NOT NULL DEFAULT '*',
    authority_role TEXT NOT NULL CHECK (
        authority_role IN ('official_primary','official_secondary','licensed_provider','independent_secondary')
    ),
    valid_from TIMESTAMPTZ NOT NULL DEFAULT '-infinity',
    valid_to TIMESTAMPTZ,
    approval_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (approval_status IN ('pending','approved','revoked')),
    approved_by TEXT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (valid_to IS NULL OR valid_to > valid_from),
    CHECK (
        (approval_status='approved' AND approved_by IS NOT NULL AND approved_at IS NOT NULL)
        OR approval_status <> 'approved'
    ),
    UNIQUE (source_id,perimeter,competition_key,season_key,metric_key,authority_role,valid_from)
);

CREATE INDEX source_authority_scopes_lookup_idx
ON openfooty.source_authority_scopes
(source_id,perimeter,approval_status,competition_key,season_key,metric_key);

CREATE TABLE openfooty.evidence_content_captures (
    evidence_id UUID PRIMARY KEY REFERENCES openfooty.evidence_records(evidence_id),
    raw_content TEXT NOT NULL,
    content_sha256 CHAR(64) NOT NULL,
    capture_format TEXT NOT NULL DEFAULT 'text/plain',
    captured_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(raw_content) >= 20)
);

CREATE FUNCTION openfooty.reject_evidence_capture_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path TO 'pg_catalog','openfooty'
AS $function$
BEGIN
    RAISE EXCEPTION 'evidence content captures are immutable; create a new evidence record';
END;
$function$;

CREATE TRIGGER evidence_content_captures_immutable
BEFORE UPDATE OR DELETE ON openfooty.evidence_content_captures
FOR EACH ROW EXECUTE FUNCTION openfooty.reject_evidence_capture_mutation();


-- Evidence identity and claims are immutable after capture. Classification and
-- reviewer metadata remain mutable for the existing evidence-review workflow.
CREATE FUNCTION openfooty.reject_evidence_claim_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path TO 'pg_catalog','openfooty'
AS $function$
BEGIN
    IF NEW.source_id IS DISTINCT FROM OLD.source_id
       OR NEW.source_url IS DISTINCT FROM OLD.source_url
       OR NEW.source_native_id IS DISTINCT FROM OLD.source_native_id
       OR NEW.published_at IS DISTINCT FROM OLD.published_at
       OR NEW.observed_at IS DISTINCT FROM OLD.observed_at
       OR NEW.excerpt IS DISTINCT FROM OLD.excerpt
       OR NEW.structured_claim IS DISTINCT FROM OLD.structured_claim
       OR NEW.content_sha256 IS DISTINCT FROM OLD.content_sha256
       OR NEW.method_version IS DISTINCT FROM OLD.method_version THEN
        RAISE EXCEPTION 'captured evidence claims are immutable; create a new evidence record';
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER evidence_records_claim_immutable
BEFORE UPDATE ON openfooty.evidence_records
FOR EACH ROW EXECUTE FUNCTION openfooty.reject_evidence_claim_mutation();

CREATE TRIGGER evidence_content_captures_no_truncate
BEFORE TRUNCATE ON openfooty.evidence_content_captures
FOR EACH STATEMENT EXECUTE FUNCTION openfooty.reject_evidence_capture_mutation();

-- Preserve the complete evidence body as well as the existing short excerpt.
-- The hash is recomputed from the exact same input that stage_ai_ingestion_batch
-- already hashes into evidence_records.content_sha256.
DO $capture_patch$
DECLARE
    v_definition TEXT;
    v_anchor TEXT := $anchor$
   NULLIF(v_evidence->>'confidence','')::numeric) RETURNING evidence_id INTO v_evidence_id;
$anchor$;
    v_replacement TEXT := $replacement$
   NULLIF(v_evidence->>'confidence','')::numeric) RETURNING evidence_id INTO v_evidence_id;
  INSERT INTO openfooty.evidence_content_captures(evidence_id,raw_content,content_sha256)
  VALUES(v_evidence_id,v_content,encode(public.digest(convert_to(v_content,'UTF8'),'sha256'),'hex'));
$replacement$;
BEGIN
    IF to_regprocedure('openfooty.stage_ai_ingestion_batch(uuid,jsonb)') IS NULL THEN
        RAISE EXCEPTION 'Expected staging function is missing';
    END IF;
    SELECT pg_get_functiondef('openfooty.stage_ai_ingestion_batch(uuid,jsonb)'::regprocedure)
      INTO v_definition;
    IF position(v_anchor IN v_definition)=0 THEN
        RAISE EXCEPTION 'Could not locate the expected evidence insert in stage_ai_ingestion_batch';
    END IF;
    v_definition := replace(v_definition,v_anchor,v_replacement);
    EXECUTE v_definition;
END
$capture_patch$;

CREATE TABLE openfooty.evidence_fetch_attestations (
    evidence_id UUID PRIMARY KEY REFERENCES openfooty.evidence_records(evidence_id),
    requested_url TEXT NOT NULL,
    final_url TEXT NOT NULL,
    http_status SMALLINT NOT NULL CHECK (http_status=200),
    content_type TEXT NOT NULL,
    raw_response TEXT NOT NULL,
    raw_response_sha256 CHAR(64) NOT NULL CHECK (raw_response_sha256 ~ '^[0-9a-f]{64}
    candidate_group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    perimeter TEXT NOT NULL CHECK (perimeter='team_statistic'),
    natural_key JSONB NOT NULL,
    natural_key_sha256 CHAR(64) NOT NULL,
    candidate_payload JSONB NOT NULL,
    normalized_value_sha256 CHAR(64) NOT NULL,
    normalized_numeric_value NUMERIC NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'collecting'
        CHECK (verification_status IN ('collecting','eligible','conflicted','quarantined','promoted')),
    independent_source_count INTEGER NOT NULL DEFAULT 0 CHECK (independent_source_count >= 0),
    verification_code TEXT,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (perimeter,natural_key_sha256,normalized_value_sha256)
);

CREATE INDEX ingestion_candidate_groups_lookup_idx
ON openfooty.ingestion_candidate_groups(perimeter,natural_key_sha256,verification_status);

CREATE TABLE openfooty.ingestion_candidate_group_evidence (
    candidate_group_id UUID NOT NULL REFERENCES openfooty.ingestion_candidate_groups(candidate_group_id),
    observation_id UUID NOT NULL UNIQUE REFERENCES openfooty.ingestion_item_observations(observation_id),
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id),
    natural_key JSONB NOT NULL,
    root_source_id UUID REFERENCES openfooty.sources(source_id),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(candidate_group_id,evidence_id)
);

CREATE INDEX ingestion_candidate_group_evidence_source_idx
ON openfooty.ingestion_candidate_group_evidence(candidate_group_id,root_source_id);

CREATE FUNCTION openfooty.resolve_source_lineage_root(p_source_id UUID)
RETURNS TABLE(root_source_id UUID,is_valid BOOLEAN,reason_code TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_cycle BOOLEAN;
    v_malformed BOOLEAN;
    v_root_count INTEGER;
    v_root UUID;
BEGIN
    IF p_source_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM openfooty.sources s WHERE s.source_id=p_source_id AND s.active
    ) THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_MISSING_OR_INACTIVE'::text;
        RETURN;
    END IF;

    WITH RECURSIVE walk(node_id,path,cycle) AS (
        SELECT p_source_id,ARRAY[p_source_id]::uuid[],false
        UNION ALL
        SELECT l.upstream_source_id,w.path||l.upstream_source_id,
               l.upstream_source_id=ANY(w.path)
          FROM walk w
          JOIN openfooty.source_lineage l ON l.source_id=w.node_id
         WHERE NOT w.cycle
           AND l.relationship='derived_from'
           AND l.upstream_source_id IS NOT NULL
    ),
    roots AS (
        SELECT DISTINCT w.node_id
          FROM walk w
         WHERE NOT EXISTS (
             SELECT 1 FROM openfooty.source_lineage l
              WHERE l.source_id=w.node_id
                AND l.relationship='derived_from'
                AND l.upstream_source_id IS NOT NULL
         )
    )
    SELECT COALESCE(bool_or(w.cycle),false),
           EXISTS (
               SELECT 1 FROM walk x
               JOIN openfooty.source_lineage l ON l.source_id=x.node_id
               WHERE l.relationship <> 'derived_from' OR l.upstream_source_id IS NULL
           ),
           (SELECT count(*) FROM roots),
           (SELECT min(node_id::text)::uuid FROM roots)
      INTO v_cycle,v_malformed,v_root_count,v_root
      FROM walk w;

    IF v_cycle THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_CYCLE'::text;
    ELSIF v_malformed THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_RELATIONSHIP_UNSUPPORTED'::text;
    ELSIF v_root_count <> 1 THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_AMBIGUOUS_ROOT'::text;
    ELSE
        RETURN QUERY SELECT v_root,true,'SOURCE_LINEAGE_RESOLVED'::text;
    END IF;
END;
$function$;

CREATE FUNCTION openfooty.register_team_statistic_candidate(p_observation_id UUID)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_observation RECORD;
    v_key JSONB;
    v_key_hash TEXT;
    v_value NUMERIC;
    v_value_hash TEXT;
    v_group_id UUID;
BEGIN
    SELECT o.observation_id,o.evidence_id,o.perimeter,o.natural_key,o.candidate_payload,
           o.promotion_status,i.status AS item_status,e.source_id
      INTO v_observation
      FROM openfooty.ingestion_item_observations o
      JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
      JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
     WHERE o.observation_id=p_observation_id
     FOR UPDATE OF o;

    IF NOT FOUND THEN RAISE EXCEPTION 'candidate observation not found'; END IF;
    IF v_observation.perimeter <> 'team_statistic' THEN
        RAISE EXCEPTION 'only team_statistic candidates are supported by verifier v1';
    END IF;
    IF v_observation.promotion_status <> 'provisional' OR v_observation.item_status <> 'provisional' THEN
        RAISE EXCEPTION 'only provisional observations can enter candidate verification';
    END IF;
    IF COALESCE(v_observation.natural_key->>'fixture_key','')=''
       OR COALESCE(v_observation.natural_key->>'team_key','')=''
       OR COALESCE(v_observation.natural_key->>'metric_key','')='' THEN
        RAISE EXCEPTION 'team statistic natural key is incomplete';
    END IF;
    IF COALESCE(v_observation.candidate_payload->>'numeric_value','') !~ '^-?[0-9]+(\.[0-9]+)?$' THEN
        RAISE EXCEPTION 'team statistic numeric_value is missing or invalid';
    END IF;

    v_key := jsonb_build_object(
        'fixture_key',v_observation.natural_key->>'fixture_key',
        'team_key',v_observation.natural_key->>'team_key',
        'metric_key',v_observation.natural_key->>'metric_key'
    );
    v_key_hash := encode(public.digest(convert_to(v_key::text,'UTF8'),'sha256'),'hex');
    v_value := (v_observation.candidate_payload->>'numeric_value')::numeric;
    v_value_hash := encode(public.digest(convert_to(v_value::text,'UTF8'),'sha256'),'hex');

    INSERT INTO openfooty.ingestion_candidate_groups(
        perimeter,natural_key,natural_key_sha256,candidate_payload,
        normalized_value_sha256,normalized_numeric_value
    )
    VALUES('team_statistic',v_key,v_key_hash,v_observation.candidate_payload,v_value_hash,v_value)
    ON CONFLICT(perimeter,natural_key_sha256,normalized_value_sha256) DO NOTHING;

    SELECT g.candidate_group_id INTO v_group_id
      FROM openfooty.ingestion_candidate_groups g
     WHERE g.perimeter='team_statistic'
       AND g.natural_key_sha256=v_key_hash
       AND g.normalized_value_sha256=v_value_hash;

    INSERT INTO openfooty.ingestion_candidate_group_evidence(
        candidate_group_id,observation_id,evidence_id,source_id,natural_key
    )
    VALUES(v_group_id,p_observation_id,v_observation.evidence_id,v_observation.source_id,v_observation.natural_key)
    ON CONFLICT(candidate_group_id,evidence_id) DO NOTHING;

    RETURN v_group_id;
END;
$function$;

CREATE FUNCTION openfooty.verify_team_statistic_candidate_group(p_candidate_group_id UUID)
RETURNS TABLE(verification_status TEXT,verification_code TEXT,independent_source_count INTEGER)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_group RECORD;
    v_link RECORD;
    v_root UUID;
    v_root_valid BOOLEAN;
    v_root_reason TEXT;
    v_roots UUID[] := ARRAY[]::uuid[];
    v_reason TEXT := NULL;
    v_count INTEGER := 0;
BEGIN
    SELECT * INTO v_group
      FROM openfooty.ingestion_candidate_groups
     WHERE candidate_group_id=p_candidate_group_id
     FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'candidate group not found'; END IF;

    IF EXISTS (
        SELECT 1 FROM openfooty.ingestion_candidate_groups other
         WHERE other.perimeter=v_group.perimeter
           AND other.natural_key_sha256=v_group.natural_key_sha256
           AND other.normalized_value_sha256<>v_group.normalized_value_sha256
    ) THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='conflicted',verification_code='MULTIPLE_VALUES_FOR_NATURAL_KEY',
               verified_at=now(),independent_source_count=0
         WHERE ingestion_candidate_groups.perimeter=v_group.perimeter
           AND ingestion_candidate_groups.natural_key_sha256=v_group.natural_key_sha256
           AND ingestion_candidate_groups.verification_status <> 'promoted';
        RETURN QUERY SELECT 'conflicted'::text,'MULTIPLE_VALUES_FOR_NATURAL_KEY'::text,0;
        RETURN;
    END IF;

    FOR v_link IN
        SELECT l.evidence_id,l.source_id,l.natural_key,e.structured_claim,e.content_sha256,e.classification,
               COALESCE(e.observed_at,e.retrieved_at) AS evidence_time,
               c.content_sha256 AS capture_sha256,c.raw_content,
               a.raw_response,a.raw_response_sha256,a.requested_url,a.final_url,
               a.matched_quote,a.attested_numeric_value
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
          LEFT JOIN openfooty.evidence_content_captures c ON c.evidence_id=e.evidence_id
          LEFT JOIN openfooty.evidence_fetch_attestations a ON a.evidence_id=e.evidence_id
         WHERE l.candidate_group_id=p_candidate_group_id
         ORDER BY l.evidence_id
    LOOP
        IF v_link.classification NOT IN ('provisional','unknown','verified') THEN
            v_reason := 'EVIDENCE_CLASSIFICATION_BLOCKS_AUTOMATION';
            EXIT;
        END IF;

        IF v_link.raw_content IS NULL
           OR v_link.capture_sha256 IS DISTINCT FROM v_link.content_sha256
           OR encode(public.digest(convert_to(v_link.raw_content,'UTF8'),'sha256'),'hex') IS DISTINCT FROM v_link.content_sha256 THEN
            v_reason := 'EVIDENCE_CAPTURE_MISSING_OR_DIGEST_MISMATCH';
            EXIT;
        END IF;

        IF v_link.raw_response IS NULL THEN
            v_reason := 'SOURCE_FETCH_ATTESTATION_MISSING';
            EXIT;
        END IF;
        IF v_link.requested_url IS DISTINCT FROM (
               SELECT e.source_url FROM openfooty.evidence_records e WHERE e.evidence_id=v_link.evidence_id
           )
           OR v_link.raw_response_sha256 IS DISTINCT FROM encode(public.digest(convert_to(v_link.raw_response,'UTF8'),'sha256'),'hex')
           OR v_link.matched_quote IS DISTINCT FROM v_link.structured_claim->>'quote'
           OR v_link.attested_numeric_value IS DISTINCT FROM v_group.normalized_numeric_value
           OR position(regexp_replace(v_link.matched_quote,'[[:space:]]+',' ','g') in
                       regexp_replace(v_link.raw_response,'[[:space:]]+',' ','g'))=0 THEN
            v_reason := 'SOURCE_FETCH_ATTESTATION_INVALID';
            EXIT;
        END IF;

        IF v_link.structured_claim->>'numeric_value' IS DISTINCT FROM v_group.normalized_numeric_value::text THEN
            v_reason := 'EVIDENCE_CLAIM_DOES_NOT_MATCH_CANDIDATE';
            EXIT;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM openfooty.source_authority_scopes a
             WHERE a.source_id=v_link.source_id
               AND a.perimeter='team_statistic'
               AND a.approval_status='approved'
               AND a.competition_key IN ('*',COALESCE(v_link.natural_key->>'competition_key','*'))
               AND a.season_key IN ('*',COALESCE(v_link.natural_key->>'season_key','*'))
               AND a.metric_key IN ('*',COALESCE(v_link.natural_key->>'metric_key','*'))
               AND a.valid_from <= v_link.evidence_time
               AND (a.valid_to IS NULL OR a.valid_to >= v_link.evidence_time)
        ) THEN
            v_reason := 'SOURCE_AUTHORITY_SCOPE_NOT_APPROVED';
            EXIT;
        END IF;

        SELECT r.root_source_id,r.is_valid,r.reason_code
          INTO v_root,v_root_valid,v_root_reason
          FROM openfooty.resolve_source_lineage_root(v_link.source_id) r;
        IF NOT COALESCE(v_root_valid,false) THEN
            v_reason := v_root_reason;
            EXIT;
        END IF;

        UPDATE openfooty.ingestion_candidate_group_evidence
           SET root_source_id=v_root
         WHERE candidate_group_id=p_candidate_group_id AND evidence_id=v_link.evidence_id;

        IF NOT (v_root=ANY(v_roots)) THEN v_roots := array_append(v_roots,v_root); END IF;
        v_count := v_count + 1;
    END LOOP;

    IF v_reason IS NULL AND v_count < 2 THEN
        v_reason := 'INSUFFICIENT_EVIDENCE_RECORDS';
    END IF;
    IF v_reason IS NULL AND cardinality(v_roots) < 2 THEN
        v_reason := 'INSUFFICIENT_INDEPENDENT_SOURCE_LINEAGES';
    END IF;

    IF v_reason IS NOT NULL THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='quarantined',verification_code=v_reason,
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'quarantined'::text,v_reason,cardinality(v_roots);
    ELSE
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='eligible',verification_code='TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE',
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'eligible'::text,'TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE'::text,cardinality(v_roots);
    END IF;
END;
$function$;

REVOKE ALL ON openfooty.source_authority_scopes,
              openfooty.evidence_content_captures,
              openfooty.evidence_fetch_attestations,
              openfooty.ingestion_candidate_groups,
              openfooty.ingestion_candidate_group_evidence
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

REVOKE ALL ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
              openfooty.register_team_statistic_candidate(UUID),
              openfooty.verify_team_statistic_candidate_group(UUID),
              openfooty.attest_team_statistic_source_fetch(UUID,TEXT,SMALLINT,TEXT,TEXT,TEXT)
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

GRANT SELECT,INSERT,UPDATE ON openfooty.source_authority_scopes TO openfooty_owner;
GRANT SELECT ON openfooty.evidence_content_captures,
                openfooty.evidence_fetch_attestations,
                openfooty.ingestion_candidate_groups,
                openfooty.ingestion_candidate_group_evidence TO openfooty_owner;
GRANT EXECUTE ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
                          openfooty.register_team_statistic_candidate(UUID),
                          openfooty.verify_team_statistic_candidate_group(UUID),
                          openfooty.attest_team_statistic_source_fetch(UUID,TEXT,SMALLINT,TEXT,TEXT,TEXT)
TO openfooty_owner;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('037','Add source-fetch attestations and fail-closed team statistic verifier foundation');

COMMIT;
),
    matched_quote TEXT NOT NULL,
    attested_numeric_value NUMERIC NOT NULL,
    fetcher_version TEXT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(raw_response) BETWEEN 20 AND 1000000),
    CHECK (length(matched_quote) BETWEEN 20 AND 4000)
);

CREATE TRIGGER evidence_fetch_attestations_immutable
BEFORE UPDATE OR DELETE ON openfooty.evidence_fetch_attestations
FOR EACH ROW EXECUTE FUNCTION openfooty.reject_evidence_capture_mutation();

CREATE TRIGGER evidence_fetch_attestations_no_truncate
BEFORE TRUNCATE ON openfooty.evidence_fetch_attestations
FOR EACH STATEMENT EXECUTE FUNCTION openfooty.reject_evidence_capture_mutation();

CREATE FUNCTION openfooty.attest_team_statistic_source_fetch(
    p_observation_id UUID,
    p_final_url TEXT,
    p_http_status SMALLINT,
    p_content_type TEXT,
    p_raw_response TEXT,
    p_fetcher_version TEXT
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_observation RECORD;
    v_quote TEXT;
    v_value NUMERIC;
    v_source_host TEXT;
    v_requested_host TEXT;
    v_final_host TEXT;
    v_response_normalized TEXT;
    v_quote_normalized TEXT;
    v_response_hash TEXT;
    v_existing RECORD;
BEGIN
    SELECT o.observation_id,o.perimeter,o.candidate_payload,e.evidence_id,e.source_id,
           e.source_url,e.structured_claim,s.base_url
      INTO v_observation
      FROM openfooty.ingestion_item_observations o
      JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
      JOIN openfooty.sources s ON s.source_id=e.source_id
     WHERE o.observation_id=p_observation_id
       AND o.promotion_status='provisional'
     FOR UPDATE OF o;

    IF NOT FOUND THEN RAISE EXCEPTION 'provisional statistic observation not found'; END IF;
    IF v_observation.perimeter <> 'team_statistic' THEN
        RAISE EXCEPTION 'source fetch attestation supports team statistics only';
    END IF;
    IF p_http_status <> 200 THEN RAISE EXCEPTION 'source fetch did not return HTTP 200'; END IF;
    IF lower(COALESCE(p_content_type,'')) NOT LIKE 'text/%'
       AND lower(COALESCE(p_content_type,'')) NOT LIKE 'application/json%' THEN
        RAISE EXCEPTION 'source fetch content type is unsupported';
    END IF;
    IF p_raw_response IS NULL OR length(p_raw_response)<20 OR length(p_raw_response)>1000000 THEN
        RAISE EXCEPTION 'source fetch response size is invalid';
    END IF;
    IF COALESCE(p_fetcher_version,'')='' THEN RAISE EXCEPTION 'fetcher version is required'; END IF;

    v_source_host := lower(substring(v_observation.base_url from '^https://([^/:?#]+)'));
    v_requested_host := lower(substring(v_observation.source_url from '^https://([^/:?#]+)'));
    v_final_host := lower(substring(COALESCE(p_final_url,'') from '^https://([^/:?#]+)'));
    IF v_source_host IS NULL OR v_requested_host IS NULL OR v_final_host IS NULL
       OR v_source_host<>v_requested_host OR v_source_host<>v_final_host THEN
        RAISE EXCEPTION 'source fetch URL does not match registered source host';
    END IF;

    v_quote := v_observation.structured_claim->>'quote';
    IF length(COALESCE(v_quote,''))<20 OR length(v_quote)>4000 THEN
        RAISE EXCEPTION 'structured claim must contain a source quote of 20-4000 characters';
    END IF;
    IF COALESCE(v_observation.candidate_payload->>'numeric_value','') !~ '^-?[0-9]+(\.[0-9]+)?
    candidate_group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    perimeter TEXT NOT NULL CHECK (perimeter='team_statistic'),
    natural_key JSONB NOT NULL,
    natural_key_sha256 CHAR(64) NOT NULL,
    candidate_payload JSONB NOT NULL,
    normalized_value_sha256 CHAR(64) NOT NULL,
    normalized_numeric_value NUMERIC NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'collecting'
        CHECK (verification_status IN ('collecting','eligible','conflicted','quarantined','promoted')),
    independent_source_count INTEGER NOT NULL DEFAULT 0 CHECK (independent_source_count >= 0),
    verification_code TEXT,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (perimeter,natural_key_sha256,normalized_value_sha256)
);

CREATE INDEX ingestion_candidate_groups_lookup_idx
ON openfooty.ingestion_candidate_groups(perimeter,natural_key_sha256,verification_status);

CREATE TABLE openfooty.ingestion_candidate_group_evidence (
    candidate_group_id UUID NOT NULL REFERENCES openfooty.ingestion_candidate_groups(candidate_group_id),
    observation_id UUID NOT NULL UNIQUE REFERENCES openfooty.ingestion_item_observations(observation_id),
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id),
    natural_key JSONB NOT NULL,
    root_source_id UUID REFERENCES openfooty.sources(source_id),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(candidate_group_id,evidence_id)
);

CREATE INDEX ingestion_candidate_group_evidence_source_idx
ON openfooty.ingestion_candidate_group_evidence(candidate_group_id,root_source_id);

CREATE FUNCTION openfooty.resolve_source_lineage_root(p_source_id UUID)
RETURNS TABLE(root_source_id UUID,is_valid BOOLEAN,reason_code TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_cycle BOOLEAN;
    v_malformed BOOLEAN;
    v_root_count INTEGER;
    v_root UUID;
BEGIN
    IF p_source_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM openfooty.sources s WHERE s.source_id=p_source_id AND s.active
    ) THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_MISSING_OR_INACTIVE'::text;
        RETURN;
    END IF;

    WITH RECURSIVE walk(node_id,path,cycle) AS (
        SELECT p_source_id,ARRAY[p_source_id]::uuid[],false
        UNION ALL
        SELECT l.upstream_source_id,w.path||l.upstream_source_id,
               l.upstream_source_id=ANY(w.path)
          FROM walk w
          JOIN openfooty.source_lineage l ON l.source_id=w.node_id
         WHERE NOT w.cycle
           AND l.relationship='derived_from'
           AND l.upstream_source_id IS NOT NULL
    ),
    roots AS (
        SELECT DISTINCT w.node_id
          FROM walk w
         WHERE NOT EXISTS (
             SELECT 1 FROM openfooty.source_lineage l
              WHERE l.source_id=w.node_id
                AND l.relationship='derived_from'
                AND l.upstream_source_id IS NOT NULL
         )
    )
    SELECT COALESCE(bool_or(w.cycle),false),
           EXISTS (
               SELECT 1 FROM walk x
               JOIN openfooty.source_lineage l ON l.source_id=x.node_id
               WHERE l.relationship <> 'derived_from' OR l.upstream_source_id IS NULL
           ),
           (SELECT count(*) FROM roots),
           (SELECT min(node_id::text)::uuid FROM roots)
      INTO v_cycle,v_malformed,v_root_count,v_root
      FROM walk w;

    IF v_cycle THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_CYCLE'::text;
    ELSIF v_malformed THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_RELATIONSHIP_UNSUPPORTED'::text;
    ELSIF v_root_count <> 1 THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_AMBIGUOUS_ROOT'::text;
    ELSE
        RETURN QUERY SELECT v_root,true,'SOURCE_LINEAGE_RESOLVED'::text;
    END IF;
END;
$function$;

CREATE FUNCTION openfooty.register_team_statistic_candidate(p_observation_id UUID)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_observation RECORD;
    v_key JSONB;
    v_key_hash TEXT;
    v_value NUMERIC;
    v_value_hash TEXT;
    v_group_id UUID;
BEGIN
    SELECT o.observation_id,o.evidence_id,o.perimeter,o.natural_key,o.candidate_payload,
           o.promotion_status,i.status AS item_status,e.source_id
      INTO v_observation
      FROM openfooty.ingestion_item_observations o
      JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
      JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
     WHERE o.observation_id=p_observation_id
     FOR UPDATE OF o;

    IF NOT FOUND THEN RAISE EXCEPTION 'candidate observation not found'; END IF;
    IF v_observation.perimeter <> 'team_statistic' THEN
        RAISE EXCEPTION 'only team_statistic candidates are supported by verifier v1';
    END IF;
    IF v_observation.promotion_status <> 'provisional' OR v_observation.item_status <> 'provisional' THEN
        RAISE EXCEPTION 'only provisional observations can enter candidate verification';
    END IF;
    IF COALESCE(v_observation.natural_key->>'fixture_key','')=''
       OR COALESCE(v_observation.natural_key->>'team_key','')=''
       OR COALESCE(v_observation.natural_key->>'metric_key','')='' THEN
        RAISE EXCEPTION 'team statistic natural key is incomplete';
    END IF;
    IF COALESCE(v_observation.candidate_payload->>'numeric_value','') !~ '^-?[0-9]+(\.[0-9]+)?$' THEN
        RAISE EXCEPTION 'team statistic numeric_value is missing or invalid';
    END IF;

    v_key := jsonb_build_object(
        'fixture_key',v_observation.natural_key->>'fixture_key',
        'team_key',v_observation.natural_key->>'team_key',
        'metric_key',v_observation.natural_key->>'metric_key'
    );
    v_key_hash := encode(public.digest(convert_to(v_key::text,'UTF8'),'sha256'),'hex');
    v_value := (v_observation.candidate_payload->>'numeric_value')::numeric;
    v_value_hash := encode(public.digest(convert_to(v_value::text,'UTF8'),'sha256'),'hex');

    INSERT INTO openfooty.ingestion_candidate_groups(
        perimeter,natural_key,natural_key_sha256,candidate_payload,
        normalized_value_sha256,normalized_numeric_value
    )
    VALUES('team_statistic',v_key,v_key_hash,v_observation.candidate_payload,v_value_hash,v_value)
    ON CONFLICT(perimeter,natural_key_sha256,normalized_value_sha256) DO NOTHING;

    SELECT g.candidate_group_id INTO v_group_id
      FROM openfooty.ingestion_candidate_groups g
     WHERE g.perimeter='team_statistic'
       AND g.natural_key_sha256=v_key_hash
       AND g.normalized_value_sha256=v_value_hash;

    INSERT INTO openfooty.ingestion_candidate_group_evidence(
        candidate_group_id,observation_id,evidence_id,source_id,natural_key
    )
    VALUES(v_group_id,p_observation_id,v_observation.evidence_id,v_observation.source_id,v_observation.natural_key)
    ON CONFLICT(candidate_group_id,evidence_id) DO NOTHING;

    RETURN v_group_id;
END;
$function$;

CREATE FUNCTION openfooty.verify_team_statistic_candidate_group(p_candidate_group_id UUID)
RETURNS TABLE(verification_status TEXT,verification_code TEXT,independent_source_count INTEGER)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_group RECORD;
    v_link RECORD;
    v_root UUID;
    v_root_valid BOOLEAN;
    v_root_reason TEXT;
    v_roots UUID[] := ARRAY[]::uuid[];
    v_reason TEXT := NULL;
    v_count INTEGER := 0;
BEGIN
    SELECT * INTO v_group
      FROM openfooty.ingestion_candidate_groups
     WHERE candidate_group_id=p_candidate_group_id
     FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'candidate group not found'; END IF;

    IF EXISTS (
        SELECT 1 FROM openfooty.ingestion_candidate_groups other
         WHERE other.perimeter=v_group.perimeter
           AND other.natural_key_sha256=v_group.natural_key_sha256
           AND other.normalized_value_sha256<>v_group.normalized_value_sha256
    ) THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='conflicted',verification_code='MULTIPLE_VALUES_FOR_NATURAL_KEY',
               verified_at=now(),independent_source_count=0
         WHERE ingestion_candidate_groups.perimeter=v_group.perimeter
           AND ingestion_candidate_groups.natural_key_sha256=v_group.natural_key_sha256
           AND ingestion_candidate_groups.verification_status <> 'promoted';
        RETURN QUERY SELECT 'conflicted'::text,'MULTIPLE_VALUES_FOR_NATURAL_KEY'::text,0;
        RETURN;
    END IF;

    FOR v_link IN
        SELECT l.evidence_id,l.source_id,l.natural_key,e.structured_claim,e.content_sha256,e.classification,
               COALESCE(e.observed_at,e.retrieved_at) AS evidence_time,
               c.content_sha256 AS capture_sha256,c.raw_content
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
          LEFT JOIN openfooty.evidence_content_captures c ON c.evidence_id=e.evidence_id
         WHERE l.candidate_group_id=p_candidate_group_id
         ORDER BY l.evidence_id
    LOOP
        IF v_link.classification NOT IN ('provisional','unknown','verified') THEN
            v_reason := 'EVIDENCE_CLASSIFICATION_BLOCKS_AUTOMATION';
            EXIT;
        END IF;

        IF v_link.raw_content IS NULL
           OR v_link.capture_sha256 IS DISTINCT FROM v_link.content_sha256
           OR encode(public.digest(convert_to(v_link.raw_content,'UTF8'),'sha256'),'hex') IS DISTINCT FROM v_link.content_sha256 THEN
            v_reason := 'EVIDENCE_CAPTURE_MISSING_OR_DIGEST_MISMATCH';
            EXIT;
        END IF;

        IF v_link.structured_claim->>'numeric_value' IS DISTINCT FROM v_group.normalized_numeric_value::text THEN
            v_reason := 'EVIDENCE_CLAIM_DOES_NOT_MATCH_CANDIDATE';
            EXIT;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM openfooty.source_authority_scopes a
             WHERE a.source_id=v_link.source_id
               AND a.perimeter='team_statistic'
               AND a.approval_status='approved'
               AND a.competition_key IN ('*',COALESCE(v_link.natural_key->>'competition_key','*'))
               AND a.season_key IN ('*',COALESCE(v_link.natural_key->>'season_key','*'))
               AND a.metric_key IN ('*',COALESCE(v_link.natural_key->>'metric_key','*'))
               AND a.valid_from <= v_link.evidence_time
               AND (a.valid_to IS NULL OR a.valid_to >= v_link.evidence_time)
        ) THEN
            v_reason := 'SOURCE_AUTHORITY_SCOPE_NOT_APPROVED';
            EXIT;
        END IF;

        SELECT r.root_source_id,r.is_valid,r.reason_code
          INTO v_root,v_root_valid,v_root_reason
          FROM openfooty.resolve_source_lineage_root(v_link.source_id) r;
        IF NOT COALESCE(v_root_valid,false) THEN
            v_reason := v_root_reason;
            EXIT;
        END IF;

        UPDATE openfooty.ingestion_candidate_group_evidence
           SET root_source_id=v_root
         WHERE candidate_group_id=p_candidate_group_id AND evidence_id=v_link.evidence_id;

        IF NOT (v_root=ANY(v_roots)) THEN v_roots := array_append(v_roots,v_root); END IF;
        v_count := v_count + 1;
    END LOOP;

    IF v_reason IS NULL AND v_count < 2 THEN
        v_reason := 'INSUFFICIENT_EVIDENCE_RECORDS';
    END IF;
    IF v_reason IS NULL AND cardinality(v_roots) < 2 THEN
        v_reason := 'INSUFFICIENT_INDEPENDENT_SOURCE_LINEAGES';
    END IF;

    IF v_reason IS NOT NULL THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='quarantined',verification_code=v_reason,
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'quarantined'::text,v_reason,cardinality(v_roots);
    ELSE
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='eligible',verification_code='TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE',
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'eligible'::text,'TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE'::text,cardinality(v_roots);
    END IF;
END;
$function$;

REVOKE ALL ON openfooty.source_authority_scopes,
              openfooty.evidence_content_captures,
              openfooty.ingestion_candidate_groups,
              openfooty.ingestion_candidate_group_evidence
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

REVOKE ALL ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
              openfooty.register_team_statistic_candidate(UUID),
              openfooty.verify_team_statistic_candidate_group(UUID)
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

GRANT SELECT,INSERT,UPDATE ON openfooty.source_authority_scopes TO openfooty_owner;
GRANT SELECT ON openfooty.evidence_content_captures,
                openfooty.ingestion_candidate_groups,
                openfooty.ingestion_candidate_group_evidence TO openfooty_owner;
GRANT EXECUTE ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
                          openfooty.register_team_statistic_candidate(UUID),
                          openfooty.verify_team_statistic_candidate_group(UUID)
TO openfooty_owner;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('037','Add immutable evidence capture and fail-closed team statistic verifier foundation');

COMMIT;
 THEN
        RAISE EXCEPTION 'candidate numeric value is invalid';
    END IF;
    v_value := (v_observation.candidate_payload->>'numeric_value')::numeric;
    IF v_observation.structured_claim->>'numeric_value' IS DISTINCT FROM v_value::text
       OR position(v_value::text in v_quote)=0 THEN
        RAISE EXCEPTION 'source quote does not support the candidate numeric value';
    END IF;

    v_response_normalized := regexp_replace(p_raw_response,'[[:space:]]+',' ','g');
    v_quote_normalized := regexp_replace(v_quote,'[[:space:]]+',' ','g');
    IF position(v_quote_normalized in v_response_normalized)=0 THEN
        RAISE EXCEPTION 'source quote was not found in fetched response';
    END IF;

    v_response_hash := encode(public.digest(convert_to(p_raw_response,'UTF8'),'sha256'),'hex');
    INSERT INTO openfooty.evidence_fetch_attestations(
        evidence_id,requested_url,final_url,http_status,content_type,raw_response,
        raw_response_sha256,matched_quote,attested_numeric_value,fetcher_version
    )
    VALUES(v_observation.evidence_id,v_observation.source_url,p_final_url,p_http_status,
           p_content_type,p_raw_response,v_response_hash,v_quote,v_value,p_fetcher_version)
    ON CONFLICT(evidence_id) DO NOTHING;

    SELECT * INTO v_existing FROM openfooty.evidence_fetch_attestations
     WHERE evidence_id=v_observation.evidence_id;
    IF v_existing.raw_response_sha256 IS DISTINCT FROM v_response_hash
       OR v_existing.requested_url IS DISTINCT FROM v_observation.source_url
       OR v_existing.final_url IS DISTINCT FROM p_final_url THEN
        RAISE EXCEPTION 'evidence already has a different source fetch attestation';
    END IF;

    RETURN v_observation.evidence_id;
END;
$function$;

CREATE TABLE openfooty.ingestion_candidate_groups (
    candidate_group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    perimeter TEXT NOT NULL CHECK (perimeter='team_statistic'),
    natural_key JSONB NOT NULL,
    natural_key_sha256 CHAR(64) NOT NULL,
    candidate_payload JSONB NOT NULL,
    normalized_value_sha256 CHAR(64) NOT NULL,
    normalized_numeric_value NUMERIC NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'collecting'
        CHECK (verification_status IN ('collecting','eligible','conflicted','quarantined','promoted')),
    independent_source_count INTEGER NOT NULL DEFAULT 0 CHECK (independent_source_count >= 0),
    verification_code TEXT,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (perimeter,natural_key_sha256,normalized_value_sha256)
);

CREATE INDEX ingestion_candidate_groups_lookup_idx
ON openfooty.ingestion_candidate_groups(perimeter,natural_key_sha256,verification_status);

CREATE TABLE openfooty.ingestion_candidate_group_evidence (
    candidate_group_id UUID NOT NULL REFERENCES openfooty.ingestion_candidate_groups(candidate_group_id),
    observation_id UUID NOT NULL UNIQUE REFERENCES openfooty.ingestion_item_observations(observation_id),
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id),
    natural_key JSONB NOT NULL,
    root_source_id UUID REFERENCES openfooty.sources(source_id),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(candidate_group_id,evidence_id)
);

CREATE INDEX ingestion_candidate_group_evidence_source_idx
ON openfooty.ingestion_candidate_group_evidence(candidate_group_id,root_source_id);

CREATE FUNCTION openfooty.resolve_source_lineage_root(p_source_id UUID)
RETURNS TABLE(root_source_id UUID,is_valid BOOLEAN,reason_code TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_cycle BOOLEAN;
    v_malformed BOOLEAN;
    v_root_count INTEGER;
    v_root UUID;
BEGIN
    IF p_source_id IS NULL OR NOT EXISTS (
        SELECT 1 FROM openfooty.sources s WHERE s.source_id=p_source_id AND s.active
    ) THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_MISSING_OR_INACTIVE'::text;
        RETURN;
    END IF;

    WITH RECURSIVE walk(node_id,path,cycle) AS (
        SELECT p_source_id,ARRAY[p_source_id]::uuid[],false
        UNION ALL
        SELECT l.upstream_source_id,w.path||l.upstream_source_id,
               l.upstream_source_id=ANY(w.path)
          FROM walk w
          JOIN openfooty.source_lineage l ON l.source_id=w.node_id
         WHERE NOT w.cycle
           AND l.relationship='derived_from'
           AND l.upstream_source_id IS NOT NULL
    ),
    roots AS (
        SELECT DISTINCT w.node_id
          FROM walk w
         WHERE NOT EXISTS (
             SELECT 1 FROM openfooty.source_lineage l
              WHERE l.source_id=w.node_id
                AND l.relationship='derived_from'
                AND l.upstream_source_id IS NOT NULL
         )
    )
    SELECT COALESCE(bool_or(w.cycle),false),
           EXISTS (
               SELECT 1 FROM walk x
               JOIN openfooty.source_lineage l ON l.source_id=x.node_id
               WHERE l.relationship <> 'derived_from' OR l.upstream_source_id IS NULL
           ),
           (SELECT count(*) FROM roots),
           (SELECT min(node_id::text)::uuid FROM roots)
      INTO v_cycle,v_malformed,v_root_count,v_root
      FROM walk w;

    IF v_cycle THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_CYCLE'::text;
    ELSIF v_malformed THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_RELATIONSHIP_UNSUPPORTED'::text;
    ELSIF v_root_count <> 1 THEN
        RETURN QUERY SELECT NULL::uuid,false,'SOURCE_LINEAGE_AMBIGUOUS_ROOT'::text;
    ELSE
        RETURN QUERY SELECT v_root,true,'SOURCE_LINEAGE_RESOLVED'::text;
    END IF;
END;
$function$;

CREATE FUNCTION openfooty.register_team_statistic_candidate(p_observation_id UUID)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_observation RECORD;
    v_key JSONB;
    v_key_hash TEXT;
    v_value NUMERIC;
    v_value_hash TEXT;
    v_group_id UUID;
BEGIN
    SELECT o.observation_id,o.evidence_id,o.perimeter,o.natural_key,o.candidate_payload,
           o.promotion_status,i.status AS item_status,e.source_id
      INTO v_observation
      FROM openfooty.ingestion_item_observations o
      JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
      JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
     WHERE o.observation_id=p_observation_id
     FOR UPDATE OF o;

    IF NOT FOUND THEN RAISE EXCEPTION 'candidate observation not found'; END IF;
    IF v_observation.perimeter <> 'team_statistic' THEN
        RAISE EXCEPTION 'only team_statistic candidates are supported by verifier v1';
    END IF;
    IF v_observation.promotion_status <> 'provisional' OR v_observation.item_status <> 'provisional' THEN
        RAISE EXCEPTION 'only provisional observations can enter candidate verification';
    END IF;
    IF COALESCE(v_observation.natural_key->>'fixture_key','')=''
       OR COALESCE(v_observation.natural_key->>'team_key','')=''
       OR COALESCE(v_observation.natural_key->>'metric_key','')='' THEN
        RAISE EXCEPTION 'team statistic natural key is incomplete';
    END IF;
    IF COALESCE(v_observation.candidate_payload->>'numeric_value','') !~ '^-?[0-9]+(\.[0-9]+)?$' THEN
        RAISE EXCEPTION 'team statistic numeric_value is missing or invalid';
    END IF;

    v_key := jsonb_build_object(
        'fixture_key',v_observation.natural_key->>'fixture_key',
        'team_key',v_observation.natural_key->>'team_key',
        'metric_key',v_observation.natural_key->>'metric_key'
    );
    v_key_hash := encode(public.digest(convert_to(v_key::text,'UTF8'),'sha256'),'hex');
    v_value := (v_observation.candidate_payload->>'numeric_value')::numeric;
    v_value_hash := encode(public.digest(convert_to(v_value::text,'UTF8'),'sha256'),'hex');

    INSERT INTO openfooty.ingestion_candidate_groups(
        perimeter,natural_key,natural_key_sha256,candidate_payload,
        normalized_value_sha256,normalized_numeric_value
    )
    VALUES('team_statistic',v_key,v_key_hash,v_observation.candidate_payload,v_value_hash,v_value)
    ON CONFLICT(perimeter,natural_key_sha256,normalized_value_sha256) DO NOTHING;

    SELECT g.candidate_group_id INTO v_group_id
      FROM openfooty.ingestion_candidate_groups g
     WHERE g.perimeter='team_statistic'
       AND g.natural_key_sha256=v_key_hash
       AND g.normalized_value_sha256=v_value_hash;

    INSERT INTO openfooty.ingestion_candidate_group_evidence(
        candidate_group_id,observation_id,evidence_id,source_id,natural_key
    )
    VALUES(v_group_id,p_observation_id,v_observation.evidence_id,v_observation.source_id,v_observation.natural_key)
    ON CONFLICT(candidate_group_id,evidence_id) DO NOTHING;

    RETURN v_group_id;
END;
$function$;

CREATE FUNCTION openfooty.verify_team_statistic_candidate_group(p_candidate_group_id UUID)
RETURNS TABLE(verification_status TEXT,verification_code TEXT,independent_source_count INTEGER)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_group RECORD;
    v_link RECORD;
    v_root UUID;
    v_root_valid BOOLEAN;
    v_root_reason TEXT;
    v_roots UUID[] := ARRAY[]::uuid[];
    v_reason TEXT := NULL;
    v_count INTEGER := 0;
BEGIN
    SELECT * INTO v_group
      FROM openfooty.ingestion_candidate_groups
     WHERE candidate_group_id=p_candidate_group_id
     FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'candidate group not found'; END IF;

    IF EXISTS (
        SELECT 1 FROM openfooty.ingestion_candidate_groups other
         WHERE other.perimeter=v_group.perimeter
           AND other.natural_key_sha256=v_group.natural_key_sha256
           AND other.normalized_value_sha256<>v_group.normalized_value_sha256
    ) THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='conflicted',verification_code='MULTIPLE_VALUES_FOR_NATURAL_KEY',
               verified_at=now(),independent_source_count=0
         WHERE ingestion_candidate_groups.perimeter=v_group.perimeter
           AND ingestion_candidate_groups.natural_key_sha256=v_group.natural_key_sha256
           AND ingestion_candidate_groups.verification_status <> 'promoted';
        RETURN QUERY SELECT 'conflicted'::text,'MULTIPLE_VALUES_FOR_NATURAL_KEY'::text,0;
        RETURN;
    END IF;

    FOR v_link IN
        SELECT l.evidence_id,l.source_id,l.natural_key,e.structured_claim,e.content_sha256,e.classification,
               COALESCE(e.observed_at,e.retrieved_at) AS evidence_time,
               c.content_sha256 AS capture_sha256,c.raw_content
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
          LEFT JOIN openfooty.evidence_content_captures c ON c.evidence_id=e.evidence_id
         WHERE l.candidate_group_id=p_candidate_group_id
         ORDER BY l.evidence_id
    LOOP
        IF v_link.classification NOT IN ('provisional','unknown','verified') THEN
            v_reason := 'EVIDENCE_CLASSIFICATION_BLOCKS_AUTOMATION';
            EXIT;
        END IF;

        IF v_link.raw_content IS NULL
           OR v_link.capture_sha256 IS DISTINCT FROM v_link.content_sha256
           OR encode(public.digest(convert_to(v_link.raw_content,'UTF8'),'sha256'),'hex') IS DISTINCT FROM v_link.content_sha256 THEN
            v_reason := 'EVIDENCE_CAPTURE_MISSING_OR_DIGEST_MISMATCH';
            EXIT;
        END IF;

        IF v_link.structured_claim->>'numeric_value' IS DISTINCT FROM v_group.normalized_numeric_value::text THEN
            v_reason := 'EVIDENCE_CLAIM_DOES_NOT_MATCH_CANDIDATE';
            EXIT;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM openfooty.source_authority_scopes a
             WHERE a.source_id=v_link.source_id
               AND a.perimeter='team_statistic'
               AND a.approval_status='approved'
               AND a.competition_key IN ('*',COALESCE(v_link.natural_key->>'competition_key','*'))
               AND a.season_key IN ('*',COALESCE(v_link.natural_key->>'season_key','*'))
               AND a.metric_key IN ('*',COALESCE(v_link.natural_key->>'metric_key','*'))
               AND a.valid_from <= v_link.evidence_time
               AND (a.valid_to IS NULL OR a.valid_to >= v_link.evidence_time)
        ) THEN
            v_reason := 'SOURCE_AUTHORITY_SCOPE_NOT_APPROVED';
            EXIT;
        END IF;

        SELECT r.root_source_id,r.is_valid,r.reason_code
          INTO v_root,v_root_valid,v_root_reason
          FROM openfooty.resolve_source_lineage_root(v_link.source_id) r;
        IF NOT COALESCE(v_root_valid,false) THEN
            v_reason := v_root_reason;
            EXIT;
        END IF;

        UPDATE openfooty.ingestion_candidate_group_evidence
           SET root_source_id=v_root
         WHERE candidate_group_id=p_candidate_group_id AND evidence_id=v_link.evidence_id;

        IF NOT (v_root=ANY(v_roots)) THEN v_roots := array_append(v_roots,v_root); END IF;
        v_count := v_count + 1;
    END LOOP;

    IF v_reason IS NULL AND v_count < 2 THEN
        v_reason := 'INSUFFICIENT_EVIDENCE_RECORDS';
    END IF;
    IF v_reason IS NULL AND cardinality(v_roots) < 2 THEN
        v_reason := 'INSUFFICIENT_INDEPENDENT_SOURCE_LINEAGES';
    END IF;

    IF v_reason IS NOT NULL THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='quarantined',verification_code=v_reason,
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'quarantined'::text,v_reason,cardinality(v_roots);
    ELSE
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='eligible',verification_code='TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE',
               verified_at=now(),independent_source_count=cardinality(v_roots)
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'eligible'::text,'TWO_INDEPENDENT_AUTHORIZED_SOURCES_AGREE'::text,cardinality(v_roots);
    END IF;
END;
$function$;

REVOKE ALL ON openfooty.source_authority_scopes,
              openfooty.evidence_content_captures,
              openfooty.ingestion_candidate_groups,
              openfooty.ingestion_candidate_group_evidence
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

REVOKE ALL ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
              openfooty.register_team_statistic_candidate(UUID),
              openfooty.verify_team_statistic_candidate_group(UUID)
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

GRANT SELECT,INSERT,UPDATE ON openfooty.source_authority_scopes TO openfooty_owner;
GRANT SELECT ON openfooty.evidence_content_captures,
                openfooty.ingestion_candidate_groups,
                openfooty.ingestion_candidate_group_evidence TO openfooty_owner;
GRANT EXECUTE ON FUNCTION openfooty.resolve_source_lineage_root(UUID),
                          openfooty.register_team_statistic_candidate(UUID),
                          openfooty.verify_team_statistic_candidate_group(UUID)
TO openfooty_owner;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('037','Add immutable evidence capture and fail-closed team statistic verifier foundation');

COMMIT;
