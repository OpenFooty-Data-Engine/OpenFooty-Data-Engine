import test from "node:test";
import assert from "node:assert/strict";
import { normalize, safeHttps, searchLinks, extractEvent } from "../src/index.js";

test("normalizes accented team names without punctuation noise",()=>{
  assert.equal(normalize("Atlético-Madrid"),"atletico madrid");
});
test("rejects non-HTTPS, credentials, IP literals and non-standard ports",()=>{
  assert.equal(safeHttps("http://example.com"),null);
  assert.equal(safeHttps("https://user:pass@example.com"),null);
  assert.equal(safeHttps("https://127.0.0.1/path"),null);
  assert.equal(safeHttps("https://example.com:8443/path"),null);
  assert.equal(safeHttps("https://example.com/path").hostname,"example.com");
});
test("extracts only HTTPS DuckDuckGo result destinations",()=>{
  const html='<a class="result__a" href="https://example.com/match">Match report</a><a class="result__a" href="http://bad.example/">bad</a>';
  assert.deepEqual(searchLinks(html),["https://example.com/match"]);
});
test("extracts kickoff only when JSON-LD event teams match both target teams",()=>{
  const html='<html><body><script type="application/ld+json">'+JSON.stringify({
    "@context":"https://schema.org","@type":"SportsEvent","name":"Arsenal vs Chelsea",
    "startDate":"2026-12-24T18:00:00Z",
    "competitor":[{"@type":"SportsTeam","name":"Arsenal"},{"@type":"SportsTeam","name":"Chelsea"}]
  })+'</script><p>Arsenal host Chelsea on matchday</p></body></html>';
  const result=extractEvent(html,{home_team:"Arsenal",away_team:"Chelsea"});
  assert.equal(result.kickoff_utc,"2026-12-24T18:00:00.000Z");
  assert.equal(extractEvent(html,{home_team:"Arsenal",away_team:"Liverpool"}),null);
});
