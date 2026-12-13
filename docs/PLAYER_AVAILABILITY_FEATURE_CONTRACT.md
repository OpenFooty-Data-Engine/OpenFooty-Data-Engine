# Player-availability feature contract

**Feature version:** `fpl-pre-match-availability-observations-v1`  
**Status:** descriptive observations only; team-impact score not implemented  
**Source:** official public Fantasy Premier League bootstrap snapshot  
**Competition coverage:** English Premier League only (`eng.1`)

## Temporal and identity rules

- Select the latest integrity-verified snapshot retrieved strictly before the target fixture kickoff.
- Preserve snapshot ID, payload SHA-256, snapshot SHA-256, retrieval time and age at kickoff.
- The caller may supply a freshness threshold. The implementation does not invent one.
- Require exact target fixture identity and canonical-to-FPL team mapping. Unsupported competitions remain explicitly unsupported rather than being imputed.
- Reject duplicate player/team IDs, unmapped player teams, unknown status/chance codes, future-dated news timestamps and invalid season minutes/starts.

## Observed fields

The aggregate observation retains, by team:
- Player counts by availability status and position/status.
- Chance-of-playing distributions for this and the next round, including explicit null counts.
- News timestamp coverage.
- Season minutes and starts by availability status.
- Season minutes and starts grouped by next-round chance, plus position-by-chance breakdowns.
- Missing season minutes, starts, chance and news-timestamp counts.

No player names or free-text news are emitted in aggregate reports. Position and anonymous provider IDs remain source-derived fields; public reports should use aggregate output only.

## Interpretation boundary

Season minutes and starts are historical role/context proxies, not a validated measure of player quality or expected contribution in the target fixture. Chance-of-playing values are provider observations, not guarantees. Null chance values remain null; the implementation does not infer a probability from status labels.

The grouped minute/start totals added on 26 November 2026 are diagnostic context intended to support later feature research. They are **not** an expected-minutes calculation, player-value score, team-impact score, or prediction input by themselves.

## Model boundary

- The original player-availability weight remains 5%.
- No availability score is emitted or applied.
- No missing-value imputation or missing-component weight renormalization is allowed.
- A team-impact formula requires appropriate pre-kickoff historical observations and independent outcome validation/calibration before the unified feature record can mark this component complete.
- The current FPL bootstrap snapshot is not a historical availability archive. Do not use present-day player status to reconstruct past fixtures or train historical predictions.
