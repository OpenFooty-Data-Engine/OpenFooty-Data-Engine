# Open Football source discovery catalogue

**Snapshot:** f292bebc567fc5c61842324da9ea0a2392399e31 (2026-11-28)  
**Entries:** 54  
**Purpose:** Discover and prioritize public football datasets, identity references, specialist research data and supporting tools for OpenFooty-Data-Engine.

The source index itself is CC0 1.0. Its linked sources carry varied source-declared terms, which are preserved as metadata only under the project owner's blanket-public-visibility rule. Technical access controls, credentials, rate limits and privacy-sensitive field exclusions remain separate operational controls. This catalogue does not promote any source to canonical ingestion or model readiness.

## Highest-priority data candidates

| Priority | Source | Main project use |
|---|---|---|
| P1 | StatsBomb Open Data | Tactical event data and feature validation |
| P1 | Impect Open Data | Packing, possession value and tactical KPIs |
| P1 | SkillCorner Open Data | Tracking, off-ball runs and physical aggregates |
| P1 | Club Elo | Opponent strength and strength of schedule |
| P1 | FBref | Team/player/match statistics |
| P1 | Understat | Shot-level xG |
| P1 | FPL + FPL-ID-Map | Premier League player availability and identity crosswalk |
| P1 | football-data.co.uk, footballcsv, football.json | Results, fixtures and match-stat corroboration |
| P1 | Schochastics + Fjelstul English | Historical results, appearances and standings |
| P1 | Reep Register + Wikidata | Cross-provider identity evidence |

## Specialist and supporting sources

- **Event/tracking research:** Wyscout, Dynasty Scouting League, wosostats, Metrica, IDSSE, Last Row, Alfheim, SoccerMon, PFF FC.
- **Historical results:** OpenFootball world/South America/World Cup, international_results, engsoccerdata, Fjelstul World Cup, EWF, European Soccer Database, BrazilianFootball, vereinsweg, Transfermarkt.
- **Regional metrics:** American Soccer Analysis.
- **Video labels and specialist research:** SoccerNet labels, 3D Shot Posture.
- **Tooling:** kloppy, socceraction, mplsoccer, Campos, QuickStatements, SoccerNet DevKit, Nutmeg, football-docs.
- **Meta-catalogues/references:** PySport, Edd Webster, Analytics Handbook, awesome-soccer-analytics, RSSSF and this Open Football index.
- **Privacy boundary:** SoccerMon's athlete wellness/load reports are excluded; positional data can only be considered if cleanly separable.
- **Access boundary:** PFF FC remains access-request-only; SoccerNet raw broadcast video remains NDA-only while public labels can be evaluated; RSSSF is browse-only.

## Operating sequence

1. Complete source-specific technical discovery and schema/coverage inventory.
2. Build or reuse adapters only where public/credentialed access is technically available; never bypass login, paywall, CAPTCHA, anti-bot controls, IP blocks or rate limits.
3. Preserve raw-source provenance, file hashes, timestamps, competition/season scope and identity evidence.
4. Keep all candidate identities unreviewed; no automatic aliases or canonical links.
5. Promote only after fixture identity, UTC kickoff, lifecycle, completeness and feature-readiness checks. The prediction model weights remain unchanged.

The complete machine-readable catalogue and schema are stored alongside this document.
