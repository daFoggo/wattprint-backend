# Diagram redo plan

## Group 1 (wattprint-fastapi/docs/diagrams: system, architecture, flow, sequence)

Profile wattprint (green accent, Geist titles, paper #ffffff). One accent per diagram, 1-2 focal nodes. Source is the HTML; SVG exported with export_svg.py. Same-view duplicates merged: system.html into architecture-containers.html, reading-flow.html into db-write-read-path.html, wappi-chat.html into wappi-copilot-sequence.html (README refs repointed).

| File | Type | Size | Forced out by the budget |
|---|---|---|---|
| architecture-containers | Architecture (overview) | doc-inline 960x600 | mailpit (dev only), Keycloak own Postgres, the three workers fold into one node (detail in architecture-workers), landing/dashboard split of the web |
| architecture-workers | Architecture (detail) | doc-inline 960x600 | the 11 insight jobs (table in docs/system/architecture/README.md), CSV source of replay, Keycloak and Text2SQL |
| db-write-read-path | Architecture (data flow) | doc-wide 1280x720 | source nodes become sublabels of the ingest functions, 1m/1h/1d cascade shown as one node per table, billing/energy module names |
| nilm-pipeline | Steps (7 stages, focal = bundle) | doc-wide 1280x720 | model file layout, held-out score JSON, run table columns, retry timing moves to the italic note |
| envoy-gateway | Architecture (proposed design, not deployed) | doc-inline 960x600 | per-route timeout/retry values (not in sources), health check, breaker, RabbitMQ and Postgres of the old plan |
| keycloak-pkce-sequence | Sequence, 3 lifelines, English (doc is English) | doc-inline 960x600 | browser as a separate lifeline (redirects are labelled), refresh-token rotation, guest login, mobile secure storage |
| wappi-copilot-sequence | Sequence, 5 lifelines, 1 LOOP fragment | doc-wide 1280x720 | the 17 tool names, LLM provider fallback, history cut at 12 messages, conversation storage, voice (suspended) |

## Group 2

Skill: diagram-design, profile wattprint (green accent, Geist titles), light skin. All 12 are HTML-first, SVG exported with export_svg.py, no hand-written SVG. self_check.py and verify_geometry.py clean on every file; each PNG render was read.

| Diagram | Type | Size | Plan line (what the budget forces out) |
|---|---|---|---|
| ba-flows-access | Swimlane | doc-inline 960x600 | 3 lanes, 7 flows (C1-C4, B1-B3); B1 focal. Dropped: C13/C14 (logout, mobile login) |
| ba-flows-member-views | Swimlane | doc-inline 960x600 | 2 lanes, C5/C6/C7/C9 to B6/B7/B8/B13; B13 focal. Forced out: B5, B9 to B12, B14 to B17 (table in business-flows.md carries them) |
| ba-flows-owner-system | Swimlane | doc-inline 960x600 | 5 lanes, 8 flows; B18 and B20 focal (they have detail figures). Forced out: B22 notify |
| ba-b13-wappi-chat | Sequence | doc-wide 1280x720 | 5 lifelines, 11 messages, 1 loop fragment; API focal, one accent message. Forced out: decline path (guard unsafe), failure path (503), non-agent tools |
| ba-b18-home-share | Swimlane | doc-inline 960x600 | owner / backend / new member, 7 steps, one check node with 3 exits; Forced out: PATCH member to full, 403 guest_cannot_join |
| ba-b20-account-delete | Flowchart | doc-inline 960x600 | 3 decisions, 1 step, 3 outcomes (two 503 merged); 204 accent. Added the missing-Keycloak-secret check from account.py:30 |
| db-er-home-devices | ER | doc-wide 1280x720 | 6 entities, tb_home focal. Forced out: tb_home_invite.used_by FK, tb_device.merged_into_id self-FK line, cat_* tables |
| db-er-measurements | ER | doc-wide 1280x720 | 6 entities, tb_series focal, 2 hypertables as soft links. Forced out: tb_inference_run, tb_nilm_model, cat_metric |
| db-er-billing | ER | doc-wide 1280x720 | 7 entities, tb_bill focal. Forced out: tb_bill.computed_at/vat_amount/coverage columns |
| db-er-alerts-wappi | ER | doc-wide 1280x720 | 7 entities, tb_alert and ai_conversation focal. tb_suggestion removed (not written since 2026-11-24) and tb_alert_feedback added. Forced out: ai_speech, tb_scope_token, tb_alert.device_id link |
| privacy-data-flow | Architecture | doc-wide 1280x720 | 9 nodes, 9 arrows, 2 zones (inside / outside); gate node focal. Former provider removed (gone 2026-12-02). Forced out: reader roles, forecast and bill retention, tb_device_cycle 90 d, audio 30 d (voice suspended) |
| granularity-risk (docs/eval/legal/privacy) | Heatmap | doc-wide 1280x720 | 3 panels x 3 rows x 4 houses from granularity-risk.csv, one focal cell (away, daily, house 5). Script no longer writes the SVG |

Split decision for the 6 BA files: kept. Three actor overviews cannot merge (15+ nodes > 9) and each detail flow needs its own grammar (sequence, swimlane, flowchart). ba-flows-member-views is the thinnest figure (four straight arrows); kept because Hình 2 in business-flows.md cites it and it now carries the role rules (daily, viewer) a table row cannot show next to the screen.

## Group 3 (docs/course/soa/report/figures: SOA target architecture, chapter 8)

Profile wattprint (green accent, Geist). Destination Word report on a landscape A4 page: size print-a4-landscape 1120x792, no scaled copy of any doc-inline file. Smallest label is 9 px (dense annotation range), about 7 pt once the builder fits the figure to the 27.7 cm box; node names 12 px. Source is the HTML, SVG exported with export_svg.py. self_check and verify_geometry clean on all three.

| File | Type | Size | Forced out by the budget |
|---|---|---|---|
| target-architecture | Architecture (overview, 7 nodes, 12 arrows, accent on Envoy and RabbitMQ) | print-a4-landscape 1120x792 | Keycloak and its two arrows, Text2SQL agent, account to energy demo-view call, insight/nilm/replay (inside energy), per-route routes (in table 8.8), replies of energy and copilot on events (double-headed arrows) |
| deletion-saga | State machine, lifecycle phase map (3 rail states, 2 recovery states, 2 terminal, 10 transitions, accent on DONE) | print-a4-landscape 1120x792 | step 0 rule checks (409/503 before any saga row), sweeper resend from ENERGY_ERASED (drawn from REQUESTED only), copilot step as its own state (it is the ENERGY_ERASED to IDENTITY_DELETING edge), step numbers per action (table 8.7) |
| event-flow | Sequence, 4 lifelines, 12 messages, 1 OPT fragment (account.member.removed fan-out and poison message to DLQ) | print-a4-landscape 1120x792 | the other six routing keys (table 8.6), saga replies, privacy.outbound.recorded, version ordering, outbox publisher loop detail |

## Group 4 (SOA report figures, docs/course/soa/report/figures, as-built)

Profile wattprint. Destination: the builder (build/build_report.py) puts every figure on an A4 landscape page, box 27.7 x 15.2 cm, trims the empty margin and scales to fit. print-a4-landscape (1120x792) would print the 8 px labels at about 4.4 pt, so every figure uses `fit` (viewBox 940 wide, standard/print ramp 12/9/8) sized so the trimmed content is at most 880 x 470 units. Smallest label (8 px arrow label) in pt on that page, measured on the exported SVG with the builder's trim: arch-overview 7.02, deployment 7.14, db-er-home-devices 7.13, db-write-read-path 7.13, envoy-gateway 7.14, failure-timeouts 7.86, keycloak-pkce-sequence 7.66, wappi-sequence 7.09, account-delete-sequence 7.48. (At a 16 cm portrait text width the same files would print 8 px at about 5 pt; they cannot reach 7 pt there without dropping the ramp.)

| File | Type | Size | Forced out by the budget |
|---|---|---|---|
| arch-overview (merged with service-data) | Architecture | fit 940x500 | Envoy (own chapter 7), mailpit, the 11 insight jobs; Keycloak DB, Postgres 17 and Qdrant become sublabels; three workers one node |
| deployment | Deployment, 2 compose zones | fit 940x500 | worker folded into the api node as a chip, keycloak-db and agent data as chips, agent worker/frontend, ports other than service ports |
| db-er-home-devices | ER, 6 entities | fit 940x470 | only key columns per table; tb_home_invite.used_by arrow to tb_users; the old tb_meter to tb_device link was dropped (no such foreign key in the models) |
| db-write-read-path | Architecture (data flow) | fit 940x450 | sources become sublabels of the ingest functions, module paths, billing and energy module names |
| envoy-gateway | Architecture (proposed, dashed zone) | fit 940x470 | per-route timeout and retry (not in sources), health check, breaker |
| failure-timeouts | Architecture (fan-out, 8 nodes) | fit 800x470 | guard 10 s row, Keycloak admin 10 s detail, mailpit detail (full table is in chapter 4) |
| keycloak-pkce-sequence | Sequence, 3 lifelines | fit 880x520 | browser as separate lifeline, refresh rotation, guest login, no activation bars |
| wappi-sequence | Sequence, 5 lifelines, 1 LOOP | fit 940x540 | the 17 tool names, provider fallback detail, history cut, voice; failure rules kept as two notes |
| account-delete-sequence | Sequence, 4 lifelines, 1 ALT | fit 880x500 | the 503 branch is a note (alt allows 2 regions), no activation bars |

Merge: service-data removed (arch-overview now carries the stores). Chapter 2 captions renumbered 2.3-2.6 -> 2.2-2.5, 04-do-tin-cay.md reference "Hình 2.6" -> "Hình 2.5".

## Group 5 (other repos: wattprint-agent, wattprint-nextjs)

Profile wattprint (green accent, Geist titles), light skin. HTML is the source, SVG exported with export_svg.py; self_check.py and verify_geometry.py clean on all four; each PNG render was read. Merged duplicate: text2sql-architecture into kien-truc-container (same container view; README and handbook both point to kien-truc-container.svg). Auth: X-Service-Key shown on the WattPrint arrow, frontend 401 as an italic note, per the agent README and backend/core/security.py.

| File | Type | Size | Forced out by the budget |
|---|---|---|---|
| wattprint-agent/docs/diagrams/kien-truc-container | Architecture (8 nodes, 9 arrows, focal = backend) | doc-inline 960x600 | warehouse-db and airflow (simulation profile), the Superset sync, per-module routers, CORS, the 6 knowledge topics |
| wattprint-agent/docs/diagrams/text2sql-chat | Flowchart (LangGraph, 1 diamond with 3 exits, merge dot, focal = answer_question) | doc-wide 1280x720 | SSE event names, PII masker, sql_guard, LLM calls inside preprocess and synthesize, the Qdrant node (a sublabel of preprocess) |
| wattprint-nextjs/docs/diagrams/web-architecture | Architecture (7 nodes, 1 zone apps/, focal = dashboard) | doc-inline 960x600 | per-package arrows (one dashed arrow to the zone), eslint-config and typescript-config, demo-home guest call, /api/copilot route |
| wattprint-nextjs/docs/diagrams/web-sign-in | Sequence, 4 lifelines, 12 messages, no fragment, accent on the cookie message | doc-inline 960x600 | token refresh in proxy.ts, Google idp hint branch, demo guest sign-in, sign-out, error redirect (?error=oauth) |

## Group 3b (SOA target-architecture figures relaid out for the Word page)

Profile wattprint. The three chapter 8 figures were laid out at print-a4-landscape 1120x792 and printed at about 4.7 pt once the builder trimmed and scaled them to the 27.7 x 15.2 cm box. Each is now a separately laid-out HTML at `fit` (viewBox 940 wide, ramp 12/9/8, trimmed content about 880 x 460). Same facts, no split needed (every figure stays at or under 9 nodes), so no new caption in 08-kien-truc-muc-tieu.md. self_check.py and verify_geometry.py clean; PNG read.

| File | Type | Size | Forced out by the budget | Smallest label (8 px) on the page |
|---|---|---|---|---|
| target-architecture | Architecture, 7 nodes, accent on Envoy and RabbitMQ | fit 940x500 | same cuts as Group 3; the energy to RabbitMQ and DB arrows keep one hop where the account events elbow crosses | 7.14 pt (9 px: 8.03 pt) |
| deletion-saga | Lifecycle phase map, 7 states + start dot, 9 transitions, accent on DONE | fit 940x460 | same as Group 3; guard text only in arrow labels | 7.13 pt (9 px: 8.02 pt) |
| event-flow | Sequence, 4 lifelines, 11 messages, 1 OPT | fit 940x480 | same as Group 3; OPT guard shortened to [handler lỗi mãi] (the queue name is already on the energy.account-events message); the proposed-design tag moved beside copilot lifeline | 7.14 pt (9 px: 8.03 pt) |

## Group 7 (wattprint-nextjs/docs: mermaid removed)

Profile wattprint (green accent, Geist titles), light skin, English labels. HTML source in wattprint-nextjs/docs/diagrams/, SVG from export_svg.py. self_check.py and verify_geometry.py clean; every PNG render was read. Facts from apps/dashboard code (eslint.config.js, lib/dal.ts, features/energy and features/insight), not from the old mermaid.

| File | Type | Size | Forced out by the budget / corrections to the old diagram |
|---|---|---|---|
| layer-dependencies | Dependency graph (UI has 3 parents), 5 nodes, 8 edges, UI focal | doc-inline 960x600 | Old graph missed 3 real imports: features to components/shared, app to lib, app to the UI package. Forbidden imports go in one italic note, not as arrows |
| dashboard-read-path | Sequence, 5 lifelines, 8 messages | doc-wide 1280x720 | User lifeline, Toast, and the Component hand-off. Real code uses requirePermission (not verifySession) and Zod parse in server.ts |
| dashboard-write-path | Sequence, 5 lifelines, 10 messages | doc-wide 1280x720 | Toast and optimistic update. Real order is authorize, then Zod, then backend (old had it reversed); insight actions end in refresh(), updateTag is only used in auth actions |
| route-segment-nesting | Nested, 6 rings, page focal | doc-inline 960x600 | Dashed rings for template.tsx and loading.tsx: files exist in Next.js but apps/dashboard has none |
| Presigned upload (advanced-patterns.md section 2.2) | no diagram: table | n/a | SKILL.md section 2 (a table says the same thing); the flow is a pattern with no implementation in the repo, so no code to draw from |
