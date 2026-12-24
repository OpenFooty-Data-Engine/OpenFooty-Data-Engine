# OpenFooty independent internet-discovery Worker

This Worker is intended to perform its own public-web search and retrieval on a 15-minute Cron schedule. It does not consume GitHub Actions artifacts, CSV uploads, or discoveries handed over by another collector.

## Current implementation scope

Each run follows the same five-stage population loop:

1. Read exact unfinished fixture targets and active source records from DEV Neon.
2. Search multiple public search engines in parallel for the specific fixture, exact kickoff date and competition; discard generic source homepages before fetching.
3. Resolve result URLs to registered source records (including safe www aliases and path-scoped API hosts), fetch the source page, follow redirects only while the final URL remains a registered source, and extract structured match evidence.
4. Stage and promote the evidence through the narrow `save_worker_discovery_batch` database function.
5. Read the canonical result/schedule/fixture tables back through `verify_worker_discovery_batch`; count a row as saved only when the canonical table confirms the expected value.

The parser handles schema.org `SportsEvent` JSON-LD, ESPN scoreboard JSON and ordinary official match pages with visible full-time score text. It uses canonical, date-valid team aliases from DEV Neon and requires the match date to agree with the target kickoff before accepting a text-extracted result. It searches all successful search engines and combines trusted URLs instead of accepting only the first engine response. Result queries include both ISO and day-month-year kickoff dates, and the Worker logs candidate URLs for diagnosis. It permits up to 1.5 MB of direct source content. If a registered public page itself returns successfully but exceeds that limit, the Worker may use Jina Reader's direct-render mode to convert that already-accessible page to bounded text; it does not use Reader to bypass a source block or access control.

Result records use the canonical `regulation`, `extra_time` or `penalties` basis from the source status. Ambiguous visible-text knockout scores are left unpopulated rather than mislabeled as regulation. The Worker currently auto-populates fixture schedules, full-time results, and newly discovered fixtures. When search engines return no match-specific page, it also tries a bounded direct ESPN scoreboard lookup for the seven league scopes already qualified by the repository's ESPN adapter, then fetches the event-specific `summary?event=` endpoint as the stored evidence record so two fixtures on the same scoreboard never collide on the evidence URL/content hash (Premier League, Ligue 1, Primeira Liga, Segunda División, Serie B, Bundesliga and UEFA Champions League). This is a fallback, not a replacement for a more authoritative official match page. It does not yet claim that team statistics, player statistics, availability or tactical profiles are collected. Those remain explicit uncompleted data perimeters and require schema-aware source adapters before they can count as complete.

## Search and evidence safeguards

- Only active registered HTTPS source origins/path scopes are eligible for evidence.
- A redirect leaving a registered source is rejected.
- A page being found is not sufficient: the source page must be fetched and the correct home/away fixture identities must match.
- A record is counted as saved only after a post-write read confirms it in its canonical table.
- Conflicts, missing values, unsupported formats and unresolved identities remain unpopulated.
- Eight target fixtures, eight search queries across three search engines, eight page fetches including at most four direct ESPN fallbacks, ten staged items maximum per run; the bounded budget leaves room for oversized-page rendering and database verification within Cloudflare's free subrequest ceiling.
- When fixture/kickoff/result targets are exhausted, discovery of new fixtures may proceed even if separate statistics/tactics/player-data gaps remain. Those gaps are reported rather than used as a deadlock gate.

`migrations/050_worker_canonical_write_verification.sql` adds the read-back verification function and must be applied to the DEV Neon branch before deploying this Worker version.
## DEV setup

- Hyperdrive binding uses the existing DEV-only verifier connection.
- Ensure migrations 044, 050, 051 and 052 are applied to the DEV branch before deploying (044 provides discovery/write helpers; 050/052 provide canonical read-back verification; 051 provides kickoff dates and unambiguous team aliases).
- Deploy only to the DEV Cloudflare account/Worker.
- Add `DISCOVERY_RUN_TOKEN` only if authenticated manual diagnostics are needed. Cron does not depend on it.
- Do not configure production credentials or deploy to production as part of this change.

## Completion criteria

This Worker is not considered complete until an actual scheduled or authenticated run demonstrates non-zero independent search and page-fetch metrics, at least one evidence-backed candidate staged in Neon, and a subsequent independent verification/promotion path for each supported data perimeter. A staged provisional observation is not canonical data.
