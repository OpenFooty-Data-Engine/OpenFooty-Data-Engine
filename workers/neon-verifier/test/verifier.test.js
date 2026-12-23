import test from "node:test";
import assert from "node:assert/strict";
import { createVerifierWorker } from "../src/index.js";

function mockSql({ pending = [], groups = [], schemaReady = true, onUnsafe = () => [] } = {}) {
  const calls = [];
  return {
    calls,
    unsafe: async (query, params) => {
      calls.push({ query, params });
      if (query.includes("FROM openfooty.schema_migrations")) return [{
        migration_applied: schemaReady,
        attestation_table_exists: schemaReady,
        numeric_token_function_exists: schemaReady,
        numeric_token_function_executable: schemaReady
      }];
      return onUnsafe(query, params, calls) ?? [];
    },
    end: async () => {}
  };
}

test("scheduled verifier fetches only same registered HTTPS host and attests source quote", async () => {
  const sql = mockSql({
    onUnsafe: (query) => {
      if (query.includes("FROM openfooty.ingestion_item_observations")) return [{
        observation_id: "obs-1", evidence_id: "ev-1",
        candidate_payload: { numeric_value: 12 },
        structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
        source_url: "https://stats.example.test/match/1",
        base_url: "https://stats.example.test",
        is_attested: false, is_registered: false
      }];
      if (query.includes("attest_team_statistic_source_fetch")) return [{ attest_team_statistic_source_fetch: "ev-1" }];
      if (query.includes("register_team_statistic_candidate")) return [{ candidate_group_id: "group-1" }];
      if (query.includes("FROM openfooty.ingestion_candidate_groups")) return [];
      if (query.includes("promote_verified_team_statistic_candidate_group")) return [{ promotion_status: "promoted" }];
      return [];
    }
  });
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async url => new Response("The home side recorded 12 shots in the match.", {
      status: 200, headers: { "content-type": "text/plain" }
    }),
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(sql.calls.filter(x => x.query.includes("attest_team_statistic_source_fetch")).length, 1);
  assert.equal(sql.calls.filter(x => x.query.includes("register_team_statistic_candidate")).length, 1);
  assert.equal(sql.calls.filter(x => x.query.includes("promote_verified_team_statistic_candidate_group")).length, 1);
  const retryQuery = sql.calls.find(x => x.query.includes("FROM openfooty.ingestion_candidate_groups"));
  assert.equal(retryQuery.params[0], 39, "retry work should fit inside the 40-group total run cap");
  assert.match(retryQuery.query, /verified_at IS NULL OR verified_at <= now\(\)-interval '6 hours'/);
  assert.match(retryQuery.query, /ORDER BY COALESCE\(verified_at,created_at\)/);
  assert.match(retryQuery.query, /verification_status='quarantined'\s+AND \(verified_at IS NULL OR verified_at < now\(\)-interval '6 hours'\)/);
  assert.doesNotMatch(retryQuery.query, /14 days/);
});

test("scheduled verifier rejects a numeric substring that is not the claimed value", async () => {
  const sql = mockSql({
    onUnsafe: query => query.includes("FROM openfooty.ingestion_item_observations") ? [{
      observation_id: "obs-number-token", evidence_id: "ev-number-token",
      candidate_payload: { numeric_value: 1 },
      structured_claim: { numeric_value: 1, quote: "The team recorded 10 shots in the match." },
      source_url: "https://stats.example.test/match/number-token",
      base_url: "https://stats.example.test",
      is_attested: false, is_registered: false
    }] : []
  });
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => new Response("The team recorded 10 shots in the match.", {
      status: 200, headers: { "content-type": "text/plain" }
    }),
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(sql.calls.some(x => x.query.includes("attest_team_statistic_source_fetch")), false);
  assert.equal(sql.calls.some(x =>
    x.query.includes("record_source_fetch_failure") &&
    x.params[1] === "quote_does_not_contain_candidate_value"
  ), true);
  assert.equal(sql.calls.some(x => x.query.includes("register_team_statistic_candidate")), false);
});

test("scheduled verifier refuses a source URL outside its registered base path", async () => {
  const sql = mockSql({
    onUnsafe: (query) => query.includes("FROM openfooty.ingestion_item_observations") ? [{
      observation_id: "obs-2", evidence_id: "ev-2",
      candidate_payload: { numeric_value: 12 },
      structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
      source_url: "https://other.example.test/match/1",
      base_url: "https://stats.example.test",
      is_attested: false, is_registered: false
    }] : []
  });
  let fetchCount = 0;
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => { fetchCount += 1; return new Response("unused"); },
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(fetchCount, 0);
  assert.equal(sql.calls.some(x => x.query.includes("attest_team_statistic_source_fetch")), false);
  assert.equal(sql.calls.some(x => x.query.includes("record_source_fetch_failure") && x.params[1] === "source_host_not_registered"), true);
});

test("scheduled verifier follows bounded same-origin redirects and refuses cross-origin redirects", async () => {
  const sql = mockSql({
    onUnsafe: (query) => {
      if (query.includes("FROM openfooty.ingestion_item_observations")) return [{
        observation_id: "obs-3", evidence_id: "ev-3",
        candidate_payload: { numeric_value: 12 },
        structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
        source_url: "https://stats.example.test/match/1",
        base_url: "https://stats.example.test",
        is_attested: false, is_registered: false
      }];
      if (query.includes("attest_team_statistic_source_fetch")) return [{ attest_team_statistic_source_fetch: "ev-3" }];
      return [];
    }
  });
  let calls = 0;
  const redirectDiagnostics = [];
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async url => {
      calls += 1;
      if (calls === 1) return new Response(null, { status: 301, headers: { location: "/match/1/" } });
      assert.equal(url, "https://stats.example.test/match/1/");
      return new Response("The home side recorded 12 shots in the match.", { status: 200, headers: { "content-type": "text/plain" } });
    },
    logger: { info: (...args) => redirectDiagnostics.push(args), warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(calls, 2);
  const redirectEvent = redirectDiagnostics.find(([message]) => message === "openfooty source redirect observed");
  assert.ok(redirectEvent, "same-origin redirect should emit safe diagnostics");
  assert.equal(redirectEvent[1].http_status, 301);
  assert.equal(redirectEvent[1].from_host, "stats.example.test");
  assert.equal(redirectEvent[1].to_host, "stats.example.test");
  assert.equal(redirectEvent[1].allowed, true);
  assert.equal("to_url" in redirectEvent[1], false, "diagnostics must not log full URLs");
  assert.equal(sql.calls.some(x => x.query.includes("attest_team_statistic_source_fetch")), true);

  const crossSql = mockSql({
    onUnsafe: query => query.includes("FROM openfooty.ingestion_item_observations") ? [{
      observation_id: "obs-4", evidence_id: "ev-4",
      candidate_payload: { numeric_value: 12 },
      structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
      source_url: "https://stats.example.test/match/1",
      base_url: "https://stats.example.test",
      is_attested: false, is_registered: false
    }] : []
  });
  const crossWorker = createVerifierWorker({
    connect: () => crossSql,
    fetchImpl: async () => new Response(null, { status: 302, headers: { location: "https://other.example.test/" } }),
    logger: { info() {}, warn() {}, error() {} }
  });
  await crossWorker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(crossSql.calls.some(x => x.query.includes("attest_team_statistic_source_fetch")), false);
  assert.equal(crossSql.calls.some(x => x.query.includes("record_source_fetch_failure") && x.params[1] === "redirect_origin_mismatch"), true);
});

test("redirect diagnostics classify rejected destinations without logging full URLs", async () => {
  for (const scenario of [
    {
      location: "http://stats.example.test/match/1/",
      expectedReason: "non_https_scheme",
      expectedHost: "stats.example.test",
      expectedScheme: "http"
    },
    {
      location: "https://",
      expectedReason: "malformed_location",
      expectedHost: "invalid",
      expectedScheme: "unparseable"
    }
  ]) {
    const sql = mockSql({
      onUnsafe: query => query.includes("FROM openfooty.ingestion_item_observations") ? [{
        observation_id: "obs-redirect-diagnostic",
        evidence_id: "ev-redirect-diagnostic",
        candidate_payload: { numeric_value: 12 },
        structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
        source_url: "https://stats.example.test/match/1",
        base_url: "https://stats.example.test",
        is_attested: false,
        is_registered: false
      }] : []
    });
    const events = [];
    const worker = createVerifierWorker({
      connect: () => sql,
      fetchImpl: async () => new Response(null, {
        status: 308,
        headers: { location: scenario.location }
      }),
      logger: { info: (...args) => events.push(args), warn() {}, error() {} }
    });
    await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
    const event = events.find(([message]) => message === "openfooty source redirect observed");
    assert.ok(event, "redirect should emit a diagnostic event");
    assert.equal(event[1].to_host, scenario.expectedHost);
    assert.equal(event[1].destination_scheme, scenario.expectedScheme);
    assert.equal(event[1].rejection_reason, scenario.expectedReason);
    assert.equal(event[1].allowed, false);
    assert.equal("location" in event[1], false);
    assert.equal("to_url" in event[1], false);
    assert.equal(sql.calls.some(call =>
      call.query.includes("record_source_fetch_failure") &&
      call.params[1] === "redirect_origin_mismatch"
    ), true);
    assert.equal(sql.calls.some(call => call.query.includes("attest_team_statistic_source_fetch")), false);
  }
});

test("missing verifier database binding performs no work", async () => {
  let connectCount = 0;
  const worker = createVerifierWorker({
    connect: () => { connectCount += 1; throw new Error("should not connect"); },
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, {});
  assert.equal(connectCount, 0);
});

test("scheduled verifier fetch queue is limited to approved source scopes and verifiable quotes", async () => {
  const sql = mockSql({
    onUnsafe: query => query.includes("FROM openfooty.ingestion_item_observations") ? [] : []
  });
  let fetchCount = 0;
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => { fetchCount += 1; return new Response("unused"); },
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });

  const pendingQuery = sql.calls.find(call => call.query.includes("FROM openfooty.ingestion_item_observations"))?.query;
  assert.ok(pendingQuery, "pending observation query should execute");
  assert.match(pendingQuery, /FROM openfooty\.source_authority_scopes scope/);
  assert.match(pendingQuery, /scope\.approval_status='approved'/);
  assert.match(pendingQuery, /scope\.competition_key IN/);
  assert.match(pendingQuery, /scope\.season_key IN/);
  assert.match(pendingQuery, /scope\.metric_key IN/);
  assert.match(pendingQuery, /scope\.valid_from <= COALESCE/);
  assert.match(pendingQuery, /evidence_observation_fetch_attestations a ON a\.observation_id=o\.observation_id/);
  assert.match(pendingQuery, /a\.attested_numeric_value/);
  assert.match(pendingQuery, /AS is_attested/);
  assert.match(pendingQuery, /quote_contains_numeric_token/);
  assert.doesNotMatch(pendingQuery, /position\(/);
  assert.match(pendingQuery, /length\(btrim\(COALESCE\(e\.structured_claim->>'quote'/);
  assert.equal(fetchCount, 0);
});

test("scheduled verifier retains raw HTML for database attestation after visible-text matching", async () => {
  const sql = mockSql({
    onUnsafe: (query) => {
      if (query.includes("FROM openfooty.ingestion_item_observations")) return [{
        observation_id: "obs-html", evidence_id: "ev-html",
        candidate_payload: { numeric_value: 12 },
        structured_claim: { numeric_value: 12, quote: "The home side recorded 12 shots in the match." },
        source_url: "https://stats.example.test/match/2",
        base_url: "https://stats.example.test",
        is_attested: false, is_registered: false
      }];
      if (query.includes("register_team_statistic_candidate")) return [{ candidate_group_id: "group-html" }];
      if (query.includes("promote_verified_team_statistic_candidate_group")) return [{ promotion_status: "promoted" }];
      return [];
    }
  });
  const html = "<html><body><p>The home side recorded &#49;2 shots in the match.</p></body></html>";
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => new Response(html, { status: 200, headers: { "content-type": "text/html; charset=utf-8" } }),
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  const attest = sql.calls.find(x => x.query.includes("attest_team_statistic_source_fetch"));
  assert.equal(attest.params[3], html);
});


test("scheduled verifier fetches a shared evidence URL once for paired team observations", async () => {
  const sql = mockSql({
    onUnsafe: query => {
      if (query.includes("FROM openfooty.ingestion_item_observations")) return [
        { observation_id:"obs-home", evidence_id:"ev-shared", natural_key:{team_key:"home"}, candidate_payload:{numeric_value:3}, structured_claim:{home_team_key:"home",away_team_key:"away",home_value:3,away_value:8,numeric_value:3,quote:"Home recorded 3 and away recorded 8 yellow cards in this match."}, source_url:"https://stats.example.test/match/3", base_url:"https://stats.example.test", is_attested:false, is_registered:false },
        { observation_id:"obs-away", evidence_id:"ev-shared", natural_key:{team_key:"away"}, candidate_payload:{numeric_value:8}, structured_claim:{home_team_key:"home",away_team_key:"away",home_value:3,away_value:8,numeric_value:3,quote:"Home recorded 3 and away recorded 8 yellow cards in this match."}, source_url:"https://stats.example.test/match/3", base_url:"https://stats.example.test", is_attested:false, is_registered:false }
      ];
      if (query.includes("attest_team_statistic_source_fetch")) return [{attest_team_statistic_source_fetch:"ev-shared"}];
      if (query.includes("register_team_statistic_candidate")) return [{candidate_group_id:"group-shared"}];
      if (query.includes("promote_verified_team_statistic_candidate_group")) return [{promotion_status:"promoted"}];
      return [];
    }
  });
  let fetchCount=0;
  const worker=createVerifierWorker({
    connect:()=>sql,
    fetchImpl:async()=>{fetchCount+=1;return new Response("Home recorded 3 and away recorded 8 yellow cards in this match.",{status:200,headers:{"content-type":"text/plain"}});},
    logger:{info(){},warn(){},error(){}}
  });
  await worker.scheduled({}, {VERIFIER_DB:{connectionString:"postgres://test"}});
  assert.equal(fetchCount,1);
  assert.equal(sql.calls.filter(x=>x.query.includes("attest_team_statistic_source_fetch")).length,2);
  assert.equal(sql.calls.filter(x=>x.query.includes("record_source_fetch_failure")).length,0);
});


test("scheduled verifier waits safely when migration 043 is not applied", async () => {
  const sql = mockSql({ schemaReady: false });
  const warnings = [];
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => { throw new Error("fetch must not run before migration 043"); },
    logger: { info() {}, warn: (...args) => warnings.push(args), error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  assert.equal(sql.calls.length, 1);
  assert.match(sql.calls[0].query, /schema_migrations/);
  assert.equal(warnings.length, 1);
  assert.equal(warnings[0][1].reason, "migration_043_not_applied");
  assert.equal(sql.calls.some(x => x.query.includes("FROM openfooty.ingestion_item_observations")), false);
});


test("scheduled verifier accepts a short exact tabular quote while preserving response matching", async () => {
  const quote = "1 Yellow cards 1";
  assert.equal(quote.length, 16);
  const sql = mockSql({
    onUnsafe: query => {
      if (query.includes("FROM openfooty.ingestion_item_observations")) return [{
        observation_id: "obs-short-quote", evidence_id: "ev-short-quote",
        candidate_payload: { numeric_value: 1 },
        structured_claim: { numeric_value: 1, quote },
        source_url: "https://stats.example.test/match/short-quote",
        base_url: "https://stats.example.test",
        is_attested: false, is_registered: false
      }];
      if (query.includes("register_team_statistic_candidate")) return [{ candidate_group_id: "group-short-quote" }];
      if (query.includes("promote_verified_team_statistic_candidate_group")) return [{ promotion_status: "promoted" }];
      return [];
    }
  });
  const worker = createVerifierWorker({
    connect: () => sql,
    fetchImpl: async () => new Response(quote, {
      status: 200, headers: { "content-type": "text/plain" }
    }),
    logger: { info() {}, warn() {}, error() {} }
  });
  await worker.scheduled({}, { VERIFIER_DB: { connectionString: "postgres://test" } });
  const attest = sql.calls.find(call => call.query.includes("attest_team_statistic_source_fetch"));
  assert.ok(attest, "short exact table quote should be attested");
  assert.equal(attest.params[3], quote);
});
