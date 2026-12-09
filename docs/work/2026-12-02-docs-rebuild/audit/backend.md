# Backend audit, 2026-12-02

Scope: `wattprint-fastapi` (FastAPI + TimescaleDB) and `wattprint-agent` (text2sql service). Read-only. Voice and the former provider are treated as being removed (uncommitted edits by another agent are untouched). Paths are relative to each repo; `agent:` = wattprint-agent. Tests were not run; tool hooks reported ruff errors in another agent's untracked `scripts/nilm_e0.py` and `tests/test_nilm_e0.py` (not touched).

## 1. As-built architecture

### 1.1 Runtime services (fastapi `docker-compose.yml`)
| Service | Image / command | Port | Role | Evidence |
|---|---|---|---|---|
| db | timescaledb 2.31 pg18 | 11096 | all app data (schemas `public`, `ai`; roles app/ingest/copilot_ro/ai) | docker-compose.yml:17-44 |
| keycloak-db, keycloak 26.2 | realm import `keycloak/realm` | 11095 | identity (OIDC); clients wattprint-mobile, wattprint-web, wattprint-demo-admin | :46-111 |
| mailpit | dev SMTP | 11099 | catches Keycloak mail (dev) | :113-119 |
| api | `alembic upgrade head && uvicorn app.main:app` | 11093 | REST + 2 SSE streams, prefix `/api/v1` | :121-159, app/main.py:36-47 |
| replay | `python -m scripts.replay_refit` | - | plays REFIT CSV into demo homes' meters every 5 s (the only live "meter") | :161-177, scripts/replay_refit.py |
| insight | `python -m app.modules.insight.worker` | - | 11 timed jobs (below) | :179-201, app/modules/insight/worker.py:29-41 |
| nilm | `python -m app.modules.nilm.worker` (CPU torch) | - | disaggregates each home's main meter into device estimates every 60 s | :203-226, app/modules/nilm/worker.py:93-128 |
| text2sql (external, other repo) | wattprint-agent `backend` | 11101 via host.docker.internal | free-form data questions | docker-compose.yml:6,144-145; app/config.py:88 |
| OpenRouter / OpenWeather / Telegram / SMTP | outbound HTTP | - | LLM, weather, maintainer alerts, mail | app/common/outbound.py:24-30 |

### 1.2 API modules and public routes (prefix `/api/v1`, all JWT unless noted)
Auth chain: `get_claims` (JWKS, aud, azp) -> `provision_user` -> `Membership` (one home per user, `uq_home_member_user_id`) -> `WritableMembership` (not viewer) / `DetailedMembership` (not daily) (app/modules/auth/dependencies.py:26-58, app/modules/home/dependencies.py:13-41).

| Module | Routes (method path) | Evidence |
|---|---|---|
| health | GET /health (public) | app/routers/health.py:9 |
| users | GET /users/me; GET,PATCH /users/me/preferences; GET /users/me/consents; PUT /users/me/consents/{purpose}; GET /users/me/outbound; DELETE /users/me; GET /users (admin) | auth/routes/user.py:18-61 |
| demo | GET /demo/homes (public); POST /demo/homes/{key}/view; POST /demo/homes/{key}/guest (no token, header X-Demo-Secret) | auth/routes/demo.py:16-41 |
| homes | GET,PATCH /homes/current; GET /homes/current/privacy; DELETE /homes/current/history; POST /homes/current/invites; POST /homes/invites/accept; GET /homes/current/members; PATCH,DELETE /homes/current/members/{user_id}; DELETE /homes/current/membership; GET /homes/provinces | home/routes/home.py:25-87 |
| energy | GET /energy/overview, /series, /stream (SSE), /devices, /devices/{id}, /activity, /weather | energy/routes/dashboard.py:24-57, devices.py:42-70, weather.py:17 |
| expected | GET /expected (P10-P90 kWh per hour vs measured) | expect/routes/__init__.py:18 |
| billing | GET /billing/current, /history, /forecast, /devices/forecast | billing/routes/bill.py:13-54 |
| insights | GET /insights/alerts; PATCH /alerts/{id}; POST /alerts/{id}/feedback; GET /insights/cohort; POST,GET /insights/plans, /plans/basis, /plans/history, /plans/current, /plans/{id}; DELETE /plans/current; GET,POST /insights/watches; DELETE /watches/{id} | insight/routes/*.py |
| copilot | POST /copilot/chat (SSE); GET,PATCH,DELETE conversations; DELETE /copilot/conversations; PUT /copilot/messages/{id}/feedback; (voice: POST /voice/transcribe, GET /messages/{id}/speech, being removed) | copilot/routes/copilot.py:44-219 |
| ops | none: router is empty | ops/routes/__init__.py:3 |

Totals: about 62 routes in 8 live routers. The router for `ops` is registered (app/main.py:44) but exposes nothing; ops is a library (`ops.api`: `ingest_readings`, `ingest_estimates`, scenarios) used by scripts and the NILM worker.

### 1.3 Data stores
| Store | Content | Evidence |
|---|---|---|
| TimescaleDB `public` | identity (tb_users, tb_user_preference, tb_consent, tb_outbound_log); home (tb_home, tb_home_member incl. role owner/member/viewer and detail daily/hourly, tb_home_invite, tb_meter, tb_device, cat_device_type, cat_province); energy (tb_series, tb_reading hypertable, tb_device_estimate hypertable, continuous aggregates, tb_inference_run, tb_weather_hourly, tb_home_weather_hourly); billing (tb_tariff_plan/version/tier, tb_bill, tb_bill_item); insight (tb_alert, tb_alert_feedback, tb_watch, tb_savings_plan, tb_forecast_snapshot, tb_cohort_stat, tb_device_cycle, tb_notification_log); expect (tb_expect_model, tb_expect_hourly); nilm (tb_nilm_model); ops (tb_ingest_batch, tb_ingest_checkpoint, tb_demo_scenario); knowledge (tb_document, tb_chunk pgvector 1024-d); tb_scope_token | each `__tablename__` under app/modules/*/models and app/models |
| `ai` schema | ai_conversation, ai_message, ai_tool_call, ai_speech (voice, removed) and a star copy: dim_home, dim_device, fact_energy views | copilot/models/model_copilot.py:59-120; alembic/versions/ai/* |
| `copilot_ro` views | home-scoped read-only views, scoped by `app.copilot_token` | alembic/versions/public/20261101_4d7b1e9a3c52_roles_and_copilot_views.py:20-36 |
| Files | NILM model bundles under `dataset/models/nilm` (NILM_MODEL_DIR); demo CSVs (dataset is 11 GB in the repo dir) | docker-compose.yml:131,224 |
| Qdrant, Postgres 17 metadata (agent repo only) | see section 1.5 | agent: compose.yaml:21-41 |

### 1.4 Background jobs (insight worker; Postgres advisory lock per job, poll 60 s)
| Job | Every | Does | Evidence |
|---|---|---|---|
| bills | 1 h | price ended/running cycles into tb_bill | insight/worker.py:30, jobs.py:56 |
| expect_train | 24 h | fit home and device expected-usage models (LightGBM) | :31, jobs.py:105 |
| expect | 1 h | hourly expected kWh; freeze savings plan days | :32, jobs.py:117 |
| forecasts | 24 h | snapshot cycle bill forecast | :33, jobs.py:132 |
| cohorts | 24 h | peer-home statistics | :34 |
| alerts | 5 min | detectors: standby, unexplained load, tier near, usage anomaly, device anomalies | :35, detectors.py:513 |
| watches | 1 min | check user thresholds (incl. LLM-written SQL as copilot_ro) | :36, watches.py:96 |
| mail | 1 min | alert mail and weekly mail | :37, jobs.py:152 |
| upkeep | 1 h | prune scope tokens, watches, speech, outbound log | :38, jobs.py:177 |
| cleanup | 24 h | tiered row deletion, only if RETENTION_TIERS | :39, jobs.py:157 |
| nilm_lag | 24 h | Telegram alert to maintainers if NILM lags a meter by 20 days | :40, jobs.py:166 |
| NILM worker | 60 s | per home: read main meter, run bundle, write estimates; backoff 1..10 min; NO advisory lock | nilm/worker.py:93-128 |
| Timescale policies | - | compression, retention, aggregate refresh | alembic public/*compress*, scripts/apply_retention.py |
| Scripts (manual) | - | seed_demo_homes, replay_refit, backfill_nilm, ingest_documents, import_refit_weather, seed_demo_plans, scenario | scripts/README.md |

### 1.5 wattprint-agent (text2sql)
| Item | Fact | Evidence |
|---|---|---|
| Services | postgres 17 (5432), qdrant 1.20 (6333, no API key), backend (8000/8001), frontend Next.js (3000), ingestion-worker; profile `simulation`: warehouse-db, airflow | agent: compose.yaml:21-144 |
| Modules (10) | database_connection, data_dictionary, business_model, data_lineage, metric_management (Superset), glossary_management, expert_rule_management, own_knowledge, text2sql, conversation | agent: backend/main.py:62-72 |
| Routes | about 90, prefix /api/v1; only own-knowledge (X-Own-Knowledge-Key) and text2sql chat (optional X-Service-Key) are guarded | agent: router_chat.py:20-28, own_knowledge/dependencies.py:14-33 |
| Stores | Postgres `public` (about 35 tables) + `technical` (ingestion_jobs, chat_checkpoints, orphan query_datasets); Qdrant one collection `text2sql_semantics_v1` | agent: models, qdrant_repository.py:23 |
| External | OpenRouter (chat, embeddings, rerank), Presidio PII masker (no NER), optional Superset REST, source DBs via psycopg | agent: get_chat_models.py:15, pii_masker.py:11, source_query_repository.py:52 |
| Worker | polls 2 s; topics table/column 900 s, metric/glossary/rule 300 s, own_knowledge 120 s; SQLAlchemy after_flush trigger enqueues jobs | agent: worker.py:60-103, ingestion_triggers.py:102-149 |
| Frontend screens | `/` connections; `/connections/[id]` overview, chat, dictionary, glossary, rules, metrics, model, lineage, own-knowledge, settings | agent: frontend/app |
| Link to WattPrint | WattPrint calls POST /api/v1/text2sql/chat/stream (query_data) and /chat (custom watch SQL) with connection_id + scope_token; no user_id so no turn stored | fastapi: copilot/services/tools.py:686,809-850,955,972-999 |

## 2. Business flows end to end

| # | Flow | Trigger | Modules and data | Evidence |
|---|---|---|---|---|
| F1 | Sign in / account provisioning | user logs in at Keycloak (Google or password) | Keycloak token -> api `provision_user` creates tb_users on first call | auth/dependencies.py:39-46, services/user.py:11 |
| F2 | Demo visitor (guest) | dashboard calls POST /demo/homes/{key}/guest with web client secret | Keycloak admin API creates 24 h guest user (cap 500, 20/min, 5/visitor) -> password grant -> viewer row on the demo home; expired guests purged on next create | auth/services/demo.py:228-260 |
| F3 | Demo view by signed-in account | POST /demo/homes/{key}/view | viewer HomeMember row moves to the demo home (refused for real members) | demo.py:104-131 |
| F4 | Meter data in | replay container (demo) every 5 s | REFIT CSV + scenarios -> `ops.ingest_readings` (COPY to staging, dedupe) -> tb_reading -> continuous aggregates | scripts/replay_refit.py, ops/services/ingest.py:47-60 |
| F5 | NILM disaggregation | nilm worker poll | main-meter series -> bundle (GRU/NILMFormer) -> tb_device_estimate + tb_inference_run checkpoint -> SSE `nilm.updated` | nilm/worker.py, services/runner.py:202-328 |
| F6 | Live dashboard | web opens /energy/overview, /series, /stream | membership detail check (daily members get day buckets only, stream ends if cut to daily); 3 s DB poll | energy/routes/dashboard.py:24-102 |
| F7 | Bill, forecast, tier crossing | web GET /billing/*; insight job bills/forecasts | readings x tariff tiers by version (VAT split per segment) -> tb_bill, tb_forecast_snapshot | billing/services/bill.py:261, forecast.py |
| F8 | Expected usage and anomaly alerts | insight jobs expect_train/expect/alerts | LightGBM per home/device + weather -> tb_expect_hourly -> detectors -> tb_alert (open/ack/resolved) -> mail | insight/services/detectors.py:513, mail.py |
| F9 | Alert feedback | PATCH /alerts/{id}; POST /alerts/{id}/feedback | ack; "not_anomaly" makes that kind less eager | insight/routes/alerts.py:57-80, services/feedback.py |
| F10 | Watches (user thresholds) | POST /insights/watches or Wappi tool create_watch | tb_watch -> 1-min job measures (bill, kWh, power, device runs, or LLM SQL via copilot_ro) -> fires -> mail | insight/services/watches.py:96-292 |
| F11 | Savings plan | Wappi propose_plan (card) -> user POST /insights/plans | device advice from device_forecast -> tb_savings_plan; expect job freezes days; /plans/current, /history | insight/services/plans.py:194-396 |
| F12 | Cohort comparison | GET /insights/cohort | daily cohort job over similar homes | insight/services/cohort.py |
| F13 | Wappi chat | POST /copilot/chat | consent check -> PII redact -> store question -> SSE; guard (regex injection + Llama Guard) -> LLM tool loop (max 4 rounds, 17 tools incl. query_data) -> widgets, sources -> store answer, ai_tool_call; outbound logged | copilot/routes/copilot.py:44-67, services/chat.py:308-473, tools.py:1140 |
| F14 | Free-form data question | Wappi tool query_data | ScopeToken(home, detail) committed -> text2sql service -> LLM writes SQL -> guard -> read-only run over copilot_ro views -> chart widget | tools.py:809-876; agent: chat_service.py, sql_guard.py |
| F15 | Law/tariff lookup | Wappi tool search_documents | pgvector search over tb_chunk (scripts/ingest_documents.py fills it) | tools.py:885, copilot/services/documents.py |
| F16 | Conversation mgmt and rating | GET/PATCH/DELETE conversations; PUT feedback | thumbs-down optionally sends question+answer to maintainers on Telegram (user opt-in flag) | copilot.py:70-128 |
| F17 | Consent and outbound transparency | PUT /users/me/consents/{purpose}; GET /users/me/outbound | tb_consent (versioned wording), tb_outbound_log; every external call goes through `outbound` | common/outbound.py:16-160 |
| F18 | Household sharing | owner POST /homes/current/invites -> member POST /homes/invites/accept | 10-char code (hash stored, 7 days, 10 tries/15 min); joins as member with detail=daily; owner PATCHes detail; remove/leave deletes the person's watches and conversations | home/services/members.py:46-168 |
| F19 | Privacy controls | GET /homes/current/privacy; DELETE /homes/current/history | what is kept and since when; owner erases readings before a day (not for demos) | home/services/home.py:78-112, energy/services/erase.py |
| F20 | Account deletion | DELETE /users/me | refuse if owner has members; erase readings, ai dims, ingest batches, home; unlink meter; delete user; then Keycloak | auth/services/account.py:22-73 |
| F21 | Weather | GET /energy/weather; insight cadence | OpenWeather by province; imported hourly for demo | energy/services/weather.py |
| F22 | Maintainer ops alerts | nilm_lag job, thumbs-down | Telegram | common/notify.py, jobs.py:166 |
| F23 | Agent admin flows (agent repo) | operator in agent frontend | register DB -> sync metadata -> dictionary (manual or LLM autofill) -> metrics/glossary/rules (draft-approve-revoke) -> auto-ingest to Qdrant -> chat; lineage and business model canvases; own-knowledge review | agent: flows 1-12 in its audit |

Gap found: no endpoint creates a home, claims a meter, or accepts real meter readings. Homes exist only through `scripts/seed_demo_homes.py`; real-device onboarding is not in this backend. Any BA onboarding flow is therefore "to be built", not as-built.

## 3. Findings, ranked

### 3.1 Bugs and correctness
| Sev | Finding | Evidence |
|---|---|---|
| Med | NILM worker has no advisory lock (the insight worker has): a second `nilm` container would double-process every home | nilm/worker.py:93-128 vs insight/worker.py:17-59 |
| Med | Owner cannot delete the account while any demo viewer or member exists in the home, and viewers count as "others" | auth/services/account.py:34-40 |
| Low | Per-process in-memory rate limits (invites, demo guests, voice) multiply by worker count; each is marked `shortcut:` | home/services/members.py:33, demo.py:42, copilot.py:137 |
| Low | `DOC_SOURCES` module-global dict grows with every document cited | copilot/services/tools.py:880 |
| Low | `GET /users` accepts any `limit` (admin only) | auth/routes/user.py:62 |
| Low | Stream does 2 sessions and 2 queries per 3 s per open stream; fine for demo, not for many viewers (marked shortcut) | energy/routes/dashboard.py:75-96 |
| Low | Docker compose `CONSENT_ENFORCED` and `RETENTION_TIERS` default false; fresh deploy sends data to OpenRouter without consent unless .env sets it | docker-compose.yml:12-13, app/config.py:87 |
| High (agent) | text2sql: deleting a table fires no re-index trigger; deleting a connection leaves its Qdrant points | agent: ingestion_triggers.py:59-64,104; qdrant_repository.py:99-101 |
| Med (agent) | orphan table `technical.text2sql_query_datasets` (migration, no model) makes `alembic check` fail | agent: migrations 7e4c1a9b5d32, common/migration.py:4-11 |

### 3.2 Security
| Sev | Finding | Evidence |
|---|---|---|
| High | agent: about 90 routes have no authentication (connection CRUD incl. PATCH of the URI that WattPrint's Wappi uses, metadata sync, conversations, LLM-spending routes). Second port can bind 172.17.0.1, reachable from every container on the host | agent: backend/main.py:62-72, core/security.py empty, compose.yaml:55 |
| High | agent: chat is open when `TEXT2SQL_SERVICE_KEY` is empty, which is the default on both sides | agent: router_chat.py:22-25, compose.yaml:17; fastapi: app/config.py:90, docker-compose.yml:8 |
| High | agent: conversation IDOR: `user_id` is a client string; list and detail return stored unmasked rows | agent: conversation_service.py:217-221,329-339 |
| Med | API process and workers connect as the Postgres superuser (`POSTGRES_USER`), so the least-privilege roles (wattprint_app, ingest, ai) exist but are not used at runtime; comment still says tokens are "issued by wattprint_app" | docker-compose.yml:126,168,184,212; copilot/models/model_copilot.py:32 |
| Med | Wappi SQL isolation depends on the agent's registered connection being `wattprint_copilot_ro`; nothing in code enforces it; the role is only safe with token scoping (fail-closed to 0 rows) | agent README:129; 20261101_4d7b1e9a3c52...py:20-36 |
| Med | LLM-written SQL stored in tb_watch.sql_text and re-run every minute as copilot_ro, READ ONLY, 5 s timeout, wrapped in a subquery with LIMIT 2; residual risk is prompt injection steering the SQL within the home's own views | insight/services/watches.py:96-140 |
| Med | agent: SSRF and port scan via POST /database-connections/test; PII masker misses VN IDs, bank accounts, names, addresses by value; no NER | agent: connection_service.py:42-68, pii_masker.py:26-41 |
| Med | agent: SQL guard allows `version()`, `current_user`, `generate_series(1,1e11)` (limited only by statement timeout); no bypass found | agent: sql_guard.py:8-12,65-75 |
| Low | Demo guest endpoint is public with a shared secret header and per-process caps; constant-time compare used | auth/routes/demo.py:31-41, services/demo.py:232 |
| Low | Qdrant has no API key; agent `warehouse-db` and Airflow have default passwords (profile simulation) | agent: compose.yaml:38-44,115,143 |
| Info | Keycloak realm allows self-registration (README says off) | keycloak realm json:14 |
| Info | `.env` files exist locally in both repos and are git-ignored (not tracked) | .gitignore, agent .gitignore:13 |

### 3.3 Dead code and features to delete or park
| Item | Why | Evidence |
|---|---|---|
| `app/core/database.py`, `security.py`, `setting.py`, `app/routers/__init__.py`, `app/common/__init__.py` | 0-byte files; `app.core` is imported nowhere (config lives in app/config.py, DB in app/database.py) | wc -c = 0 |
| Repository layer: `BaseRepository` + 29 repo files | only `UserRepository` is used outside `repositories/`; services use SQLAlchemy directly | app/common/base_repository.py; auth/services/user.py:7 |
| Tables/models `tb_suggestion`, `tb_suggestion_feedback`, `tb_savings_measure` | only exported in copilot/api.py, no reader or writer; superseded by tb_savings_plan | copilot/models/model_copilot.py:139,169,190 |
| `tb_device_alert_rule`, `cat_metric` | only their own repositories reference them | home/models/model_device_alert_rule.py:17, model_metric.py:11 |
| `ai.dim_home`, `ai.dim_device`, `ai.fact_energy` + `ai` role views | referenced only by account deletion; Wappi reads `copilot_ro` views, not the star schema | auth/services/account.py:43-49 |
| `ops` router | registered, zero routes | ops/routes/__init__.py:3, main.py:44 |
| Voice (ai_speech, /voice/*, speech cache, prune_speech, wappi_speak.py) | being removed | copilot.py:152-219 |
| 21 `scripts/nilm_*.py` research probes | not in scripts/README.md, not used by app; research output belongs in docs/work or a research repo | scripts/nilm_*.py |
| `dataset/` (11 GB, REFIT CSVs, research_v1) beside the app | demo data and training code in the service repo; docker mounts it read-only into api, nilm, replay | docker-compose.yml:157,176,224 |
| agent: own_knowledge clarification/agent endpoints, glossary/rule `/discovery`, `/ingestion/*`, `/retrieve`, `metric_management` Superset, `simulation/`, hello-world `backend/__init__.py`, Superset branding in app title | no caller in frontend or WattPrint | agent: main.py:54, source_query_repository.py:74 |
| agent: two lineage models (business_model.lineage_edges and data_lineage.transformations) | overlap | agent: models listed |
| agent: Fernet decrypt + engine creation duplicated 4 times | refactor to one helper | agent: connection_service.py:43, metadata_service.py:133,176, lineage_service.py:181 |
| `docker-compose.yml` api command uses `--reload` and bind-mounts source | dev setting in the file that also starts Keycloak "Production mode" | docker-compose.yml:154-159, :67 |

### 3.4 Process
| Finding | Evidence |
|---|---|
| CI runs only ruff and boundary check; the 794-test suite is not in CI | .github/workflows/ci.yml:17-22 |
| Module boundary check only tests import paths (`api.py`), but the README graph lists mutual imports home<->billing<->copilot<->insight that rely on lazy imports | scripts/check_boundaries.py:23, home/services/members.py:137,149 |

## 4. What existing docs state that is wrong

### 4.1 wattprint-fastapi
| Doc file:line | Claim | Reality | Fix |
|---|---|---|---|
| AGENTS.md:13 | 512 passed, 1 skipped | 794 test functions (static); pytest not run | rerun and update |
| README.md:13-14 | docs/system/architecture and docs/soa describe a target architecture not in code | both now describe as-built (architecture/README.md:1-3, soa/README.md:3) | update |
| README.md:7 | text2sql repo is wattprint-text2sql-mcp | repo is wattprint-agent (architecture/README.md:14) | rename |
| README.md:59,47,90 | schema ai holds voice; voice answers 503 | voice removal in progress | update after removal |
| README.md:62,146,218-220 | migrations live in versions/{public,ai,updates} | 3 more revisions in alembic/versions root | update |
| README.md:140-151 | folder tree: main, config, database, modules, routers | app/ml, app/common, app/core, app/models exist | update |
| README.md:180-182 | self-registration off; clients mobile+api | realm: registrationAllowed true, plus web and demo-admin clients | update |
| README.md:210-212 | duplicated broken sentence fragment | - | delete |
| app/modules/README.md:9,13,18,22 | import graph and job list | home imports auth, billing, copilot, energy, insight; insight also imports nilm; more mutual pairs; jobs also cleanup, nilm_lag | update |
| .claude/rules/data.md:12 | screens never read raw tb_reading | energy/services/meter.py:253,272 read raw (latest, stream) | add exception |
| .claude/rules/copilot.md:8,13 | README section name; voice 503 | section is "Trợ lý Wappi"; voice removed | update |
| docs/keycloak-auth.md:41,67,78 | future AI service shares JWKS; 319 tests; web only calls Overview | text2sql uses X-Service-Key; 794 tests; about 62 routes in use | update or delete |
| docs/database-design.md:5,56,77,155 | paths app/services/* | app/modules/<m>/services/* | update |
| docs/database-design.md:28-29 | Now screen polls, no realtime | SSE /energy/stream (dashboard.py:57) | update |
| docs/database-design.md:38 | series_id small integer | uuid (model_series.py:45) | update |
| docs/database-design.md:85-92,247 | two tariff versions; no proration; VAT 8% unconfirmed | three versions (2027 at 10%); prorated (bill.py:78-102); confirmed in legal-basis.md:14 | update |
| docs/database-design.md:112-113,248-249 | copilot SQL executor not written | external text2sql agent does it | update |
| docs/database-design.md:317; guide:13 | 26 revisions | 58 revision files | update |
| docs/database-design-guide.md:44-49,56,63,66,110 | only REFIT seed; NILM has no code; old paths | seed_demo_homes + replay; nilm worker exists (nilm/worker.py); paths under app/modules | update |
| docs/database-design-guide.md:187,208,215,279,313 | role owner/member; kind "tb_device"; conversation columns; 254 db tests | owner/member/viewer; kind 'device'; plus pinned, updated_at; 260 | update |
| docs/database-design-guide.md §5 (176-301) | table catalogue | missing tb_watch, tb_savings_plan, tb_notification_log, tb_alert_feedback, tb_expect_*, tb_nilm_model, tb_home_weather_hourly, tb_user_preference, tb_demo_scenario, cat_province, ai_speech | add |
| docs/rag-research.md:16-17,50; docs/chatbot-eval.md:48-52,69 | former-provider fallback and judges | removed; chatbot-eval is a dated measurement | add historical note |
| docs/WattPrint Pitch Deck.md:29,30,54,87,105 | 6-tier tariff | 5 tiers since 2026-11-01 (tariff_doc_code.py:18) | note as historical |
| Obsolete as a whole | docs/database-audit.md (1340 lines, PG17 build log, energy/ops schemas), docs/database-design.md sections 1-6 (duplicates the guide), docs/nilm-eval.md (2026-11-17 snapshot of houses 2 and 5), docs/PROJECT_CONTEXT.md | candidates to archive or delete | - |
| Checked fine | docs/soa/*, docs/system/architecture/README.md, legal-basis.md, keycloak-auth.md decisions | - | - |

### 4.2 wattprint-agent
| Claim | Where | Contradiction |
|---|---|---|
| Postgres holds service metadata in schema `technical` | agent README.md:15 | 2 model tables in `technical`, about 35 in `public` |
| encryption and connection API "will be added" | agent README.md:119-120 | implemented (connection_service.py:83, router_database_connection.py:41) |
| WattPrint calls /chat/stream | agent README.md:126 | also /chat (fastapi tools.py:955,988) |
| routes do not use the formatter | agent docs/handbook/hanh-vi-api.md:32 | conversation_service.py:13,204 uses iso_datetime |
| all modules except own_knowledge unauthenticated | agent docs/handbook/hanh-vi-api.md:3 | chat has optional X-Service-Key (router_chat.py:20-28) |
| database_connection is the first business module | agent docs/handbook/kien-truc.md:25 | 10 modules now |
| `alembic check` is a working manual check | agent AGENTS.md:53, du-lieu-va-migration.md:27 | orphan table likely makes it fail (not run) |
| Verified OK | 11 routers, eight agent tools, six topics, 374 tests | matches code |

Not checked: live DB state (Timescale jobs, copilot_ro views), pytest/alembic check results, agent UI behaviour.
