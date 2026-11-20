# Schedule snapshot freshness comparison

The `openfooty schedule-diff` command compares two locally captured JSON schedule responses. It is offline: it never contacts SportsAPI Pro or any other provider.

## Example

After extracting two qualification artifacts into separate directories:

```bash
openfooty schedule-diff \
  evidence/run-a/sportsapipro_next_day_schedule.raw \
  evidence/run-b/sportsapipro_next_day_schedule.raw \
  --requested-date-utc 2026-11-21 \
  --previous-captured-at-utc 2026-11-20T10:00:00Z \
  --current-captured-at-utc 2026-11-20T16:00:00Z \
  --output diagnostics/schedule_diff_2026-11-21.json
```

The command reports:
- Newly appearing and missing event IDs.
- Kickoff timestamp changes.
- Status changes, including postponed/cancelled transitions.
- Home/away team identity changes.
- Duplicate IDs, missing IDs and malformed rows in each snapshot.
- Current status counts and capture timestamps supplied by the operator.

## Interpretation

A missing event is not automatically a cancellation. It may result from pagination, query-window changes or a provider correction. A status transition is reported as observed and is never inferred. Compare snapshots for the same requested schedule date and equivalent page/query scope.

Use the command on two artifacts from separate runs to quantify temporal changes. The current tool provides the comparison engine; repeated scheduled snapshots still need to be captured and retained before a freshness rate or update-latency claim can be made.

The command does not promote fixtures, change source permissions, or authorize prediction use.


## Automated low-quota snapshots

The `SportsAPI Pro schedule freshness monitor` workflow runs at 06:00 and 18:00 UTC each day. It is controlled by both the global master switch and the `sportsapipro` source switch; OFF produces a machine-readable skip record and zero provider requests.

The scheduled workflow uses `--sampled-schedule-pages`, which fetches page 1, page 2 and the reported final page rather than every intermediate page. For a schedule with more than two pages this is six requests per run: the existing search and adjacent-date probes, page 1, page 2 and the final page. The requests remain spaced by at least 6.1 seconds. At two scheduled runs per day, the expected maximum is about 12 requests/day, well below the documented 100-request Free-tier daily limit.

The workflow retains private Actions artifacts for 14 days and compares only when the previous and current snapshots target the same requested UTC date. The first capture of a new date is marked as a baseline; the second same-day capture produces a change report. This sampled freshness monitor does not replace the full 27-page pagination audit.
