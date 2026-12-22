-- 033: remove retired layers that are not part of the ChatGPT → Neon → Prediction App flow.
-- The source eligibility table and the operational metadata registries are no longer used.
DROP TABLE IF EXISTS openfooty.source_model_eligibility;
DROP TABLE IF EXISTS public.diagnostic_reports;
DROP TABLE IF EXISTS public.collection_runs;
DROP TABLE IF EXISTS public.backup_archives;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('033', 'Remove retired source eligibility and operational metadata objects')
ON CONFLICT (version) DO UPDATE
SET description = EXCLUDED.description;
