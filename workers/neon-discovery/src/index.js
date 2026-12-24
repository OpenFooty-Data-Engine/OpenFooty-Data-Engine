import postgres from "postgres";

const MAX_TARGETS = 8;
const MAX_SEARCHES = 8;
const MAX_PAGES = 12;
const MAX_PAGE_BYTES = 350_000;
const MAX_BATCH_ITEMS = 10;
const METHOD_VERSION = "openfooty-worker-web-discovery-v1";

function normalize(value) {
  return String(value || "").normalize("NFKD").replace(/[\\u0300-\\u036f]/g,"")
    .toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
}
function safeHttps(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || (url.port && url.port !== "443")) return null;
    const host = url.hostname.toLowerCase();
    if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local") ||
        host.startsWith("[") || /^\\d{1,3}(\\.\\d{1,3}){3}$/.test(host)) return null;
    return url;
  } catch { return null; }
}
async function readLimited(response, maxBytes) {
  const reader = response.body?.getReader();
  if (!reader) return "";
  const chunks=[]; let size=0;
  while(true) {
    const {done,value}=await reader.read();
    if(done) break;
    size+=value.byteLength;
    if(size>maxBytes) { await reader.cancel(); throw new Error("page_too_large"); }
    chunks.push(value);
  }
  const all=new Uint8Array(size); let offset=0;
  for(const chunk of chunks){all.set(chunk,offset);offset+=chunk.length;}
  return new TextDecoder().decode(all);
}
function htmlText(html) {
  return String(html).replace(/<script\\b[^>]*>[\\s\\S]*?<\\/script>/gi," ")
    .replace(/<style\\b[^>]*>[\\s\\S]*?<\\/style>/gi," ")
    .replace(/<[^>]+>/g," ").replace(/&nbsp;|&#160;/gi," ")
    .replace(/&amp;/gi,"&").replace(/&quot;/gi,'"').replace(/&#39;|&apos;/gi,"'")
    .replace(/&lt;/gi,"<").replace(/&gt;/gi,">").replace(/\\s+/g," ").trim();
}
function searchLinks(html) {
  const links=[];
  for(const match of String(html).matchAll(/<a[^>]+class=["'][^"']*result__a[^"']*["'][^>]+href=["']([^"']+)["'][^>]*>([\\s\\S]*?)<\\/a>/gi)) {
    try {
      const raw=match[1].replace(/&amp;/g,"&");
      const parsed=new URL(raw,"https://duckduckgo.com");
      const target=parsed.searchParams.get("uddg") || parsed.toString();
      const url=safeHttps(target);
      if(url && !links.includes(url.toString())) links.push(url.toString());
    } catch {}
    if(links.length>=5) break;
  }
  return links;
}
function jsonLdEvents(html) {
  const events=[];
  for(const match of String(html).matchAll(/<script[^>]+type=["']application\\/ld\\+json["'][^>]*>([\\s\\S]*?)<\\/script>/gi)) {
    try {
      const parsed=JSON.parse(match[1].trim());
      const queue=Array.isArray(parsed)?[...parsed]:[parsed];
      while(queue.length) {
        const node=queue.shift();
        if(!node || typeof node!=="object") continue;
        if(Array.isArray(node)) { queue.push(...node); continue; }
        if(node["@graph"]) queue.push(...(Array.isArray(node["@graph"])?node["@graph"]:[node["@graph"]]));
        const types=[].concat(node["@type"]||[]).map(x=>String(x).toLowerCase());
        if(types.includes("sportsevent") || types.includes("event")) events.push(node);
      }
    } catch {}
  }
  return events;
}
function eventForTarget(event,target) {
  const competitors=[].concat(event.competitor||event.homeTeam||[],event.awayTeam||[])
    .map(x=>normalize(typeof x==="string"?x:(x?.name||x?.alternateName)));
  const home=normalize(target.home_team), away=normalize(target.away_team);
  const names=competitors.filter(Boolean);
  const eventName=normalize(event.name);
  const hasHome=names.some(n=>n===home || n.includes(home) || home.includes(n)) || eventName.includes(home);
  const hasAway=names.some(n=>n===away || n.includes(away) || away.includes(n)) || eventName.includes(away);
  return hasHome && hasAway;
}
function extractEvent(html,target) {
  for(const event of jsonLdEvents(html)) {
    if(!eventForTarget(event,target)) continue;
    const start=event.startDate || event.startTime;
    const kickoff=start ? new Date(start) : null;
    if(kickoff && !Number.isNaN(kickoff.getTime())) {
      const text=htmlText(html);
      const quote=text.slice(0,Math.min(text.length,1200));
      if(quote.length>=20) return {kickoff_utc:kickoff.toISOString(),quote,event};
    }
  }
  return null;
}
function uuid() {
  return crypto.randomUUID();
}
export function createDiscoveryWorker({connect=cs=>postgres(cs,{max:1,idle_timeout:5,connect_timeout:10,prepare:false}),fetchImpl=fetch,logger=console}={}) {
  async function run(env) {
    const metrics={targets:0,search_queries:0,search_results:0,pages_fetched:0,events_matched:0,candidates_staged:0,errors:0,source_domains:[]};
    if(!env.DISCOVERY_DB?.connectionString) throw new Error("discovery_db_not_configured");
    const sql=connect(env.DISCOVERY_DB.connectionString);
    try {
      const readiness=await sql.unsafe("SELECT EXISTS(SELECT 1 FROM openfooty.schema_migrations WHERE version='044') AS ready");
      if(!readiness[0]?.ready) throw new Error("migration_044_not_applied");
      const targets=await sql.unsafe("SELECT * FROM openfooty.get_worker_discovery_targets($1::integer)",[MAX_TARGETS]);
      const sources=await sql.unsafe("SELECT source_id,source_key,base_url FROM openfooty.sources WHERE active=true AND base_url IS NOT NULL");
      metrics.targets=targets.length;
      const sourceFor=url=>{
        const candidate=safeHttps(url); if(!candidate) return null;
        return sources.find(s=>{const base=safeHttps(s.base_url);return base && base.origin===candidate.origin;})||null;
      };
      const batch=[];
      for(const target of targets) {
        if(batch.length>=MAX_BATCH_ITEMS) break;
        const needs=[];
        if(target.need_kickoff) needs.push("kickoff date time");
        if(target.need_result) needs.push("final score result");
        if(!needs.length) continue;
        const query='"'+target.home_team+'" "'+target.away_team+'" '+target.competition_name+' '+target.season_key+' football '+needs.join(" ");
        if(metrics.search_queries>=MAX_SEARCHES) break;
        metrics.search_queries++;
        let results=[];
        try {
          const response=await fetchImpl("https://html.duckduckgo.com/html/?q="+encodeURIComponent(query),{
            headers:{accept:"text/html","user-agent":"OpenFootyDiscoveryWorker/1.0"},
            redirect:"manual",signal:AbortSignal.timeout(12000)
          });
          if(response.status!==200) continue;
          results=searchLinks(await readLimited(response,MAX_PAGE_BYTES));
        } catch(error) {metrics.errors++;logger.warn("discovery_search_failed",{reason:error?.message||"search_failed"});continue;}
        metrics.search_results+=results.length;
        for(const resultUrl of results) {
          if(metrics.pages_fetched>=MAX_PAGES || batch.length>=MAX_BATCH_ITEMS) break;
          const source=sourceFor(resultUrl);
          if(!source) continue;
          try {
            const response=await fetchImpl(resultUrl,{headers:{accept:"text/html,application/ld+json"},redirect:"manual",signal:AbortSignal.timeout(12000)});
            if(response.status!==200 || !(response.headers.get("content-type")||"").includes("text/html")) continue;
            const body=await readLimited(response,MAX_PAGE_BYTES); metrics.pages_fetched++;
            const extracted=extractEvent(body,target);
            if(!extracted) continue;
            metrics.events_matched++;
            const evidenceText=htmlText(body).slice(0,20000);
            const item={
              item_key:"web-discovery:"+target.fixture_id+":schedule",
              perimeter:"fixture_schedule",
              natural_key:{fixture_id:target.fixture_id,competition_key:target.competition_key,season_key:target.season_key},
              candidate_payload:{kickoff_utc:extracted.kickoff_utc,schedule_status:"scheduled",home_team:target.home_team,away_team:target.away_team},
              evidence:{
                source_id:source.source_id,source_url:resultUrl,source_native_id:null,
                observed_at:new Date().toISOString(),content:evidenceText,
                method_version:METHOD_VERSION,
                confidence:"0.70",
                structured_claim:{quote:extracted.quote,home_team:target.home_team,away_team:target.away_team,kickoff_utc:extracted.kickoff_utc}
              }
            };
            batch.push(item);
            metrics.source_domains.push(new URL(resultUrl).hostname);
            break;
          } catch(error) {metrics.errors++;logger.warn("discovery_page_failed",{reason:error?.message||"page_fetch_failed"});}
        }
      }
      if(batch.length) {
        const staged=await sql.unsafe("SELECT * FROM openfooty.stage_ai_ingestion_batch($1::uuid,$2::jsonb)",[uuid(),sql.json(batch)]);
        metrics.candidates_staged=staged[0]?.staged_items||0;
        metrics.batch_status=staged[0]?.batch_status||"unknown";
      }
      metrics.source_domains=[...new Set(metrics.source_domains)];
      return metrics;
    } finally {await sql.end({timeout:1}).catch(()=>{});}
  }
  return {
    async scheduled(_controller,env) {
      try { const metrics=await run(env); logger.info("openfooty_worker_discovery_complete",metrics); }
      catch(error){logger.error("openfooty_worker_discovery_failed",{reason:error?.message||"discovery_failed"});}
    },
    async fetch(request,env) {
      const url=new URL(request.url);
      if(request.method==="GET" && url.pathname==="/healthz") return new Response(JSON.stringify({ok:true,service:"openfooty-worker-discovery",mode:"scheduled-independent-web-search"}),{headers:{"content-type":"application/json","cache-control":"no-store"}});
      if(request.method==="POST" && url.pathname==="/internal/run" && env.DISCOVERY_RUN_TOKEN) {
        const supplied=request.headers.get("authorization")||"";
        if(supplied!=="Bearer "+env.DISCOVERY_RUN_TOKEN) return new Response("unauthorized",{status:401});
        try {return Response.json(await run(env));} catch(error){return Response.json({ok:false,error:error?.message||"discovery_failed"},{status:503});}
      }
      return new Response("not_found",{status:404});
    }
  };
}
export default createDiscoveryWorker();
