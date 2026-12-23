-- Run after migration 039 on the isolated development branch.
-- Verifies the verifier can filter scopes but cannot alter the authority boundary.
DO $test$
BEGIN
    IF NOT has_table_privilege(
        'openfooty_evidence_verifier',
        'openfooty.source_authority_scopes',
        'SELECT'
    ) THEN
        RAISE EXCEPTION 'Verifier cannot read approved source scopes';
    END IF;

    IF has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','INSERT')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','UPDATE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','DELETE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','TRUNCATE')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','REFERENCES')
       OR has_table_privilege('openfooty_evidence_verifier','openfooty.source_authority_scopes','TRIGGER') THEN
        RAISE EXCEPTION 'Verifier has more than read-only scope access';
    END IF;
END
$test$;
