import postgres from "postgres";

const MAX_TARGETS=8, MAX_SEARCHES=8, MAX_PAGES=8, MAX_PAGE_BYTES=1500000, MAX_BATCH_ITEMS=10, MAX_DIRECT_SOURCE_REQUESTS=4;
const METHOD_VERSION="openfooty-single-worker-population-v1";

export function normalize(value){return String(value||"").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();}
export function safeHttps(value){
  try{const u=new URL(value);if(u.protocol!=="https:"||u.username||u.password||(u.port&&u.port!=="443"))return null;
    const h=u.hostname.toLowerCase();if(h==="localhost"||h.endsWith(".localhost")||h.endsWith(".local")||h.startsWith("[")||/^\d{1,3}(\.\d{1,3}){3}$/.test(h))return null;return u;
  }catch{return null;}
}
async function readLimited(response,max){
  const reader=response.body?.getReader();if(!reader)return "";
  const chunks=[];let size=0;while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>max){await reader.cancel();throw Error("page_too_large");}chunks.push(value);}
  const all=new Uint8Array(size);let off=0;for(const c of chunks){all.set(c,off);off+=c.length;}return new TextDecoder().decode(all);
}
function htmlText(html){return String(html).replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi," ").replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi," ").replace(/<[^>]+>/g," ").replace(/&nbsp;|&#160;/gi," ").replace(/&amp;/gi,"&").replace(/&quot;/gi,'"').replace(/&#39;|&apos;/gi,"'").replace(/&lt;/gi,"<").replace(/&gt;/gi,">").replace(/\s+/g," ").trim();}
export function searchLinks(html,base="https://lite.duckduckgo.com"){
 const out=[],google=/google\./i.test(new URL(base).hostname),broad=google||/search\.brave\.com/i.test(new URL(base).hostname);
 for(const m of String(html).matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/gi)){
  const attrs=m[1],href=attrs.match(/\bhref=["']([^"']+)["']/i)?.[1],klass=attrs.match(/\bclass=["']([^"']+)["']/i)?.[1]||"";
  if(!href||(!broad&&!/(?:result__a|result-link)/i.test(klass)))continue;
  try{
   const p=new URL(href.replace(/&amp;/g,"&"),base);
   let raw=p.toString();
   if(/duckduckgo\.com$/i.test(p.hostname))raw=p.searchParams.get("uddg")||p.searchParams.get("url")||raw;
   if(google&&/google\./i.test(p.hostname)&&p.pathname==="/url")raw=p.searchParams.get("q")||p.searchParams.get("url")||raw;
   const u=safeHttps(raw);if(!u)continue;
   if(/(^|\.)(google|duckduckgo|gstatic|brave)\.com$/i.test(u.hostname))continue;
   if(!out.includes(u.toString()))out.push(u.toString());
  }catch{}
  if(out.length>=5)break;
 }
 return out;
}
function unwrapBingResult(value){
 try{
  const u=new URL(value);
  if(!/(^|\.)bing\.com$/i.test(u.hostname)||u.pathname!=="/ck/a")return safeHttps(value);
  const token=u.searchParams.get("u")||"";
  if(!token.startsWith("a1"))return null;
  let encoded=token.slice(2).replace(/-/g,"+").replace(/_/g,"/");
  while(encoded.length%4)encoded+="=";
  const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  return safeHttps(new TextDecoder().decode(bytes));
 }catch{return null;}
}
export function searchRssLinks(xml){
 const out=[];
 for(const m of String(xml).matchAll(/<link(?:\s[^>]*)?>([\s\S]*?)<\/link>/gi)){
  const raw=m[1].replace(/<!\[CDATA\[|\]\]>/g,"").replace(/&amp;/g,"&").trim();
  const u=unwrapBingResult(raw);
  if(!u||/(^|\.)(bing|microsoft)\.com$/i.test(u.hostname))continue;
  if(!out.includes(u.toString()))out.push(u.toString());
  if(out.length>=5)break;
 }
 return out;
}
export async function searchWeb(query,isTrustedUrl=()=>true,fetchImpl=fetch){
 const engines=[
  {name:"bing-rss",base:"https://www.bing.com",url:"https://www.bing.com/search?format=rss&q=",rss:true},
  {name:"duckduckgo-lite",base:"https://lite.duckduckgo.com",url:"https://lite.duckduckgo.com/lite/?q="},
  {name:"brave",base:"https://search.brave.com",url:"https://search.brave.com/search?q="},
 ];
 const attempts=engines.map(async engine=>{
  const r=await fetchImpl(engine.url+encodeURIComponent(query),{headers:{accept:"text/html,application/rss+xml,application/xml","user-agent":"OpenFootyDiscoveryWorker/2.0"},redirect:"follow",signal:AbortSignal.timeout(6000)});
  if(r.status!==200&&r.status!==202)throw Error(engine.name+"_http_"+r.status);
  const responseBody=await readLimited(r,MAX_PAGE_BYTES);
  const links=(engine.rss?searchRssLinks(responseBody):searchLinks(responseBody,engine.base)).filter(isTrustedUrl);
  if(!links.length)throw Error(engine.name+"_no_trusted_source_results");
  return {engine:engine.name,links};
 });
 const settled=await Promise.allSettled(attempts);
 const successful=settled.filter(x=>x.status==="fulfilled").map(x=>x.value);
 if(!successful.length){
  const reasons=settled.map(x=>x.status==="rejected"?(x.reason?.message||String(x.reason)):null).filter(Boolean).join(" | ");
  throw Error((reasons||"all_search_engines_failed").slice(0,700));
 }
 const seen=new Set(),links=[];
 for(const result of successful)for(const link of result.links)if(!seen.has(link)){seen.add(link);links.push(link);}
 return {engine:successful.map(x=>x.engine).join(","),engines:successful.map(x=>x.engine),links};
}
export function findTrustedSource(url,sources){
 const u=safeHttps(url);if(!u)return null;
 const host=value=>String(value||"").toLowerCase().replace(/^www\./,"");
 const matches=sources.filter(source=>{
  const base=safeHttps(source.base_url);if(!base)return false;
  const urlHost=host(u.hostname),baseHost=host(base.hostname);
  const hostMatch=urlHost===baseHost||urlHost.endsWith("."+baseHost);
  const basePath=base.pathname.replace(/\/+$/,"");
  const pathMatch=!basePath||basePath==="/"||u.pathname===basePath||u.pathname.startsWith(basePath+"/");
  return hostMatch&&pathMatch;
 });
 matches.sort((a,b)=>{
  const ap=safeHttps(a.base_url)?.pathname.length||0,bp=safeHttps(b.base_url)?.pathname.length||0;
  return bp-ap||(a.trust_rank??99)-(b.trust_rank??99);
 });
 return matches[0]||null;
}
export function isMatchSpecificUrl(value){
 const u=safeHttps(value);if(!u)return false;
 const segments=u.pathname.split("/").filter(Boolean);
 if(segments.length<2)return false;
 if(segments.length===2&&/^(home|index|default|landing|search|teams|clubs|news|results?)$/i.test(segments[1]))return false;
 return true;
}
export function buildFixtureSearchQuery(target){
 const date=target.kickoff_utc?new Date(target.kickoff_utc):null;
 const dateParts=date&&!Number.isNaN(date.getTime())?[
  date.toISOString().slice(0,10),
  String(date.getUTCDate())+" "+["January","February","March","April","May","June","July","August","September","October","November","December"][date.getUTCMonth()]+" "+date.getUTCFullYear(),
  String(date.getUTCDate())+" "+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][date.getUTCMonth()]+" "+date.getUTCFullYear()
 ]:[];
 const dateClause=dateParts.map(value=>'"'+value+'"').join(" ");
 const intent=target.need_result?"match report full time score result":"fixture kickoff date time";
 // Keep the search broad enough for ordinary search engines: the competition's
 // season slug is an internal key, not language used by official match reports.
 return '"'+target.home_team+'" "'+target.away_team+'" '+dateClause+" "+target.competition_name+" football "+intent;
}
const ESPN_LEAGUE_BY_COMPETITION={
 "eng-premier-league":"eng.1","fr-ligue-1":"fra.1","fr-ligue-2":"fra.2",
 "pt-primeira-liga":"por.1","es-segunda-division":"esp.2",
 "it-serie-a":"ita.1","it-serie-b":"ita.2","de-bundesliga":"ger.1",
 "sco-premiership":"sco.1","tr-super-lig":"tur.1",
 "uefa-champions-league":"uefa.champions","uefa-europa-league":"uefa.europa",
 "uefa-conference-league":"uefa.europa.conf"
};
export function buildEspnScoreboardUrl(target){
 if(!target?.need_result||!target.kickoff_utc)return null;
 const competition=String(target.season_key||"").split(":")[0];
 const league=ESPN_LEAGUE_BY_COMPETITION[competition];
 const date=new Date(target.kickoff_utc);
 if(!league||Number.isNaN(date.getTime()))return null;
 const ymd=date.toISOString().slice(0,10).replace(/-/g,"");
 return "https://site.api.espn.com/apis/site/v2/sports/soccer/"+league+"/scoreboard?dates="+ymd;
}
export function buildEspnSummaryUrl(target,eventId){
 if(!eventId)return null;
 const competition=String(target?.season_key||"").split(":")[0];
 const league=ESPN_LEAGUE_BY_COMPETITION[competition];
 if(!league)return null;
 return "https://site.api.espn.com/apis/site/v2/sports/soccer/"+league+"/summary?event="+encodeURIComponent(String(eventId));
}
async function fetchTrustedPage(url,sourceFor,fetchImpl=fetch){
 const response=await fetchImpl(url,{headers:{accept:"text/html,application/ld+json,application/json,text/plain"},redirect:"follow",signal:AbortSignal.timeout(12000)});
 const finalUrl=response.url||url;
 const source=sourceFor(finalUrl);
 if(!source)throw Error("redirect_left_trusted_source");
 if(response.status!==200)return null;
 const contentType=response.headers?.get("content-type")||"";
 if(contentType&&!/(text\/html|application\/json|application\/ld\+json|text\/plain)/i.test(contentType))return null;
 try{
  const body=await readLimited(response,MAX_PAGE_BYTES);
  return {url:finalUrl,source,body,contentType,viaReader:false};
 }catch(error){
  if(error?.message!=="page_too_large")throw error;
  // The original public page was fetched successfully from a registered source.
  // Reader only renders that already-accessible page into bounded text.
  const reader=await fetchImpl("https://r.jina.ai/"+finalUrl,{headers:{accept:"text/plain","X-Engine":"direct"},redirect:"follow",signal:AbortSignal.timeout(12000)});
  if(reader.status!==200)throw Error("reader_http_"+reader.status);
  const body=await readLimited(reader,MAX_PAGE_BYTES);
  if(body.length<20)throw Error("reader_empty_content");
  return {url:finalUrl,source,body,contentType:"text/plain",viaReader:true};
 }
}
export function jsonLdEvents(html){
 const out=[],roots=[];
 const rawText=String(html);
 for(const m of rawText.matchAll(/<script[^>]+type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi)){
  try{roots.push({root:JSON.parse(m[1].trim()),raw:m[1].trim()});}catch{}
 }
 const trimmed=rawText.trim();
 if((trimmed.startsWith("{")||trimmed.startsWith("["))&&!roots.length){try{roots.push({root:JSON.parse(trimmed),raw:trimmed});}catch{}}
 for(const entry of roots){
  const q=[entry.root];
  while(q.length){
   const n=q.shift();if(!n||typeof n!=="object")continue;
   if(Array.isArray(n)){q.push(...n);continue;}
   if(n["@graph"])q.push(...(Array.isArray(n["@graph"])?n["@graph"]:[n["@graph"]]));
   if(Array.isArray(n.events))q.push(...n.events);
   const t=[].concat(n["@type"]||[]).map(x=>String(x).toLowerCase());
   if(t.includes("sportsevent")||t.includes("event")){
    const scoreAnchors=["homeTeamScore","awayTeamScore","homeScore","awayScore"].map(k=>entry.raw.indexOf(k)).filter(i=>i>=0);
    const anchors=scoreAnchors.length?scoreAnchors:["startDate","startTime"].map(k=>entry.raw.indexOf(k)).filter(i=>i>=0);
    const at=anchors.length?Math.min(...anchors):0,from=Math.max(0,at-1200);
    out.push({...n,_sourceQuote:entry.raw.slice(from,from+4000)});
   }else{
    const competition=Array.isArray(n.competitions)?n.competitions[0]:(Array.isArray(n.header?.competitions)?n.header.competitions[0]:null);
    const competitors=competition?.competitors;
    const eventId=n.id||n.header?.id||competition?.id;
    if(eventId&&Array.isArray(competitors)){
     const home=competitors.find(x=>String(x.homeAway||"").toLowerCase()==="home");
     const away=competitors.find(x=>String(x.homeAway||"").toLowerCase()==="away");
     if(home?.team&&away?.team){
      out.push({"@type":"SportsEvent",name:n.name||n.header?.name||(home.team.displayName||"")+" vs "+(away.team.displayName||""),
       sourceEventId:String(eventId),homeTeam:{name:home.team.displayName||home.team.name||""},awayTeam:{name:away.team.displayName||away.team.name||""},
       startDate:n.date||competition?.date||n.header?.competitionDate,homeTeamScore:home.score,awayTeamScore:away.score,status:competition?.status,_sourceQuote:JSON.stringify(n.header||n).slice(0,4000)});
     }
    }
   }
  }
 }
 return out;
}
function teamName(v){if(typeof v==="string")return v;if(v&&typeof v==="object")return v.name||v.displayName||v.shortDisplayName||v.alternateName||"";return "";}
function teamVariants(target,side){
 const canonical=side==="home"?target.home_team:target.away_team;
 const aliases=side==="home"?(target.home_team_aliases||[]):(target.away_team_aliases||[]);
 return [...new Set([canonical,...aliases].map(normalize).filter(Boolean))].sort((a,b)=>b.length-a.length);
}
function teamNameMatches(value,target,side){return teamVariants(target,side).includes(normalize(value));}

const ESPN_TEAM_STAT_METRICS={
 foulsCommitted:{metric_key:"fouls",value_type:"integer",unit:"count"},
 yellowCards:{metric_key:"yellow_cards",value_type:"integer",unit:"count"},
 wonCorners:{metric_key:"corners",value_type:"integer",unit:"count"},
 possessionPct:{metric_key:"possession_pct",value_type:"percentage",unit:"percent"},
 saves:{metric_key:"saves",value_type:"integer",unit:"count"},
 totalShots:{metric_key:"shots",value_type:"integer",unit:"count"},
 shotsOnTarget:{metric_key:"shots_on_target",value_type:"integer",unit:"count"},
 offsides:{metric_key:"offsides",value_type:"integer",unit:"count"},
 interceptions:{metric_key:"interceptions",value_type:"integer",unit:"count"},
 totalCrosses:{metric_key:"crosses",value_type:"integer",unit:"count"}
};
export function extractEspnTeamStatistics(body,target,teamIds){
 let payload;
 try{payload=JSON.parse(String(body));}catch{return [];}
 const rows=payload?.boxscore?.teams||[];
 const out=[];
 for(const row of rows){
  const side=String(row.homeAway||"").toLowerCase()==="home"?"home":String(row.homeAway||"").toLowerCase()==="away"?"away":null;
  if(!side)continue;
  const teamNameValue=teamName(row.team);
  if(!teamNameMatches(teamNameValue,target,side))continue;
  const teamId=side==="home"?teamIds?.home_team_id:teamIds?.away_team_id;
  if(!teamId)continue;
  for(const stat of row.statistics||[]){
   const mapping=ESPN_TEAM_STAT_METRICS[stat.name];
   if(!mapping)continue;
   const raw=String(stat.displayValue??"").replace(/[%,$]/g,"").trim();
   if(!raw||!/^\d+(?:\.\d+)?$/.test(raw))continue;
   const value=Number(raw);
   if(!Number.isFinite(value)||value<0)continue;
   if(mapping.value_type==="integer"&&!Number.isInteger(value))continue;
   if(mapping.value_type==="percentage"&&value>100)continue;
   out.push({team_id:teamId,team_name:teamNameValue,side,metric_key:mapping.metric_key,
    metric_name:stat.label||mapping.metric_key,numeric_value:value,value_type:mapping.value_type,unit:mapping.unit,
    quote:JSON.stringify({team:row.team,statistic:stat}).slice(0,4000)});
  }
 }
 return out;
}

function eventMatches(e,t){
 const home=teamVariants(t,"home"),away=teamVariants(t,"away");
 const eh=normalize(teamName(e.homeTeam)),ea=normalize(teamName(e.awayTeam));
 if(eh&&ea)return home.includes(eh)&&away.includes(ea);
 const names=[].concat(e.competitor||[]).map(teamName).map(normalize).filter(Boolean);
 const title=normalize(e.name);
 return home.some(n=>names.includes(n)||title.includes(n))&&away.some(n=>names.includes(n)||title.includes(n));
}
function targetKickoffMatches(value,target){
 if(!target.kickoff_utc)return true;
 const expected=Date.parse(target.kickoff_utc),actual=Date.parse(value||"");
 return Number.isFinite(expected)&&Number.isFinite(actual)&&Math.abs(actual-expected)<=36*60*60*1000;
}
function targetDateInText(text,target){
 if(!target.kickoff_utc)return false;
 const expected=new Date(target.kickoff_utc);if(Number.isNaN(expected.getTime()))return false;
 const months=["january","february","march","april","may","june","july","august","september","october","november","december"];
 const short=["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"];
 for(const offset of [-1,0,1]){
  const d=new Date(Date.UTC(expected.getUTCFullYear(),expected.getUTCMonth(),expected.getUTCDate()+offset));
  const day=String(d.getUTCDate()),dd=day.padStart(2,"0"),month=String(d.getUTCMonth()+1),mm=month.padStart(2,"0"),year=String(d.getUTCFullYear());
  const tokens=[dd+" "+mm+" "+year,day+" "+month+" "+year,year+" "+mm+" "+dd,mm+" "+dd+" "+year,day+" "+months[d.getUTCMonth()]+" "+year,months[d.getUTCMonth()]+" "+day+" "+year,day+" "+short[d.getUTCMonth()]+" "+year,short[d.getUTCMonth()]+" "+day+" "+year];
  if(tokens.some(token=>text.includes(normalize(token))))return true;
 }
 return false;
}
function scoreFromVisibleText(html,target){
 if(!target.need_result||target.lifecycle_status!=="completed"||!target.kickoff_utc)return null;
 const plain=htmlText(html),text=normalize(plain);
 if(!/(full time|fulltime|match ends|finalizado|finalizada|end of match)/.test(text))return null;
 if(/(after extra time|extra time|aet|penalt|shoot.?out)/.test(text))return null;
 if(!targetDateInText(text,target))return null;
 const escape=value=>value.replace(/[.*+?^$()|[\]\\]/g,"\\$&");
 for(const home of teamVariants(target,"home"))for(const away of teamVariants(target,"away")){
  const h=escape(home).replace(/\s+/g,"\\s+"),a=escape(away).replace(/\s+/g,"\\s+");
  const patterns=[
   new RegExp("(?:^|\\s)"+h+"\\s+(\\d{1,2})\\s+(\\d{1,2})\\s+"+a+"(?:\\s|$)","i"),
   new RegExp("match ends\\s+"+h+"\\s+(\\d{1,2})\\s+"+a+"\\s+(\\d{1,2})(?:\\s|$)","i")
  ];
  for(const pattern of patterns){
   const match=text.match(pattern);if(!match)continue;
   const homeScore=scoreNumber(match[1]),awayScore=scoreNumber(match[2]);
   if(homeScore!==null&&awayScore!==null)return {home_score:homeScore,away_score:awayScore,quote:plain.slice(0,4000),event:{homeTeam:{name:target.home_team},awayTeam:{name:target.away_team}}};
  }
 }
 return null;
}
export function resultBasis(event){
 const status=normalize([
  event?.resultBasis,event?.status?.type?.detail,event?.status?.type?.description,
  event?.status?.type?.name,event?.status?.detail,event?.status?.description
 ].filter(Boolean).join(" "));
 if(/penalt|shoot ?out|ft pens|penalties/.test(status))return "penalties";
 if(/after extra time|extra time|aet/.test(status)||Number(event?.status?.period||0)>2)return "extra_time";
 return "regulation";
}
function scoreNumber(v){if(v===null||v===undefined||String(v).trim()==="")return null;if(typeof v==="object")v=v.value??v.name;if(v===null||v===undefined||String(v).trim()==="")return null;const n=Number(String(v).trim());return Number.isInteger(n)&&n>=0&&n<=30?n:null;}
export function extractEvent(html,target){
 const body=htmlText(html);
 for(const e of jsonLdEvents(html)){
  if(!teamNameMatches(teamName(e.homeTeam),target,"home")||!teamNameMatches(teamName(e.awayTeam),target,"away"))continue;
  if(!eventMatches(e,target))continue;
  const start=e.startDate||e.startTime,date=start?new Date(start):null;
  if(target.need_result&&target.kickoff_utc&&(!date||Number.isNaN(date.getTime())||!targetKickoffMatches(start,target)))continue;
  const hs=scoreNumber(e.homeTeamScore??e.homeScore),as=scoreNumber(e.awayTeamScore??e.awayScore);
  const quote=e._sourceQuote||body.slice(0,4000);
  if(target.need_result&&target.lifecycle_status==="completed"&&hs!==null&&as!==null&&body.length>=20)return {kind:"result",home_score:hs,away_score:as,quote,event:e};
  if(target.need_kickoff&&date&&!Number.isNaN(date.getTime())&&body.length>=20)return {kind:"fixture_schedule",kickoff_utc:date.toISOString(),quote,event:e};
 }
 const textScore=scoreFromVisibleText(html,target);
 if(textScore)return {kind:"result",...textScore};
 return null;
}
export function extractNewFixtures(html,target,now=Date.now()){
 const teams=Array.isArray(target.teams)?target.teams:[];
 const byName=new Map(teams.map(t=>[normalize(t.team_name),t]));
 const out=[];
 for(const e of jsonLdEvents(html)){
  const homeName=teamName(e.homeTeam),awayName=teamName(e.awayTeam);
  const home=byName.get(normalize(homeName)),away=byName.get(normalize(awayName));
  const start=e.startDate||e.startTime,date=start?new Date(start):null;
  if(!home||!away||home.team_key===away.team_key||!date||Number.isNaN(date.getTime())||date.getTime()<now-86400000)continue;
  out.push({home_name:homeName,away_name:awayName,home_team_key:home.team_key,away_team_key:away.team_key,kickoff_utc:date.toISOString(),quote:e._sourceQuote||htmlText(html).slice(0,4000),event:e});
 }
 return out;
}
function slug(value){return normalize(value).replace(/\s+/g,"-");}
export function sourceTrustRank(source){
 const value=[source.source_family,source.publisher,source.source_key].filter(Boolean).join(" ").toLowerCase();
 if(/internal|derived|ai_research|web-results/.test(value))return 90;
 if(/official.*(league|federation|competition)|uefa|fifa|premier league|laliga|serie a|bundesliga|ligue 1/.test(value))return 1;
 if(/official/.test(value))return 2;
 if(/espn|fbref|fotmob|sofascore|football-data|match_statistics|sports_results/.test(value))return 3;
 if(/openfootball|fixture_download/.test(value))return 4;
 return 10;
}
export function createDiscoveryWorker({connect=cs=>postgres(cs,{max:1,idle_timeout:5,connect_timeout:10,prepare:false}),fetchImpl=fetch,logger=console}={}){
 async function run(env){
  const m={targets:0,search_queries:0,search_results:0,pages_fetched:0,events_matched:0,result_candidates:0,kickoff_candidates:0,direct_source_requests:0,espn_summary_requests:0,direct_source_matches:0,records_saved:0,records_unchanged:0,records_conflicted:0,records_pending:0,errors:0,source_domains:[]};
  if(!env.DISCOVERY_DB?.connectionString)throw Error("discovery_db_not_configured");
  const sql=connect(env.DISCOVERY_DB.connectionString);
  try{
   const targets=await sql.unsafe("SELECT * FROM openfooty.get_worker_discovery_targets($1::integer)",[MAX_TARGETS]);
   if(targets.length){
    const contexts=await sql.unsafe("SELECT * FROM openfooty.get_worker_discovery_match_context($1::uuid[])",[targets.map(t=>t.fixture_id)]);
    const byFixture=new Map(contexts.map(row=>[row.fixture_id,row]));
    for(const target of targets){const context=byFixture.get(target.fixture_id);if(context)Object.assign(target,{kickoff_utc:context.kickoff_utc,home_team_aliases:context.home_aliases||[],away_team_aliases:context.away_aliases||[]});}
     const teamIds=await sql.unsafe("SELECT * FROM openfooty.get_worker_discovery_team_ids($1::uuid[])",[targets.map(t=>t.fixture_id)]);
     const teamIdsByFixture=new Map(teamIds.map(row=>[row.fixture_id,row]));
     for(const target of targets){const ids=teamIdsByFixture.get(target.fixture_id);if(ids)Object.assign(target,{home_team_id:ids.home_team_id,away_team_id:ids.away_team_id});}
   }
   const sources=await sql.unsafe("SELECT * FROM openfooty.get_worker_discovery_sources() ORDER BY trust_rank,source_key");
   m.targets=targets.length;
   const sourceFor=url=>findTrustedSource(url,sources);
   const batch=[];
   const teamStatisticBatch=[];
   const espnScoreboardCache=new Map();
   let teamStatisticFixturesProcessed=0;
   for(const t of targets){
    if(batch.length>=MAX_BATCH_ITEMS)break;
    let matched=false;
    const q=buildFixtureSearchQuery(t);
    if(m.search_queries<MAX_SEARCHES){
     m.search_queries++;
     const searchEligible=url=>Boolean(sourceFor(url))&&isMatchSpecificUrl(url);
     let urls=[];
     try{
      const found=await searchWeb(q,searchEligible,fetchImpl);
      urls=found.links;
      m.search_engines_used??={};
      for(const engine of (found.engines||[found.engine]))m.search_engines_used[engine]=(m.search_engines_used[engine]||0)+1;
      m.search_results+=urls.length;
      logger.info("discovery_search_results",{fixture_id:t.fixture_id,query:q,result_urls:urls});
     }catch(e){
      m.errors++;
      logger.warn("discovery_search_failed",{fixture_id:t.fixture_id,query:q,reason:e?.message||"search_failed"});
     }
     const rankedUrls=urls.map(url=>({url,source:sourceFor(url)})).filter(x=>x.source).sort((a,b)=>a.source.trust_rank-b.source.trust_rank);
     for(const {url,source} of rankedUrls){
      if(m.pages_fetched>=MAX_PAGES||batch.length>=MAX_BATCH_ITEMS)break;
      try{
       const page=await fetchTrustedPage(url,sourceFor,fetchImpl);if(!page)continue;
       const {body,source:pageSource,url:finalUrl}=page;m.pages_fetched++;
       const x=extractEvent(body,t);
       if(!x){logger.info("discovery_page_no_target_match",{fixture_id:t.fixture_id,source_url:finalUrl,content_type:page.contentType,content_chars:body.length,structured_events:jsonLdEvents(body).length,home_team:t.home_team,away_team:t.away_team,home_aliases:t.home_team_aliases||[],away_aliases:t.away_team_aliases||[],kickoff_utc:t.kickoff_utc||null});continue;}
       m.events_matched++;
       const isResult=x.kind==="result";
       const item={item_key:"worker-web:"+t.fixture_id+":"+x.kind+":"+x.home_score+":"+x.away_score,
        perimeter:isResult?"result":"fixture_schedule",
        natural_key:isResult?{fixture_key:t.fixture_key,result_basis:resultBasis(x.event)}:{fixture_key:t.fixture_key},
        candidate_payload:isResult?{home_score:x.home_score,away_score:x.away_score,valid_at:t.kickoff_utc}:{kickoff_utc:x.kickoff_utc,schedule_status:"scheduled"},
        evidence:{source_id:pageSource.source_id,source_url:finalUrl,source_native_id:null,observed_at:new Date().toISOString(),content:body.slice(0,20000),method_version:METHOD_VERSION,confidence:"0.55",
         structured_claim:{quote:x.quote,fixture_id:t.fixture_id,home_team:t.home_team,away_team:t.away_team,...(isResult?{home_score:x.home_score,away_score:x.away_score}:{kickoff_utc:x.kickoff_utc})}}};
       batch.push(item);m.source_domains.push(new URL(finalUrl).hostname);matched=true;
       if(isResult)m.result_candidates++;else m.kickoff_candidates++;
       break;
      }catch(e){m.errors++;logger.warn("discovery_page_failed",{reason:e?.message||"fetch_failed"});}
     }
    }
    const espnUrl=buildEspnScoreboardUrl(t);
    const cachedScoreboard=espnUrl?espnScoreboardCache.get(espnUrl):null;
    if(!matched&&espnUrl&&(cachedScoreboard||m.direct_source_requests<MAX_DIRECT_SOURCE_REQUESTS)&&m.pages_fetched<MAX_PAGES&&batch.length<MAX_BATCH_ITEMS){
     const competition=String(t.season_key||"").split(":")[0];
     const preferredKey=competition==="uefa-champions-league"?"espn-uefa-scoreboard":"espn";
     const preferred=sources.find(source=>source.source_key===preferredKey);
     const espnSourceFor=url=>findTrustedSource(url,preferred?[preferred]:sources);
     try{
      let directPage=cachedScoreboard;
      if(!directPage){
       m.direct_source_requests++;
       directPage=await fetchTrustedPage(espnUrl,espnSourceFor,fetchImpl);
       if(directPage){espnScoreboardCache.set(espnUrl,directPage);m.pages_fetched++;}
      }
      if(directPage){
       const directEvent=extractEvent(directPage.body,t);
       if(directEvent?.kind==="result"&&directEvent.event?.sourceEventId){
        const summaryUrl=buildEspnSummaryUrl(t,directEvent.event.sourceEventId);
        if(summaryUrl&&m.pages_fetched<MAX_PAGES){
         m.espn_summary_requests++;
         const summaryPage=await fetchTrustedPage(summaryUrl,espnSourceFor,fetchImpl);
         if(summaryPage){
          m.pages_fetched++;
          const summaryEvent=extractEvent(summaryPage.body,t);
          const sameResult=summaryEvent?.kind==="result"&&summaryEvent.home_score===directEvent.home_score&&summaryEvent.away_score===directEvent.away_score
           &&String(summaryEvent.event?.sourceEventId||"")===String(directEvent.event.sourceEventId);
          if(sameResult){
           const item={item_key:"worker-espn:"+t.fixture_id+":result:"+summaryEvent.home_score+":"+summaryEvent.away_score,
            perimeter:"result",natural_key:{fixture_key:t.fixture_key,result_basis:resultBasis(summaryEvent.event)},
            candidate_payload:{home_score:summaryEvent.home_score,away_score:summaryEvent.away_score,valid_at:t.kickoff_utc},
            evidence:{source_id:summaryPage.source.source_id,source_url:summaryPage.url,source_native_id:summaryEvent.event?.sourceEventId||null,observed_at:new Date().toISOString(),content:summaryPage.body.slice(0,20000),method_version:METHOD_VERSION,confidence:"0.7",
             structured_claim:{quote:summaryEvent.quote,fixture_id:t.fixture_id,home_team:t.home_team,away_team:t.away_team,home_score:summaryEvent.home_score,away_score:summaryEvent.away_score,scoreboard_source_url:directPage.url}}};
           batch.push(item);m.events_matched++;m.result_candidates++;m.direct_source_matches++;
           if(teamStatisticFixturesProcessed<1){
            const teamStats=extractEspnTeamStatistics(summaryPage.body,t,{home_team_id:t.home_team_id,away_team_id:t.away_team_id});
            if(teamStats.length){
             teamStatisticFixturesProcessed++;
             m.team_statistic_candidates=(m.team_statistic_candidates||0)+teamStats.length;
             for(const stat of teamStats){
              teamStatisticBatch.push({
               item_key:"worker-espn-team-stat:"+t.fixture_id+":"+stat.team_id+":"+stat.metric_key,
               perimeter:"team_statistic",
               natural_key:{fixture_key:t.fixture_key,team_id:stat.team_id,metric_key:stat.metric_key,version:1},
               candidate_payload:{numeric_value:stat.numeric_value,valid_at:t.kickoff_utc},
               evidence:{source_id:summaryPage.source.source_id,source_url:summaryPage.url,source_native_id:summaryEvent.event?.sourceEventId||null,
                observed_at:new Date().toISOString(),content:summaryPage.body.slice(0,20000),method_version:METHOD_VERSION,confidence:"0.7",
                structured_claim:{quote:stat.quote,fixture_id:t.fixture_id,team_id:stat.team_id,team_name:stat.team_name,
                 metric_key:stat.metric_key,numeric_value:stat.numeric_value,home_team:t.home_team,away_team:t.away_team}}
              });
             }
            }
           }
           m.source_domains.push(new URL(summaryPage.url).hostname);matched=true;
          }else{
           logger.info("espn_summary_no_target_match",{fixture_id:t.fixture_id,source_url:summaryPage.url,structured_events:jsonLdEvents(summaryPage.body).length,scoreboard_source_url:directPage.url});
          }
         }else{
          logger.info("espn_summary_unavailable",{fixture_id:t.fixture_id,source_url:summaryUrl});
         }
        }else{
         logger.info("espn_summary_budget_exhausted",{fixture_id:t.fixture_id,scoreboard_source_url:directPage.url});
        }
       }else{
        logger.info("espn_direct_scoreboard_no_target_match",{fixture_id:t.fixture_id,source_url:directPage.url,structured_events:jsonLdEvents(directPage.body).length,home_team:t.home_team,away_team:t.away_team,kickoff_utc:t.kickoff_utc});
       }
      }else{
       logger.info("espn_direct_scoreboard_unavailable",{fixture_id:t.fixture_id,source_url:espnUrl});
      }
     }catch(e){m.errors++;logger.warn("espn_direct_scoreboard_failed",{fixture_id:t.fixture_id,source_url:espnUrl,reason:e?.message||"direct_source_failed"});}
    }
   }
   const otherGapRows=targets.length?[]:await sql.unsafe("SELECT openfooty.get_worker_has_other_gaps() AS has_gaps");
   if(!targets.length){
    if(otherGapRows[0]?.has_gaps)m.other_core_gaps_remaining=true;
    const seasons=await sql.unsafe("SELECT * FROM openfooty.get_worker_new_fixture_targets($1::integer)",[MAX_SEARCHES]);
    m.new_fixture_seasons=seasons.length;
    for(const season of seasons){
     if(batch.length>=MAX_BATCH_ITEMS||m.search_queries>=MAX_SEARCHES)break;
     const q='"'+season.competition_name+'" "'+season.display_name+'" upcoming fixtures football official';
     m.search_queries++;
     let urls=[];
     try{const found=await searchWeb(q,url=>Boolean(sourceFor(url))&&isMatchSpecificUrl(url),fetchImpl);urls=found.links;m.search_engines_used??={};for(const engine of (found.engines||[found.engine]))m.search_engines_used[engine]=(m.search_engines_used[engine]||0)+1;}
     catch(e){m.errors++;logger.warn("new_fixture_search_failed",{season_key:season.season_key,query:q,reason:e?.message||"search_failed"});continue;}
     m.search_results+=urls.length;
     logger.info("new_fixture_search_results",{season_key:season.season_key,query:q,result_urls:urls});
     const rankedUrls=urls.map(url=>({url,source:sourceFor(url)})).filter(x=>x.source).sort((a,b)=>a.source.trust_rank-b.source.trust_rank);
     let foundForSeason=false;
     for(const {url,source} of rankedUrls){
      if(m.pages_fetched>=MAX_PAGES||batch.length>=MAX_BATCH_ITEMS)break;
      try{
       const page=await fetchTrustedPage(url,sourceFor,fetchImpl);if(!page)continue;
       const {body,source:pageSource,url:finalUrl}=page;m.pages_fetched++;
       const events=extractNewFixtures(body,season);
       for(const x of events){
        if(batch.length>=MAX_BATCH_ITEMS)break;
        const date=x.kickoff_utc.slice(0,10);
        const seasonPart=String(season.season_key).split(":").pop();
        const fixtureKey=[season.competition_key,seasonPart,date,slug(x.home_name),slug(x.away_name)].join("-");
        batch.push({item_key:"worker-web:new-fixture:"+fixtureKey,perimeter:"fixture",
         natural_key:{fixture_key:fixtureKey,season_key:season.season_key,home_team_key:x.home_team_key,away_team_key:x.away_team_key},
         candidate_payload:{lifecycle_status:"scheduled",neutral_venue:false},
         evidence:{source_id:pageSource.source_id,source_url:finalUrl,source_native_id:null,observed_at:new Date().toISOString(),content:body.slice(0,20000),method_version:METHOD_VERSION,confidence:"0.65",
          structured_claim:{quote:x.quote,competition:season.competition_name,season:season.display_name,home_team:x.home_name,away_team:x.away_name,kickoff_utc:x.kickoff_utc}}});
        m.new_fixture_candidates++;
        m.source_domains.push(new URL(finalUrl).hostname);
        foundForSeason=true;
       }
       if(foundForSeason)break;
      }catch(e){m.errors++;logger.warn("new_fixture_page_failed",{reason:e?.message||"fetch_failed"});}
     }
    }
   }
   const allItems=[...batch,...teamStatisticBatch];
   for(let offset=0;offset<allItems.length;offset+=MAX_BATCH_ITEMS){
    const items=allItems.slice(offset,offset+MAX_BATCH_ITEMS);
    const batchId=crypto.randomUUID();
    const saved=await sql.unsafe("SELECT * FROM openfooty.save_worker_discovery_batch($1::uuid,$2::jsonb)",[batchId,sql.json(items)]);
    const verified=await sql.unsafe("SELECT * FROM openfooty.verify_worker_discovery_batch($1::uuid)",[batchId]);
    const verifiedByKey=new Map(verified.map(row=>[row.item_key,row.canonical_verified===true]));
    for(const row of saved){
     const canonicalVerified=verifiedByKey.get(row.item_key)===true;
     if(row.promotion_status==="promoted"&&canonicalVerified){m.records_saved++;if(row.perimeter==="team_statistic")m.team_statistics_saved=(m.team_statistics_saved||0)+1;}
     else if(row.promotion_status==="unchanged"&&canonicalVerified)m.records_unchanged++;
     else if(row.promotion_status==="conflicted")m.records_conflicted++;
     else {m.records_pending++;if(row.promotion_status==="promoted"||row.promotion_status==="unchanged")m.errors++;}
    }
    const verifiedCount=[...verifiedByKey.values()].filter(Boolean).length;
    m.records_verified=(m.records_verified||0)+verifiedCount;
    m.records_unverified=(m.records_unverified||0)+saved.length-verifiedCount;
   }
   m.source_domains=[...new Set(m.source_domains)];return m;
  }finally{await sql.end({timeout:1}).catch(()=>{});}
 }
 return {async scheduled(_c,env){try{const m=await run(env);logger.info("openfooty_worker_discovery_complete",m);}catch(e){logger.error("openfooty_worker_discovery_failed",{reason:e?.message||"run_failed"});}},async fetch(req,env){const u=new URL(req.url);if(req.method==="GET"&&u.pathname==="/healthz")return Response.json({ok:true,service:"openfooty-worker-discovery",mode:"independent-public-web-search"});if(req.method==="POST"&&u.pathname==="/internal/run"&&env.DISCOVERY_RUN_TOKEN){if(req.headers.get("authorization")!=="Bearer "+env.DISCOVERY_RUN_TOKEN)return new Response("unauthorized",{status:401});try{return Response.json(await run(env));}catch(e){return Response.json({ok:false,error:e?.message||"run_failed"},{status:503});}}return new Response("not_found",{status:404});}};
}
export default createDiscoveryWorker();
