import test from "node:test";
import assert from "node:assert/strict";
import { normalize, safeHttps, searchLinks, extractEvent, extractNewFixtures, sourceTrustRank, searchRssLinks, searchWeb, findTrustedSource, jsonLdEvents, isMatchSpecificUrl, buildFixtureSearchQuery, buildEspnScoreboardUrl, buildEspnSummaryUrl, resultBasis, extractEspnTeamStatistics } from "../src/index.js";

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

// The fixture has an absolute start date, so the test clock is explicit: the
// default clock made this test pass only until a day after that date.
const FIXTURE_CLOCK=Date.parse("2026-12-24T12:00:00Z");
test("discovers new scheduled fixtures only when both teams are already canonical",()=>{
 const teams=[{team_key:"arsenal",team_name:"Arsenal"},{team_key:"chelsea",team_name:"Chelsea"}];
 const fixtures=extractNewFixtures(page(),{teams,season_key:"eng-premier-league:2026-27"},FIXTURE_CLOCK);
 assert.equal(fixtures.length,1);
 assert.equal(fixtures[0].home_team_key,"arsenal");
 assert.equal(fixtures[0].away_team_key,"chelsea");
 assert.equal(fixtures[0].kickoff_utc,"2026-12-24T18:00:00.000Z");
});
test("ignores a discovered fixture that started more than a day before the run",()=>{
 const teams=[{team_key:"arsenal",team_name:"Arsenal"},{team_key:"chelsea",team_name:"Chelsea"}];
 const fixtures=extractNewFixtures(page(),{teams,season_key:"eng-premier-league:2026-27"},FIXTURE_CLOCK+2*86400000);
 assert.deepEqual(fixtures,[]);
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

test("matches registered source domains across www aliases and path-scoped APIs",()=>{
 const sources=[
  {source_key:"premierleague",base_url:"https://www.premierleague.com",trust_rank:1},
  {source_key:"espn",base_url:"https://site.api.espn.com/apis/site/v2/sports/soccer",trust_rank:3}
 ];
 assert.equal(findTrustedSource("https://premierleague.com/match/123",sources)?.source_key,"premierleague");
 assert.equal(findTrustedSource("https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard",sources)?.source_key,"espn");
 assert.equal(findTrustedSource("https://site.api.espn.com/other/path",sources),null);
 assert.equal(findTrustedSource("https://evilpremierleague.com/match/123",sources),null);
});

test("reads ESPN scoreboard JSON into exact home-away SportsEvent identity",()=>{
 const payload={events:[{id:"987",name:"Arsenal vs Chelsea",date:"2026-12-24T18:00:00Z",competitions:[{competitors:[
  {homeAway:"home",score:"2",team:{id:"1",displayName:"Arsenal"}},
  {homeAway:"away",score:"1",team:{id:"2",displayName:"Chelsea"}}
 ]}]}]};
 const event=jsonLdEvents(JSON.stringify(payload))[0];
 assert.equal(event.homeTeam.name,"Arsenal");
 assert.equal(event.awayTeam.name,"Chelsea");
 assert.equal(event.homeTeamScore,"2");
 assert.equal(extractEvent(JSON.stringify(payload),{home_team:"Arsenal",away_team:"Chelsea",need_result:true,lifecycle_status:"completed"}).away_score,1);
 assert.equal(event.sourceEventId,"987");
});

test("combines trusted results from all successful search engines instead of stopping at the first",async()=>{
 const mockFetch=async url=>{
  const value=String(url);
  if(value.includes("bing.com/search")){
   return new Response('<rss><channel><item><link>https://www.uefa.com/match/123</link></item></channel></rss>',{status:200,headers:{"content-type":"application/rss+xml"}});
  }
  if(value.includes("duckduckgo.com/lite")){
   return new Response('<a class="result-link" href="https://www.premierleague.com/match/456">Match</a>',{status:200,headers:{"content-type":"text/html"}});
  }
  throw new Error("mock_search_engine_unavailable");
 };
 const found=await searchWeb("Arsenal Chelsea match",url=>/uefa.com|premierleague.com/.test(url),mockFetch);
 assert.deepEqual(found.engines,["bing-rss","duckduckgo-lite"]);
 assert.deepEqual(found.links,["https://www.uefa.com/match/123","https://www.premierleague.com/match/456"]);
});

test("extracts a full-time score from a normal official match page using canonical aliases and kickoff date",()=>{
 const html=`<html><body>
  <h1>UD Las Palmas 1 - 1 CD Castellón</h1>
  <span>Full Time</span><p>SAT 21.02.2026</p>
  <p>Match ends, Las Palmas 1, Castellón 1.</p>
 </body></html>`;
 const target={home_team:"UD Las Palmas",away_team:"CD Castellón",home_team_aliases:["Las Palmas"],away_team_aliases:["Castellón"],
  kickoff_utc:"2026-02-21T20:00:00Z",need_result:true,need_kickoff:false,lifecycle_status:"completed"};
 const result=extractEvent(html,target);
 assert.equal(result.kind,"result");
 assert.equal(result.home_score,1);
 assert.equal(result.away_score,1);
});

test("does not extract a score from a different date or reversed team order",()=>{
 const target={home_team:"UD Las Palmas",away_team:"CD Castellón",home_team_aliases:["Las Palmas"],away_team_aliases:["Castellón"],
  kickoff_utc:"2026-02-21T20:00:00Z",need_result:true,need_kickoff:false,lifecycle_status:"completed"};
 const wrongDate="<p>UD Las Palmas 1 - 1 CD Castellón Full Time 23.02.2026</p>";
 const reversed="<p>CD Castellón 1 - 1 UD Las Palmas Full Time 21.02.2026</p>";
 assert.equal(extractEvent(wrongDate,target),null);
 assert.equal(extractEvent(reversed,target),null);
});

test("rejects trusted source homepages but keeps specific match and fixture pages",()=>{
 assert.equal(isMatchSpecificUrl("https://www.psv.nl/home/"),false);
 assert.equal(isMatchSpecificUrl("https://www.sslazio.it/it"),false);
 assert.equal(isMatchSpecificUrl("https://www.uefa.com/uefaeuropaleague"),false);
 assert.equal(isMatchSpecificUrl("https://www.laliga.com/en-GB/match/temporada-2025-2026-ud-las-palmas-cd-castellon"),true);
 assert.equal(isMatchSpecificUrl("https://www.uefa.com/uefaeuropaleague/match/2042207/"),true);
 assert.equal(isMatchSpecificUrl("https://www.laliga.com/laliga-hypermotion/results/2025-26/gameweek-27"),true);
});

test("includes the exact kickoff date in result research queries",()=>{
 const query=buildFixtureSearchQuery({
  home_team:"PSV",away_team:"Juventus FC",competition_name:"UEFA Champions League",
  season_key:"uefa-champions-league:2024-25",kickoff_utc:"2025-02-19T20:00:00.000Z",need_result:true
 });
 assert.ok(query.includes('"2025-02-19"'));
 assert.ok(query.includes('"19 February 2025"'));
 assert.ok(query.includes('"19 Feb 2025"'));
 assert.ok(query.includes("UEFA Champions League"));
 assert.ok(query.includes("match report full time score result"));
 assert.ok(!query.includes("uefa-champions-league:2024-25"));
 assert.ok(!query.includes('"19.02.2025"'));
});

test("builds direct ESPN scoreboard URLs only for supported league scopes and exact fixture dates",()=>{
 assert.equal(buildEspnScoreboardUrl({need_result:true,season_key:"es-segunda-division:2025-26",kickoff_utc:"2026-02-21T20:00:00Z"}),
  "https://site.api.espn.com/apis/site/v2/sports/soccer/esp.2/scoreboard?dates=20260221");
 assert.equal(buildEspnScoreboardUrl({need_result:true,season_key:"uefa-champions-league:2024-25",kickoff_utc:"2024-12-10T20:00:00Z"}),
  "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=20241210");
 const supported=[
  ["sco-premiership:2025-26","2025-12-30T20:00:00Z","sco.1","20251230"],
  ["tr-super-lig:2025-26","2025-11-23T13:00:00Z","tur.1","20251123"],
  ["fr-ligue-2:2025-26","2026-02-06T19:00:00Z","fra.2","20260206"],
  ["it-serie-a:2025-26","2025-05-18T18:00:00Z","ita.1","20250518"],
  ["uefa-europa-league:2024-25","2025-04-10T19:00:00Z","uefa.europa","20250410"],
  ["uefa-conference-league:2024-25","2025-05-28T19:00:00Z","uefa.europa.conf","20250528"]
 ];
 for(const [season_key,kickoff_utc,league,date] of supported){
  assert.equal(buildEspnScoreboardUrl({need_result:true,season_key,kickoff_utc}),
   "https://site.api.espn.com/apis/site/v2/sports/soccer/"+league+"/scoreboard?dates="+date);
 }
 assert.equal(buildEspnScoreboardUrl({need_result:false,season_key:"de-bundesliga:2025-26",kickoff_utc:"2025-12-30T20:00:00Z"}),null);
});

test("maps full-time, extra-time and penalty results to allowed canonical result bases",()=>{
 assert.equal(resultBasis({}),"regulation");
 assert.equal(resultBasis({status:{type:{detail:"AET",description:"After Extra Time"}}}),"extra_time");
 assert.equal(resultBasis({status:{type:{detail:"FT-Pens",description:"After Penalties"}}}),"penalties");
 assert.equal(resultBasis({status:{period:4}}),"extra_time");
});

test("preserves ESPN match completion status for result-basis mapping",()=>{
 const payload={events:[{id:"987",name:"Arsenal vs Chelsea",date:"2026-12-24T18:00:00Z",competitions:[{status:{type:{detail:"AET",description:"After Extra Time"}},competitors:[
  {homeAway:"home",score:"2",team:{id:"1",displayName:"Arsenal"}},
  {homeAway:"away",score:"1",team:{id:"2",displayName:"Chelsea"}}
 ]}]}]};
 const event=jsonLdEvents(JSON.stringify(payload))[0];
 assert.equal(resultBasis(event),"extra_time");
});

test("does not infer a regulation result from ambiguous extra-time or penalty page text",()=>{
 const target={home_team:"Team A",away_team:"Team B",kickoff_utc:"2025-02-19T20:00:00Z",
  need_result:true,need_kickoff:false,lifecycle_status:"completed"};
 assert.equal(extractEvent("<p>Team A 2 - 1 Team B Full Time after extra time 19.02.2025</p>",target),null);
 assert.equal(extractEvent("<p>Team A 4 - 3 Team B Full Time after penalties 19.02.2025</p>",target),null);
});

test("builds event-specific ESPN summary URLs",()=>{
 const target={season_key:"uefa-champions-league:2024-25"};
 assert.equal(buildEspnSummaryUrl(target,"720362"),
  "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/summary?event=720362");
 assert.equal(buildEspnSummaryUrl({season_key:"unknown-league:2024-25"},"720362"),null);
});

test("parses event-specific ESPN summary header as a match result",()=>{
 const payload={header:{id:"720362",name:"Home FC vs Away FC",competitions:[{
  id:"720362",date:"2024-11-06T20:00:00Z",status:{type:{description:"Final",detail:"Full Time"}},
  competitors:[
   {homeAway:"home",score:"2",team:{displayName:"Home FC"}},
   {homeAway:"away",score:"1",team:{displayName:"Away FC"}}
  ]
 }]}};
 const html=JSON.stringify(payload);
 const events=jsonLdEvents(html);
 assert.equal(events.length,1);
 assert.equal(events[0].sourceEventId,"720362");
 const result=extractEvent(html,{home_team:"Home FC",away_team:"Away FC",need_result:true,need_kickoff:false,
  lifecycle_status:"completed",kickoff_utc:"2024-11-06T20:00:00Z"});
 assert.equal(result.kind,"result");
 assert.equal(result.home_score,2);
 assert.equal(result.away_score,1);
 assert.equal(result.event.sourceEventId,"720362");
});

test("extracts only exact home-away ESPN team statistics and maps canonical metrics",()=>{
 const payload={boxscore:{teams:[
  {homeAway:"home",team:{displayName:"Huesca"},statistics:[
   {name:"totalShots",displayValue:"21",label:"SHOTS"},
   {name:"possessionPct",displayValue:"56.9",label:"Possession"},
   {name:"foulsCommitted",displayValue:"9",label:"Fouls"},
   {name:"yellowCards",displayValue:"4",label:"Yellow Cards"},
   {name:"redCards",displayValue:"0",label:"Red Cards"}
  ]},
  {homeAway:"away",team:{displayName:"Mirandés"},statistics:[
   {name:"totalShots",displayValue:"8",label:"SHOTS"},
   {name:"wonCorners",displayValue:"4",label:"Corner Kicks"}
  ]}
 ]}};
 const target={home_team:"SD Huesca",away_team:"CD Mirandés",home_team_aliases:["Huesca"],away_team_aliases:["Mirandes"]};
 const stats=extractEspnTeamStatistics(JSON.stringify(payload),target,{
  home_team_id:"ef9e22d3-b271-4786-9947-dd6a5b4b5b22",
  away_team_id:"17aa7c1e-e017-422f-baa1-697e2cb0e37d"
 });
 assert.deepEqual(stats.map(x=>[x.side,x.metric_key,x.numeric_value]),[
  ["home","shots",21],["home","possession_pct",56.9],["home","fouls",9],["home","yellow_cards",4],
  ["away","shots",8],["away","corners",4]
 ]);
 assert.ok(stats.every(x=>x.team_id));
});

test("rejects malformed, negative, fractional-count and out-of-range ESPN statistics",()=>{
 const payload={boxscore:{teams:[{homeAway:"home",team:{displayName:"Huesca"},statistics:[
  {name:"totalShots",displayValue:"-1"},
  {name:"foulsCommitted",displayValue:"2.5"},
  {name:"possessionPct",displayValue:"105"},
  {name:"yellowCards",displayValue:"N/A"}
 ]}]}};
 const stats=extractEspnTeamStatistics(JSON.stringify(payload),{
  home_team:"SD Huesca",away_team:"CD Mirandés",home_team_aliases:["Huesca"],away_team_aliases:["Mirandes"]
 },{home_team_id:"ef9e22d3-b271-4786-9947-dd6a5b4b5b22",away_team_id:"17aa7c1e-e017-422f-baa1-697e2cb0e37d"});
 assert.deepEqual(stats,[]);
});
