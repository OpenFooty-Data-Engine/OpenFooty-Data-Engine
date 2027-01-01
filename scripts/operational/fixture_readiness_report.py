"""Fixture-level readiness report for the next N days (read-only).

Classifies upcoming fixtures as READY, READY_WITH_APPROVED_LIMITATIONS, or
BLOCKED based on the engine's live readiness diagnostics plus supplementary
facets (player availability, unresolved statistics conflicts, strength-of-
schedule store presence).

The script only reads the database; it writes its JSON/CSV report to an output
directory and never mutates live data. Designed to be run from the OpenFooty
Data Engine repository against the operational database URL.

Usage::

    python scripts/operational/fixture_readiness_report.py \
        --database-url "$OPENFOOTY_CANONICAL_DATABASE_URL" \
        --days 7 --output-dir reports
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

READY = "READY"
READY_WITH_APPROVED_LIMITATIONS = "READY_WITH_APPROVED_LIMITATIONS"
BLOCKED = "BLOCKED"

DIAGNOSTICS_SQL = """
SELECT fixture_id, competition_key, competition_name, season_key,
       home_team_id, home_team, away_team_id, away_team,
       lifecycle_status, kickoff_utc, schedule_status,
       has_exact_kickoff, has_accepted_result,
       team_statistic_count, player_statistic_count,
       home_tactical_profile_present, away_tactical_profile_present,
       core_input_status,
       home_last10_result_matches, home_last10_stat_matches,
       away_last10_result_matches, away_last10_stat_matches
FROM openfooty.v_prediction_data_readiness_diagnostics
WHERE kickoff_utc >= %(start)s AND kickoff_utc < %(end)s
ORDER BY kickoff_utc
"""


def classify(row: dict[str, Any]) -> dict[str, Any]:
    """Classify one fixture row from the diagnostics view + supplementary
    facets. Pure function; unit-testable without a database.

    Supplementary keys expected on the row (filled by the loader):
      - recent_results: dict team_id -> count of accepted recent results
      - availability: dict team_id -> count of open availability events
      - conflicts: dict fixture_id -> unresolved team-stat conflict count
      - sos_store_materialized: bool
    """
    reasons: list[str] = []
    core = row.get("core_input_status") or ""
    home, away = row.get("home_team_id"), row.get("away_team_id")
    recent = row.get("recent_results") or {}
    avail = row.get("availability") or {}
    conflicts = row.get("conflicts") or {}
    fid = row.get("fixture_id")

    if not row.get("has_exact_kickoff") or row.get("kickoff_utc") is None:
        reasons.append("no exact kickoff time")
    sched = row.get("schedule_status")
    if sched and sched not in ("scheduled", "confirmed"):
        reasons.append(f"schedule_status={sched}")
    for tid, side in ((home, "home"), (away, "away")):
        if tid is not None and recent.get(tid, 0) < 10:
            reasons.append(f"{side}: only {recent.get(tid, 0)} recent accepted results (<10)")
        if row.get(f"{side}_tactical_profile_present") is False:
            reasons.append(f"{side}: no tactical profile")
    if fid is not None and conflicts.get(fid, 0) > 0:
        reasons.append(f"{conflicts[fid]} unresolved stat conflict(s)")
    if core and core not in ("", "core_inputs_present"):
        label = {
            "missing_exact_kickoff": "missing exact kickoff",
            "insufficient_recent_history": "insufficient last-10 history",
            "insufficient_recent_statistics": "insufficient recent statistics",
            "missing_tactical_profile": "missing tactical profile",
        }.get(core, core)
        if label not in reasons and not any(label.split()[0] in r for r in reasons):
            reasons.append(label)

    approved: list[str] = []
    if (home not in avail or away not in avail or
            avail.get(home, 0) == 0 or avail.get(away, 0) == 0):
        approved.append("player availability absent for one/both sides -> approved neutral 5% treatment")
    if not row.get("sos_store_materialized", True):
        approved.append("strength-of-schedule store not materialized (15% slice relies on derived data)")

    if reasons:
        return {"status": BLOCKED, "blocked_reason": "; ".join(sorted(set(reasons))),
                "approved_limitations": ""}
    if approved:
        return {"status": READY_WITH_APPROVED_LIMITATIONS, "blocked_reason": "",
                "approved_limitations": "; ".join(sorted(set(approved)))}
    return {"status": READY, "blocked_reason": "", "approved_limitations": ""}


def load_rows(url: str, start: datetime, end: datetime, conn) -> list[dict[str, Any]]:
    cur = conn.cursor()
    cur.execute(DIAGNOSTICS_SQL, {"start": start, "end": end})
    rows = [dict(zip([d.name for d in cur.description], r)) for r in cur.fetchall()]

    cur.execute(
        """
        SELECT v.team_id, count(DISTINCT v.fixture_id) AS n
        FROM (
            SELECT f.home_team_id AS team_id, f.fixture_id
            FROM openfooty.fixtures f
            JOIN openfooty.v_prediction_fixtures vf ON vf.fixture_id = f.fixture_id
            WHERE vf.kickoff_utc < %s
            UNION ALL
            SELECT f.away_team_id AS team_id, f.fixture_id
            FROM openfooty.fixtures f
            JOIN openfooty.v_prediction_fixtures vf ON vf.fixture_id = f.fixture_id
            WHERE vf.kickoff_utc < %s
        ) v
        JOIN openfooty.fixture_results r
          ON r.fixture_id = v.fixture_id AND r.status = 'accepted'
         AND r.superseded_at IS NULL
        GROUP BY v.team_id
        """, (start, start))
    recent = {r[0]: r[1] for r in cur.fetchall()}

    cur.execute(
        "SELECT team_id, count(*) FROM openfooty.availability_events "
        "WHERE valid_to IS NULL OR valid_to > %s GROUP BY team_id", (start,))
    avail = {r[0]: r[1] for r in cur.fetchall()}

    cur.execute(
        "SELECT fixture_id, count(*) FROM openfooty.v_prediction_team_statistics_conflicts "
        "GROUP BY fixture_id")
    conflicts = {r[0]: r[1] for r in cur.fetchall()}

    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='openfooty' "
                "AND (tablename ILIKE '%strength%' OR tablename ILIKE '%sos%')")
    sos_materialized = bool(cur.fetchall())

    for row in rows:
        row["recent_results"] = recent
        row["availability"] = avail
        row["conflicts"] = conflicts
        row["sos_store_materialized"] = sos_materialized
    return rows


def main(argv: list[str] | None = None) -> int:
    # psycopg is an optional `database` extra; importing it inside main keeps
    # the module importable in CI environments that only run the unit tests.
    import psycopg  # noqa: PLC0415

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--output-dir", default="reports")
    args = parser.parse_args(argv)

    start = datetime.now(timezone.utc)
    end = start + timedelta(days=args.days)
    conn = psycopg.connect(args.database_url)
    conn.read_only = True
    try:
        rows = load_rows(args.database_url, start, end, conn)
    finally:
        conn.close()

    classified = []
    for row in rows:
        out = classify(row)
        classified.append({
            "fixture_id": str(row["fixture_id"]),
            "competition": row["competition_name"],
            "season": row["season_key"],
            "home_team": row["home_team"],
            "away_team": row["away_team"],
            "kickoff_utc": row["kickoff_utc"].isoformat() if row["kickoff_utc"] else None,
            "schedule_status": row["schedule_status"],
            "status": out["status"],
            "blocked_reason": out["blocked_reason"],
            "approved_limitations": out["approved_limitations"],
            "core_input_status": row["core_input_status"],
            "home_last10_results": row["home_last10_result_matches"],
            "away_last10_results": row["away_last10_result_matches"],
        })

    counts = {s: sum(1 for x in classified if x["status"] == s) for s in
              (READY, READY_WITH_APPROVED_LIMITATIONS, BLOCKED)}
    report = {
        "generated_at_utc": start.isoformat(),
        "window_utc": {"from": start.isoformat(), "to": end.isoformat()},
        "fixture_count": len(classified),
        "classification": counts,
        "global_caveats": (["strength-of-schedule store is not materialized"]
                           if not any(r.get("sos_store_materialized") for r in rows) else []),
        "blocked_fixture_ids": [x["fixture_id"] for x in classified if x["status"] == BLOCKED],
        "fixtures": classified,
    }

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "fixture_readiness_report.json"
    csv_path = out_dir / "fixture_readiness_report.csv"
    json_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(classified[0]) if classified else ["fixture_id"])
        writer.writeheader()
        writer.writerows(classified)
    print(json.dumps({"fixtures": len(classified), "classification": counts,
                      "json": str(json_path), "csv": str(csv_path)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())