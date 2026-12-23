import test from "node:test";
import assert from "node:assert/strict";
import { createWorker } from "./index.js";

const packet = {
  batch_id: "123e4567-e89b-42d3-a456-426614174000",
  items: [{
    item_key: "result-1", perimeter: "result",
    natural_key: { fixture_key: "fixture-1", result_basis: "regulation" },
    candidate_payload: { home_score: 2, away_score: 1 },
    evidence: { source_id: "123e4567-e89b-42d3-a456-426614174001", source_url: "https://example.org/match/1", content: "Official match report confirms full-time score 2-1.", method_version: "official-report-v1" }
  }]
};
const env = { OPENFOOTY_INGEST_TOKEN: "test-secret", HYPERDRIVE: { connectionString: "postgres://test" } };
const req = (body = packet, auth = "Bearer test-secret") => new Request("https://worker.test/v1/ingest/batches", { method: "POST", headers: { authorization: auth, "content-type": "application/json" }, body: JSON.stringify(body) });

test("health endpoint returns staging-only status", async () => {
  const response = await createWorker().fetch(new Request("https://worker.test/healthz"), {});
  assert.equal(response.status, 200);
  assert.equal((await response.json()).mode, "staging-only");
});
test("rejects unauthenticated callers before connecting", async () => {
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  assert.equal((await worker.fetch(req(packet, ""), env)).status, 401);
});
test("rejects batches larger than ten before connecting", async () => {
  const body = { ...packet, items: Array.from({ length: 11 }, (_, i) => ({ ...packet.items[0], item_key: "item-" + i })) };
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  const response = await worker.fetch(req(body), env);
  assert.equal(response.status, 400);
  assert.match((await response.json()).detail, /between 1 and 10/);
});
test("rejects non-HTTPS evidence", async () => {
  const body = structuredClone(packet);
  body.items[0].evidence.source_url = "http://example.org/match/1";
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  assert.equal((await worker.fetch(req(body), env)).status, 400);
});
test("calls staging only and reports provisional status", async () => {
  let query, params, jsonValue;
  const worker = createWorker({ connect: () => ({ json: value => { jsonValue = structuredClone(value); return { __jsonb: value }; }, unsafe: async (q, p) => { query = q; params = p; return [{ batch_id: packet.batch_id, staged_items: 1, batch_status: "partial" }]; }, end: async () => {} }) });
  const response = await worker.fetch(req(), env);
  assert.equal(response.status, 202);
  assert.match(query, /stage_ai_ingestion_batch/);
  assert.doesNotMatch(query, /promote_/);
  assert.equal(params[0], packet.batch_id);
  assert.deepEqual(jsonValue, packet.items);
  assert.deepEqual(params[1], { __jsonb: packet.items });
  const body = await response.json();
  assert.equal(body.evidence_classification, "provisional");
  assert.equal(body.canonical_promotion, false);
});

test("logs safe database diagnostic metadata without exposing error messages", async () => {
  const entries = [];
  const logger = { error: (...args) => entries.push(args) };
  const dbError = Object.assign(new Error("sensitive parameter value must not be logged"), {
    code: "23505", severity: "ERROR", constraint: "evidence_records_unique",
    table: "evidence_records", detail: "private detail must not be logged"
  });
  const worker = createWorker({
    logger,
    connect: () => ({ json: value => ({ __jsonb: value }), unsafe: async () => { throw dbError; }, end: async () => {} })
  });
  const response = await worker.fetch(req(), env);
  assert.equal(response.status, 502);
  assert.equal((await response.json()).error, "staging_failed");
  assert.equal(entries.length, 1);
  assert.equal(entries[0][0], "openfooty-neon-ingest staging database failure");
  assert.deepEqual(entries[0][1], {
    code: "23505", severity: "ERROR", constraint: "evidence_records_unique", table: "evidence_records",
    reason: "database_rejected_batch"
  });
  assert.doesNotMatch(JSON.stringify(entries), /sensitive parameter|private detail/);
});

test("maps known staging function failures to safe reason categories", async () => {
  const entries = [];
  const logger = { error: (...args) => entries.push(args) };
  const worker = createWorker({
    logger,
    connect: () => ({ json: value => ({ __jsonb: value }), unsafe: async () => { throw new Error("unknown or inactive evidence source"); }, end: async () => {} })
  });
  const response = await worker.fetch(req(), env);
  assert.equal(response.status, 502);
  assert.equal(entries[0][1].reason, "unknown_or_inactive_source");
  assert.doesNotMatch(JSON.stringify(entries), /unknown or inactive evidence source/);
});

test("requires a source quote and matching numeric claim for team statistics", async () => {
  const body = structuredClone(packet);
  body.items[0].perimeter = "team_statistic";
  body.items[0].natural_key = { fixture_key: "fixture-1", team_key: "team-1", metric_key: "shots" };
  body.items[0].candidate_payload = { numeric_value: 12 };
  body.items[0].evidence.structured_claim = { numeric_value: 12, quote: "The home team recorded 12 total shots." };
  const worker = createWorker({ connect: () => ({
    json: value => ({ __jsonb: value }),
    unsafe: async () => [{ batch_id: body.batch_id, staged_items: 1, batch_status: "partial" }],
    end: async () => {}
  }) });
  assert.equal((await worker.fetch(req(body), env)).status, 202);
});

test("rejects team statistic claims without a quote or with a mismatched value", async () => {
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  const missingQuote = structuredClone(packet);
  missingQuote.items[0].perimeter = "team_statistic";
  missingQuote.items[0].natural_key = { fixture_key: "fixture-1", team_key: "team-1", metric_key: "shots" };
  missingQuote.items[0].candidate_payload = { numeric_value: 12 };
  missingQuote.items[0].evidence.structured_claim = { numeric_value: 12 };
  const missingResponse = await worker.fetch(req(missingQuote), env);
  assert.equal(missingResponse.status, 400);
  assert.match((await missingResponse.json()).detail, /quote/);

  const mismatched = structuredClone(missingQuote);
  mismatched.items[0].evidence.structured_claim = { numeric_value: 13, quote: "The home team recorded 13 total shots." };
  const mismatchResponse = await worker.fetch(req(mismatched), env);
  assert.equal(mismatchResponse.status, 400);
  assert.match((await mismatchResponse.json()).detail, /candidate value for this team/);
});


test("accepts concise tabular quotes and resolves the value for the matching team side", async () => {
  const body = structuredClone(packet);
  body.items[0].perimeter = "team_statistic";
  body.items[0].natural_key = { fixture_key: "fixture-1", team_key: "middlesbrough", metric_key: "yellow_cards" };
  body.items[0].candidate_payload = { numeric_value: 1 };
  body.items[0].evidence.structured_claim = {
    home_team_key: "middlesbrough", away_team_key: "millwall",
    home_value: 1, away_value: 1, numeric_value: 1,
    quote: "1 Yellow cards 1"
  };
  const worker = createWorker({ connect: () => ({
    json: value => ({ __jsonb: value }),
    unsafe: async () => [{ batch_id: body.batch_id, staged_items: 1, batch_status: "partial" }],
    end: async () => {}
  }) });
  const response = await worker.fetch(req(body), env);
  assert.equal(response.status, 202);

  const away = structuredClone(body);
  away.batch_id = "123e4567-e89b-42d3-a456-426614174002";
  away.items[0].natural_key.team_key = "away";
  away.items[0].candidate_payload.numeric_value = 8;
  away.items[0].evidence.structured_claim = {
    home_team_key: "home", away_team_key: "away",
    home_value: 3, away_value: 8, numeric_value: 3,
    quote: "Home recorded 3 and away recorded 8 yellow cards in this match."
  };
  const awayResponse = await worker.fetch(req(away), env);
  assert.equal(awayResponse.status, 202, "the away-side value must be selected from away_value");
});

test("rejects a paired claim when the natural team key matches neither side value", async () => {
  const body = structuredClone(packet);
  body.items[0].perimeter = "team_statistic";
  body.items[0].natural_key = { fixture_key: "fixture-1", team_key: "away", metric_key: "yellow_cards" };
  body.items[0].candidate_payload = { numeric_value: 3 };
  body.items[0].evidence.structured_claim = {
    home_team_key: "home", away_team_key: "away",
    home_value: 3, away_value: 8, numeric_value: 3,
    quote: "Home recorded 3 and away recorded 8 yellow cards in this match."
  };
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  const response = await worker.fetch(req(body), env);
  assert.equal(response.status, 400);
  assert.match((await response.json()).detail, /candidate value for this team/);
});

test("rejects a numeric substring instead of an exact numeric token", async () => {
  const body = structuredClone(packet);
  body.items[0].perimeter = "team_statistic";
  body.items[0].natural_key = { fixture_key: "fixture-1", team_key: "team-1", metric_key: "shots" };
  body.items[0].candidate_payload = { numeric_value: 1 };
  body.items[0].evidence.structured_claim = {
    numeric_value: 1,
    quote: "The home team recorded 10 total shots."
  };
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  const response = await worker.fetch(req(body), env);
  assert.equal(response.status, 400);
  assert.match((await response.json()).detail, /exact numeric token/);
});

test("rejects source URLs that the verifier cannot safely fetch", async () => {
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  for (const sourceUrl of [
    "https://example.org:8443/match/1",
    "https://127.0.0.1/match/1",
    "https://[::1]/match/1",
    "https://localhost/match/1",
    "https://service.localhost/match/1"
  ]) {
    const body = structuredClone(packet);
    body.items[0].evidence.source_url = sourceUrl;
    const response = await worker.fetch(req(body), env);
    assert.equal(response.status, 400, sourceUrl);
    assert.match((await response.json()).detail, /source_url/);
  }
});

test("bounds streamed request bodies before buffering the complete payload", async () => {
  const worker = createWorker({ connect: () => { throw Error("must not connect"); } });
  const stream = new ReadableStream({
    start(controller) {
      controller.enqueue(new Uint8Array(1_000_001));
      controller.close();
    }
  });
  const request = new Request("https://worker.test/v1/ingest/batches", {
    method: "POST",
    headers: { authorization: "Bearer test-secret", "content-type": "application/json" },
    body: stream,
    duplex: "half"
  });
  const response = await worker.fetch(request, env);
  assert.equal(response.status, 413);
  assert.equal((await response.json()).error, "request_too_large");
});
