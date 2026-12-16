# Evidence-first completion

The completion pipeline no longer depends on Google Search grounding. Evidence
discovery and evidence interpretation are separate jobs.

## Flow

1. The canonical queue identifies a missing, unverified or conflicting field.
2. `openfooty discover-evidence` reads `config/evidence_sources.json`, finds
   candidate pages from registered official sitemaps and feeds, fetches them
   under the existing robots-aware public extractor, and stores the raw page.
3. Discovery extracts quotable passages and assigns each one an `evidence_id`.
4. The completion worker receives the queue item with its supplied evidence.
5. Gemini is called through ordinary `generateContent` with no search tool. It
   may only return an `evidence_id` from the supplied list and a value.
6. Cloudflare Workers AI, Kilo and OpenRouter are explicit free fallbacks. If
   none is configured or available, the worker abstains.
7. Deterministic code checks the evidence ID, supplied URL, supplied quote,
   field domain, lifecycle vocabulary and conflict adjudication.
8. The existing candidate validation, independent evidence verification and
   promotion gates decide whether anything may be promoted.

The model is never allowed to return its own URL or quote. A returned
`source_url` or `quoted_evidence` that differs from the supplied evidence is
rejected.

## Zero-cost policy

- No paid search API is used.
- Google Search grounding is not requested.
- Gemini is limited to the models in `GEMINI_FREE_MODELS`.
- Cloudflare, Kilo and OpenRouter are used only when their zero-cost
  attestation and free-model allowlist are configured.
- OpenRouter requests pin `allow_fallbacks: false` and require a `:free` model.
- An unconfigured provider is skipped, never replaced by a paid route.
- Source request budgets and the existing investigation budget bound each run.

## Source registry

`config/evidence_sources.json` records the source category, hosts, trusted
fields, authority, independence group, sitemap/feed URLs and request budget.
Sitemaps and RSS feeds are discovery indexes; the cited page remains the
evidence. Historical sources such as Wikidata and the Internet Archive are
marked `historical_only` and are not treated as current-fixture substitutes.

## Acceptance test

Disable Google Search grounding, remove the Gemini key, and run the worker with
a queue item that has supplied evidence. A configured free fallback can produce
a candidate; with no model configured the worker must abstain. In both cases the
candidate's URL and quote come from the engine's evidence bundle, not from the
model.
