-- 055: enforce a single accepted, non-superseded result per fixture.

-- Phase B discovered a small set of fixtures with two accepted evidence rows
-- (identical score, recorded seconds apart) that v_prediction_results surfaced
-- as duplicates; the backtest runner deduped deterministically (first-recorded)
-- as a stopgap. The residual duplicates were since reconciled and the live
-- dataset currently holds zero such rows, but nothing at the storage layer
-- prevents a concurrency or replay race (existence preflight and the promote
-- insert are not atomic) from recreating them. This partial unique index makes
-- the invariant "at most one accepted, non-superseded result per fixture" hold
-- atomically, so the defect cannot recur. Result supersession marks the prior
-- row superseded, which falls outside the partial predicate and is unaffected.
BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx
  ON openfooty.fixture_results (fixture_id)
  WHERE status = 'accepted' AND superseded_at IS NULL;

COMMIT;