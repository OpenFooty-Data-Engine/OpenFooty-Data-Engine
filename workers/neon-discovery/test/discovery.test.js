import test from "node:test";
import assert from "node:assert/strict";
import { normalize, safeHttps, searchLinks, extractEvent, extractNewFixtures, sourceTrustRank, searchRssLinks, searchWeb } from "../src/index.js";

test("normalizes accented team names",()=>assert.equal(normalize("Atlético-Madrid"),"atletico madrid"));
test("prefers official competition sources over generic and derived sources",()=>{
 assert.ok(sourceTrustRank({source_family:"official-league-results"})<sourceTrustRank({source_family:"sports_results"}));
 assert.ok(sourceTrustRank({source_family:"sports_results"})<sourceTrustRank({source_family:"derived"}));
});
test("rejects unsafe URL shapes",()=>{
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
const event={ "@context":"https://schema.org","@type":"SportsEvent","name":"Arsenal vs Chelsea",
 "homeTeam":{"@type":"SportsTeam","name":"Arsenal"},"awayTeam":{"@type":"SportsTeam","name":"Chelsea"},
 "startDate":"2026-12-24T18:00:00Z","homeTeamScore":2,"awayTeamScore":1};
function page(e=event){return '<html><body><script type="application/ld+json">'+JSON.stringify(e)+'</script><p>Arsenal beat Chelsea 2-1 in the Premier League match report.</p></body></html>';}
test("extracts a result only for exact home/away team identities",()=>{
 const result=extractEvent(page(),{home_team:"Arsenal",away_team:"Chelsea",need_result:true,lifecycle_status:"completed"});
 assert.equal(result.kind,"result");assert.equal(result.home_score,2);assert.equal(result.away_score,1);
 assert.equal(extractEvent(page(),{home_team:"Arsenal",away_team:"Liverpool",need_result:true,lifecycle_status:"completed"}),null);
});
test("does not treat incomplete or out-of-range score markup as a result",()=>{
 const noAway={...event,awayTeamScore:null};
 const huge={...event,homeTeamScore:88};
 assert.equal(extractEvent(page(noAway),{home_team:"Arsenal",away_team:"Chelsea",need_result:true,lifecycle_status:"completed"}),null);
 assert.equal(extractEvent(page(huge),{home_team:"Arsenal",away_team:"Chelsea",need_result:true,lifecycle_status:"completed"}),null);
});
test("extracts kickoff timestamps for scheduled fixture targets",()=>{
 const result=extractEvent(page(),{home_team:"Arsenal",away_team:"Chelsea",need_kickoff:true,lifecycle_status:"scheduled"});
 assert.equal(result.kind,"fixture_schedule");assert.equal(result.kickoff_utc,"2026-12-24T18:00:00.000Z");
});

test("discovers new scheduled fixtures only when both teams are already canonical",()=>{
 const teams=[{team_key:"arsenal",team_name:"Arsenal"},{team_key:"chelsea",team_name:"Chelsea"}];
 const fixtures=extractNewFixtures(page(),{teams,season_key:"eng-premier-league:2026-27"});
 assert.equal(fixtures.length,1);
 assert.equal(fixtures[0].home_team_key,"arsenal");
 assert.equal(fixtures[0].away_team_key,"chelsea");
 assert.equal(fixtures[0].kickoff_utc,"2026-12-24T18:00:00.000Z");
});

test("extracts direct result links from DuckDuckGo Lite",()=>{
 const html='<a class="result-link" href="https://www.premierleague.com/match/123">Match report</a>';
 assert.deepEqual(searchLinks(html,"https://lite.duckduckgo.com"),["https://www.premierleague.com/match/123"]);
});
test("unwraps Google result redirects and rejects search-engine links",()=>{
 const html='<a href="/url?q=https%3A%2F%2Fwww.uefa.com%2Fmatch%2F123&sa=U">Match</a><a href="https://www.google.com/preferences">Preferences</a>';
 assert.deepEqual(searchLinks(html,"https://www.google.com"),["https://www.uefa.com/match/123"]);
});

test("extracts trusted direct URLs from Bing RSS results",()=>{
 const xml='<rss><channel><item><title>Match</title><link>https://www.uefa.com/match/123</link></item><item><title>Search</title><link>https://www.bing.com/search?q=football</link></item></channel></rss>';
 assert.deepEqual(searchRssLinks(xml),["https://www.uefa.com/match/123"]);
});

test("extracts trusted direct links from Brave search pages",()=>{
 const html='<a href="https://www.laliga.com/match/123">Match report</a><a href="https://search.brave.com/settings">Settings</a>';
 assert.deepEqual(searchLinks(html,"https://search.brave.com"),["https://www.laliga.com/match/123"]);
});

test("searchWeb uses the Worker's injected fetch implementation",async()=>{
 const calls=[];
 const mockFetch=async url=>{
  calls.push(String(url));
  if(String(url).includes("bing.com/search")){
   return new Response('<rss><channel><item><link>https://www.uefa.com/match/123</link></item></channel></rss>',{status:200,headers:{"content-type":"application/rss+xml"}});
  }
  throw new Error("mock_search_engine_unavailable");
 };
 const found=await searchWeb("Arsenal Chelsea result",url=>url.includes("uefa.com"),mockFetch);
 assert.equal(found.engine,"bing-rss");
 assert.deepEqual(found.links,["https://www.uefa.com/match/123"]);
 assert.ok(calls.length>0);
});

test("unwraps Bing tracking URLs from RSS to trusted destination URLs",()=>{
 const xml='<rss><channel><item><link>https://www.bing.com/ck/a?u=a1aHR0cHM6Ly93d3cudWVmYS5jb20vbWF0Y2gvMTIz</link></item></channel></rss>';
 assert.deepEqual(searchRssLinks(xml),["https://www.uefa.com/match/123"]);
});
