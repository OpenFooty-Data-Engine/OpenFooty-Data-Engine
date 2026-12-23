-- OpenFooty migration 039: let the evidence verifier read approved source scopes.
--
-- The verifier must filter its bounded fetch queue before network access. Without
-- this read-only permission, unrelated provisional observations can consume the
-- queue and starve evidence that is actually within an approved scope.
--
-- Applied to the isolated development branch after confirming migration 038
-- exists and migration 039 does not. Production is explicitly out of scope.
-- Repository history reconciliation in issue #1408 remains open; this new
-- forward migration does not reconstruct or rewrite any historical version.

BEGIN;

DO $preflight$
DECLARE
    v_role_oid OID;
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM openfooty.schema_migrations WHERE version='038'
    ) THEN
        RAISE EXCEPTION 'Migration 039 requires migration 038 to be applied first';
    END IF;

    SELECT oid INTO v_role_oid
      FROM pg_catalog.pg_roles
     WHERE rolname='openfooty_evidence_verifier';

    IF v_role_oid IS NULL THEN
        RAISE EXCEPTION 'Dedicated openfooty_evidence_verifier role is missing';
    END IF;

    IF EXISTS (
        SELECT 1 FROM pg_catalog.pg_auth_members
         WHERE member=v_role_oid
    ) THEN
        RAISE EXCEPTION 'Verifier role must not inherit privileges through role membership';
    END IF;
END
$preflight$;

REVOKE ALL ON TABLE openfooty.source_authority_scopes
FROM openfooty_evidence_verifier;

GRANT SELECT ON TABLE openfooty.source_authority_scopes
TO openfooty_evidence_verifier;

DO $permission_check$
BEGIN
    IF NOT has_table_privilege(
        'openfooty_evidence_verifier',
        'openfooty.source_authority_scopes',
        'SELECT'
    ) THEN
        RAISE EXCEPTION 'Verifier role is missing required read-only scope access';
    END IF;

    IF has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','INSERT')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','UPDATE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','DELETE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','TRUNCATE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','REFERENCES')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','TRIGGER') THEN
        RAISE EXCEPTION 'Verifier role has unexpected write or DDL-related scope privileges';
    END IF;
END
$permission_check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('039','Grant verifier read-only access to approved source scopes');

COMMIT;
