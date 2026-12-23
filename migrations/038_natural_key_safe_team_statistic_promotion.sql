-- OpenFooty migration 038: make verified team-statistic promotion natural-key safe.
--
-- This migration disables the legacy per-evidence team-statistic promoter,
-- adds a database-level active-slot guard, and adds an owner-only promotion
-- function that consumes eligible candidate groups from migration 037.
-- Historical canonical rows are never deleted or rewritten.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='037') THEN
        RAISE EXCEPTION 'Migration 038 requires migration 037 to be applied first';
    END IF;
END
$preflight$;

ALTER TABLE openfooty.ingestion_candidate_groups
    ADD COLUMN canonical_team_stat_id UUID REFERENCES openfooty.fixture_team_statistics(team_stat_id),
    ADD COLUMN promotion_outcome_code TEXT,
    ADD COLUMN promoted_at TIMESTAMPTZ;

-- Serialize all new active records for a business slot and reject any second
-- accepted/provisional row, even when it comes from a different evidence UUID.
CREATE INDEX fixture_team_statistics_active_slot_guard_idx
ON openfooty.fixture_team_statistics(fixture_id,team_id,statistic_id,status);

CREATE FUNCTION openfooty.reject_duplicate_active_team_statistic()
RETURNS trigger
LANGUAGE plpgsql
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_canonical_team_id UUID;
BEGIN
    IF NEW.status IN ('accepted','provisional') THEN
        SELECT COALESCE((
            SELECT m.canonical_team_id FROM openfooty.team_identity_merges m
             WHERE m.old_team_id=NEW.team_id AND m.approval_status='approved'
             LIMIT 1
        ),NEW.team_id) INTO v_canonical_team_id;
        PERFORM pg_advisory_xact_lock(
            hashtextextended(NEW.fixture_id::text || '|' || v_canonical_team_id::text || '|' || NEW.statistic_id::text,0)
        );
        IF EXISTS (
            SELECT 1 FROM openfooty.fixture_team_statistics existing
             WHERE existing.fixture_id=NEW.fixture_id
               AND (
                   existing.team_id=v_canonical_team_id
                   OR COALESCE((
                       SELECT m.canonical_team_id FROM openfooty.team_identity_merges m
                        WHERE m.old_team_id=existing.team_id AND m.approval_status='approved'
                        LIMIT 1
                   ),existing.team_id)=v_canonical_team_id
               )
               AND existing.statistic_id=NEW.statistic_id
               AND existing.status IN ('accepted','provisional')
        ) THEN
            RAISE EXCEPTION 'active team statistic natural key already exists';
        END IF;
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER fixture_team_statistics_active_slot_guard
BEFORE INSERT ON openfooty.fixture_team_statistics
FOR EACH ROW EXECUTE FUNCTION openfooty.reject_duplicate_active_team_statistic();

-- The old promoter used evidence_id as part of the statistic identity. Keep
-- every other perimeter unchanged, but fail closed for team statistics.
DO $legacy_promoter_patch$
DECLARE
    v_definition TEXT;
    v_start INTEGER;
    v_end INTEGER;
    v_replacement TEXT := $replacement$WHEN 'team_statistic' THEN
                v_status := 'provisional';
                v_detail := 'TEAM_STATISTIC_REQUIRES_VERIFIED_CANDIDATE_GROUP';
$replacement$;
BEGIN
    SELECT pg_get_functiondef('openfooty.promote_ingestion_batch(uuid)'::regprocedure)
      INTO v_definition;
    v_start := position('WHEN ''team_statistic'' THEN' IN v_definition);
    v_end := position('WHEN ''player_statistic'' THEN' IN v_definition);
    IF v_start=0 OR v_end=0 OR v_end<=v_start THEN
        RAISE EXCEPTION 'Could not safely locate the legacy team-statistic promoter branch';
    END IF;
    v_definition := substring(v_definition FROM 1 FOR v_start-1)
                    || v_replacement
                    || substring(v_definition FROM v_end);
    EXECUTE v_definition;
END
$legacy_promoter_patch$;

CREATE FUNCTION openfooty.promote_verified_team_statistic_candidate_group(p_candidate_group_id UUID)
RETURNS TABLE(promotion_status TEXT,outcome_code TEXT,canonical_team_stat_id UUID)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE
    v_group RECORD;
    v_check RECORD;
    v_fixture_id UUID;
    v_team_id UUID;
    v_statistic_id UUID;
    v_existing_id UUID;
    v_existing_count INTEGER;
    v_existing_value_min NUMERIC;
    v_existing_value_max NUMERIC;
    v_existing_all_verified BOOLEAN;
    v_existing_key_id UUID;
    v_key TEXT;
    v_payload_hash TEXT;
    v_evidence_id UUID;
    v_batch_item_id UUID;
    v_valid_at TIMESTAMPTZ;
BEGIN
    SELECT * INTO v_group
      FROM openfooty.ingestion_candidate_groups
     WHERE candidate_group_id=p_candidate_group_id
     FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'candidate group not found'; END IF;

    IF v_group.verification_status='promoted'
       AND v_group.canonical_team_stat_id IS NOT NULL
       AND NOT EXISTS (
           SELECT 1 FROM openfooty.ingestion_candidate_group_evidence l
           JOIN openfooty.ingestion_item_observations o ON o.observation_id=l.observation_id
           WHERE l.candidate_group_id=p_candidate_group_id
             AND o.promotion_status='provisional'
       ) THEN
        RETURN QUERY SELECT 'unchanged'::text,'CANDIDATE_GROUP_ALREADY_PROMOTED'::text,v_group.canonical_team_stat_id;
        RETURN;
    END IF;

    PERFORM pg_advisory_xact_lock(hashtextextended(v_group.natural_key_sha256,0));

    SELECT * INTO v_check
      FROM openfooty.verify_team_statistic_candidate_group(p_candidate_group_id);
    IF v_check.verification_status <> 'eligible' THEN
        RETURN QUERY SELECT v_check.verification_status,v_check.verification_code,NULL::uuid;
        RETURN;
    END IF;

    SELECT entity_id INTO v_fixture_id
      FROM openfooty.canonical_entity_keys
     WHERE entity_type='fixture' AND entity_key=v_group.natural_key->>'fixture_key';
    SELECT entity_id INTO v_team_id
      FROM openfooty.canonical_entity_keys
     WHERE entity_type='team' AND entity_key=v_group.natural_key->>'team_key';

    IF v_fixture_id IS NULL OR v_team_id IS NULL THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET promotion_outcome_code='DEPENDENCY_FIXTURE_OR_TEAM_NOT_FOUND'
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'provisional'::text,'DEPENDENCY_FIXTURE_OR_TEAM_NOT_FOUND'::text,NULL::uuid;
        RETURN;
    END IF;

    SELECT COALESCE((
        SELECT m.canonical_team_id FROM openfooty.team_identity_merges m
         WHERE m.old_team_id=v_team_id AND m.approval_status='approved'
         LIMIT 1
    ),v_team_id) INTO v_team_id;

    IF NOT EXISTS (
        SELECT 1 FROM openfooty.fixtures f
         WHERE f.fixture_id=v_fixture_id
           AND (
               v_team_id IN (f.home_team_id,f.away_team_id)
               OR EXISTS (
                   SELECT 1 FROM openfooty.team_identity_merges m
                    WHERE m.old_team_id IN (f.home_team_id,f.away_team_id)
                      AND m.canonical_team_id=v_team_id
                      AND m.approval_status='approved'
               )
           )
    ) THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='conflicted',verification_code='STATISTIC_TEAM_NOT_FIXTURE_PARTICIPANT',
               promotion_outcome_code='STATISTIC_TEAM_NOT_FIXTURE_PARTICIPANT'
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'conflicted'::text,'STATISTIC_TEAM_NOT_FIXTURE_PARTICIPANT'::text,NULL::uuid;
        RETURN;
    END IF;

    SELECT statistic_id INTO v_statistic_id
      FROM openfooty.statistic_definitions
     WHERE metric_key=v_group.natural_key->>'metric_key'
       AND version=COALESCE(NULLIF(v_group.candidate_payload->>'version','')::integer,1)
       AND scope='team' AND active;
    IF v_statistic_id IS NULL THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET promotion_outcome_code='STATISTIC_DEFINITION_MISSING'
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'provisional'::text,'STATISTIC_DEFINITION_MISSING'::text,NULL::uuid;
        RETURN;
    END IF;

    -- Match the same lock used by the insert guard to serialize against any
    -- other writer that attempts to create an active row for this slot.
    PERFORM pg_advisory_xact_lock(
        hashtextextended(v_fixture_id::text || '|' || v_team_id::text || '|' || v_statistic_id::text,0)
    );

    SELECT count(*),
           min(st.team_stat_id::text)::uuid,
           min(st.numeric_value),
           max(st.numeric_value),
           bool_and(st.status='accepted' AND e.classification='verified')
      INTO v_existing_count,v_existing_id,v_existing_value_min,v_existing_value_max,v_existing_all_verified
      FROM openfooty.fixture_team_statistics st
      JOIN openfooty.evidence_records e ON e.evidence_id=st.evidence_id
     WHERE st.fixture_id=v_fixture_id
       AND st.statistic_id=v_statistic_id
       AND st.status IN ('accepted','provisional')
       AND (
           st.team_id=v_team_id
           OR EXISTS (
               SELECT 1 FROM openfooty.team_identity_merges m
                WHERE m.old_team_id=st.team_id
                  AND m.canonical_team_id=v_team_id
                  AND m.approval_status='approved'
           )
       );

    v_key := (v_group.natural_key->>'fixture_key') || '|' ||
             (v_group.natural_key->>'team_key') || '|' ||
             (v_group.natural_key->>'metric_key');
    SELECT entity_id INTO v_existing_key_id
      FROM openfooty.canonical_entity_keys
     WHERE entity_type='team_statistic' AND entity_key=v_key;

    IF v_existing_count > 1 THEN
        UPDATE openfooty.ingestion_candidate_groups
           SET verification_status='quarantined',verification_code='CANONICAL_SLOT_REQUIRES_RECONCILIATION',
               promotion_outcome_code='CANONICAL_SLOT_REQUIRES_RECONCILIATION'
         WHERE candidate_group_id=p_candidate_group_id;
        RETURN QUERY SELECT 'quarantined'::text,'CANONICAL_SLOT_REQUIRES_RECONCILIATION'::text,NULL::uuid;
        RETURN;
    ELSIF v_existing_count=1 THEN
        IF NOT COALESCE(v_existing_all_verified,false) THEN
            UPDATE openfooty.ingestion_candidate_groups
               SET verification_status='quarantined',verification_code='EXISTING_CANONICAL_SLOT_NOT_VERIFIED',
                   promotion_outcome_code='EXISTING_CANONICAL_SLOT_NOT_VERIFIED'
             WHERE candidate_group_id=p_candidate_group_id;
            RETURN QUERY SELECT 'quarantined'::text,'EXISTING_CANONICAL_SLOT_NOT_VERIFIED'::text,NULL::uuid;
            RETURN;
        ELSIF v_existing_value_min IS DISTINCT FROM v_group.normalized_numeric_value THEN
            UPDATE openfooty.ingestion_candidate_groups
               SET verification_status='conflicted',verification_code='CANONICAL_VALUE_DISAGREES',
                   promotion_outcome_code='CANONICAL_VALUE_DISAGREES'
             WHERE candidate_group_id=p_candidate_group_id;
            RETURN QUERY SELECT 'conflicted'::text,'CANONICAL_VALUE_DISAGREES'::text,NULL::uuid;
            RETURN;
        ELSIF v_existing_key_id IS NOT NULL AND v_existing_key_id<>v_existing_id THEN
            UPDATE openfooty.ingestion_candidate_groups
               SET verification_status='quarantined',verification_code='CANONICAL_KEY_POINTS_TO_DIFFERENT_ROW',
                   promotion_outcome_code='CANONICAL_KEY_POINTS_TO_DIFFERENT_ROW'
             WHERE candidate_group_id=p_candidate_group_id;
            RETURN QUERY SELECT 'quarantined'::text,'CANONICAL_KEY_POINTS_TO_DIFFERENT_ROW'::text,NULL::uuid;
            RETURN;
        ELSE
            INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
            VALUES('team_statistic',v_key,v_existing_id,
                   encode(public.digest(convert_to(jsonb_build_object('natural_key',v_group.natural_key,'numeric_value',v_group.normalized_numeric_value)::text,'UTF8'),'sha256'),'hex'))
            ON CONFLICT(entity_type,entity_key) DO NOTHING;
        END IF;
    ELSE
        IF v_existing_key_id IS NOT NULL THEN
            UPDATE openfooty.ingestion_candidate_groups
               SET verification_status='quarantined',verification_code='CANONICAL_KEY_WITHOUT_ACTIVE_SLOT',
                   promotion_outcome_code='CANONICAL_KEY_WITHOUT_ACTIVE_SLOT'
             WHERE candidate_group_id=p_candidate_group_id;
            RETURN QUERY SELECT 'quarantined'::text,'CANONICAL_KEY_WITHOUT_ACTIVE_SLOT'::text,NULL::uuid;
            RETURN;
        END IF;

        SELECT l.evidence_id,o.batch_item_id
          INTO v_evidence_id,v_batch_item_id
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.ingestion_item_observations o ON o.observation_id=l.observation_id
          JOIN openfooty.source_authority_scopes a ON a.source_id=l.source_id
          JOIN openfooty.evidence_records e ON e.evidence_id=l.evidence_id
         WHERE l.candidate_group_id=p_candidate_group_id
           AND a.perimeter='team_statistic' AND a.approval_status='approved'
           AND a.competition_key IN ('*',COALESCE(l.natural_key->>'competition_key','*'))
           AND a.season_key IN ('*',COALESCE(l.natural_key->>'season_key','*'))
           AND a.metric_key IN ('*',COALESCE(l.natural_key->>'metric_key','*'))
           AND a.valid_from <= COALESCE(e.observed_at,e.retrieved_at)
           AND (a.valid_to IS NULL OR a.valid_to >= COALESCE(e.observed_at,e.retrieved_at))
         ORDER BY CASE a.authority_role
                    WHEN 'official_primary' THEN 1
                    WHEN 'official_secondary' THEN 2
                    WHEN 'licensed_provider' THEN 3
                    ELSE 4 END,
                  l.evidence_id
         LIMIT 1;

        IF v_evidence_id IS NULL THEN
            UPDATE openfooty.ingestion_candidate_groups
               SET verification_status='quarantined',verification_code='NO_AUTHORIZED_REPRESENTATIVE_EVIDENCE',
                   promotion_outcome_code='NO_AUTHORIZED_REPRESENTATIVE_EVIDENCE'
             WHERE candidate_group_id=p_candidate_group_id;
            RETURN QUERY SELECT 'quarantined'::text,'NO_AUTHORIZED_REPRESENTATIVE_EVIDENCE'::text,NULL::uuid;
            RETURN;
        END IF;

        v_valid_at := NULLIF(v_group.candidate_payload->>'valid_at','')::timestamptz;
        INSERT INTO openfooty.fixture_team_statistics(
            fixture_id,team_id,statistic_id,evidence_id,numeric_value,valid_at,status
        )
        VALUES(v_fixture_id,v_team_id,v_statistic_id,v_evidence_id,
               v_group.normalized_numeric_value,v_valid_at,'accepted')
        RETURNING team_stat_id INTO v_existing_id;

        v_payload_hash := encode(public.digest(
            convert_to(jsonb_build_object('natural_key',v_group.natural_key,'numeric_value',v_group.normalized_numeric_value)::text,'UTF8'),
            'sha256'
        ),'hex');

        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
        VALUES('team_statistic',v_key,v_existing_id,v_payload_hash);

        INSERT INTO openfooty.canonical_change_log(
            batch_item_id,perimeter,entity_key,action,new_sha256,actor,reason
        )
        SELECT o.batch_item_id,'team_statistic',v_group.natural_key,'insert',v_payload_hash,
               'openfooty-evidence-verifier-v1',
               'Two independent authorized source lineages agree; immutable evidence digests validated'
          FROM openfooty.ingestion_candidate_group_evidence l
          JOIN openfooty.ingestion_item_observations o ON o.observation_id=l.observation_id
         WHERE l.candidate_group_id=p_candidate_group_id;
    END IF;

    UPDATE openfooty.evidence_records e
       SET classification='verified',reviewer='openfooty-evidence-verifier-v1',
           reviewed_at=now()
      FROM openfooty.ingestion_candidate_group_evidence l
     WHERE l.candidate_group_id=p_candidate_group_id
       AND e.evidence_id=l.evidence_id
       AND e.classification IN ('provisional','unknown','verified');

    UPDATE openfooty.ingestion_item_observations o
       SET promotion_status='promoted',reviewed_at=now(),
           reviewed_by='openfooty-evidence-verifier-v1',
           review_note='Two independent authorized source lineages agree; immutable evidence digests validated'
      FROM openfooty.ingestion_candidate_group_evidence l
     WHERE l.candidate_group_id=p_candidate_group_id
       AND o.observation_id=l.observation_id;

    UPDATE openfooty.ingestion_batch_items i
       SET status='accepted',outcome_code='AUTO_VERIFIED_PROMOTED',
           outcome_detail='Canonical team statistic verified and promoted from independent evidence group'
      FROM openfooty.ingestion_candidate_group_evidence l
      JOIN openfooty.ingestion_item_observations o ON o.observation_id=l.observation_id
     WHERE l.candidate_group_id=p_candidate_group_id
       AND i.batch_item_id=o.batch_item_id;

    UPDATE openfooty.ingestion_batches b
       SET status=CASE
           WHEN NOT EXISTS (
               SELECT 1 FROM openfooty.ingestion_batch_items i
                WHERE i.batch_id=b.batch_id
                  AND i.status IN ('provisional','conflicted','rejected','failed')
           ) THEN 'accepted'
           ELSE 'partial'
       END
     WHERE b.batch_id IN (
         SELECT DISTINCT i.batch_id
           FROM openfooty.ingestion_candidate_group_evidence l
           JOIN openfooty.ingestion_item_observations o ON o.observation_id=l.observation_id
           JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
          WHERE l.candidate_group_id=p_candidate_group_id
     );

    UPDATE openfooty.ingestion_candidate_groups
       SET verification_status='promoted',canonical_team_stat_id=v_existing_id,
           promotion_outcome_code=CASE WHEN v_existing_count=1 THEN 'UNCHANGED_EXISTING_VERIFIED_SLOT'
                                       ELSE 'AUTO_VERIFIED_PROMOTED' END,
           promoted_at=now()
     WHERE candidate_group_id=p_candidate_group_id;

    promotion_status := CASE WHEN v_existing_count=1 THEN 'unchanged' ELSE 'promoted' END;
    outcome_code := CASE WHEN v_existing_count=1 THEN 'UNCHANGED_EXISTING_VERIFIED_SLOT'
                         ELSE 'AUTO_VERIFIED_PROMOTED' END;
    canonical_team_stat_id := v_existing_id;
    RETURN NEXT;
END;
$function$;

REVOKE ALL ON FUNCTION openfooty.promote_verified_team_statistic_candidate_group(UUID)
FROM PUBLIC,openfooty_ingest,openfooty_ingestion_worker,openfooty_cloudflare_worker;

GRANT EXECUTE ON FUNCTION openfooty.promote_verified_team_statistic_candidate_group(UUID)
TO openfooty_owner;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('038','Use evidence-group verification and natural-key-safe team statistic promotion');

COMMIT;
