# Target SOA design: 3 services behind Envoy

Planner output (opus), 2026-12-02, from the code. **Superseded by [docs/system/architecture/target.md](../../system/architecture/target.md)** (one DB per service, text2sql as fourth service with its own read model, saga rolls back only on a definite 4xx; the shared-DB and 10-minute-timeout rollback in this file are no longer the design) (reviewed; saga over HTTP, role/FK/outbound-log fixes). Kept as the long analysis.

Short version: three services split along lines the code already has: **account**, **energy**, **copilot**. The energy cluster (energy, expect, billing, nilm, ops, insight) stays in one piece. One TimescaleDB instance, one schema and one DB role per service. Envoy keeps its design (jwt_authn, claim_to_headers, local_ratelimit) plus one ext_authz call to account, and routes on today's /api/v1/* paths.

## 1. Coupling that decides the split

Cross-module imports (all via api.py; check_boundaries passes but only checks import paths):

| From | Imports from | Where | What for |
|---|---|---|---|
| auth | home, energy | auth/services/account.py:8-9, demo.py:18, routes/demo.py:6 | delete account and home, show demo home |
| home | auth | home/dependencies.py:7, services/home.py:9, members.py:13 | CurrentUser, User |
| home | billing, energy (lazy) | home/services/home.py:57,79,101-102 | erase history, refresh bills |
| home | copilot, insight (lazy) | home/services/members.py:138-139,149-150 | forget watches/plans, delete conversations when a member is removed or cut to daily |
| energy, insight, copilot, billing, expect | home (Membership*) | energy/dependencies.py:6, insight/routes/*, copilot/routes/copilot.py:15, copilot/services/chat.py:15 | authorization on every request |
| billing | energy, expect, ops, home | billing/services/forecast.py, device_forecast.py | aggregates, expected-use model, weather |
| insight | billing, energy, expect, nilm, copilot, home | insight/services/jobs.py:13-17, detectors.py, plans.py, watches.py | per-home jobs in one transaction |
| copilot tools | billing, energy, expect, insight, home | copilot/services/tools.py:22-39 | every number in an answer |
| nilm | energy, ops | nilm/services/runner.py:15-16 | reads tb_reading, writes estimates, checkpoint in the same transaction |

Data coupling:

| Kind | Evidence | Consequence |
|---|---|---|
| FKs into tb_home / tb_users | every module has FK to public.tb_home.id ON DELETE CASCADE; account deletion relies on the cascade over about 20 tables | 10 FKs cross the proposed lines (4.2) |
| Raw SQL across services | insight/services/mail.py:175,313; insight/services/watches.py:107; auth/services/account.py:43-58; insight/services/jobs.py:34; copilot/services/chat.py:325,342; common/outbound.py:79,91 | each becomes an HTTP call, event or header |
| Raw SQL on tb_home inside energy side | energy erase/retention, expect, insight cohort, nilm runner, ops ingest | tb_home lives with energy data, not identity |
| Views/triggers joining everything | copilot_ro.* views, copilot_ro.current_home(), triggers feeding ai.dim_home/dim_device | energy's read model; text2sql agent reads them as copilot_ro; stay in one DB with energy |
| tb_device | written by NILM (nilm/services/devices.py:51) | devices and meters belong to energy |
| Hypertables, aggregates, checkpoints | tb_reading, tb_device_estimate, *_1m/_1h/_1d; NILM rule: data write and checkpoint advance share one transaction | energy, expect, billing, nilm, ops, insight cannot be pulled apart |
| Dormant tables | tb_suggestion, tb_suggestion_feedback, tb_savings_measure: only model and energy/services/erase.py:21 touch them | leave in public with energy; candidates to drop |

Processes today: api (uvicorn, 9 routers under /api/v1); insight worker (11 jobs: bills, expect_train, expect, forecasts, cohorts, alerts, watches, mail, upkeep, cleanup, nilm_lag; the watches job also connects as copilot_ro); nilm worker; replay (calls ingest_readings in-process; no HTTP ingest route, ops router is empty); text2sql agent (separate repo, reads copilot_ro views).

## 2. The three services

| Service | Owns | Why |
|---|---|---|
| **account** | auth + membership half of home (members, invites, demo viewer, consent, outbound log) | identity, consent, personal data; only two energy-side jobs read it (mail, watch detail) |
| **energy** | home profile (tb_home, devices, meters, catalogues), energy, expect, billing, nilm, ops, insight, copilot data tools; processes energy-api, insight, nilm, replay | one dense cluster on hypertables; splitting means distributed transactions over time-series data |
| **copilot** | chat orchestration, LLM, guard, privacy masking, conversations, voice, document search | owns its tables, only reads numbers (HTTP), already the only module calling an external agent |

Rejected options:

| Option | Why not |
|---|---|
| billing or insight as the third service | insight jobs call billing, expect, energy in-process inside one transaction per home; billing reads continuous aggregates |
| nilm as a service | reads raw tb_reading and advances its checkpoint in the same transaction (.claude/rules/data.md) |
| tb_home in account ("home service") | about 15 raw SQL reads on the energy side plus copilot_ro views and the ai.dim_home trigger turn cross-service |
| copilot tools calling public REST endpoints | tools use internal shapes (pandas frames, forecast drivers) no endpoint returns; large rewrite of about 15 tools. Moving tool execution into energy is a medium move |

Ownership:

| Service | Tables | Processes | DB role |
|---|---|---|---|
| account | account.tb_users, tb_user_preference, tb_consent, tb_outbound_log, tb_home_member, tb_home_invite; new tb_deletion_saga, tb_outbox, tb_processed_message | account-api plus outbox/saga loop in lifespan | wattprint_account (own schema only) |
| energy | everything left in public (tb_home, tb_meter, tb_device, cat_*, tb_series, tb_reading, tb_device_estimate, aggregates, bills, tariffs, expect, nilm, ingest, insight tables, tb_scope_token, dormant tables), ai.dim_*/fact_*, copilot_ro.* views, etl.*; new public.member_ref, public.tb_processed_message | energy-api, insight, nilm, replay | wattprint_app (as today minus account and copilot schemas); wattprint_copilot_ro stays for views |
| copilot | copilot.ai_conversation, ai_message, ai_speech, ai_tool_call, tb_document, tb_chunk; new copilot.tb_processed_message | copilot-api plus hourly prune task | wattprint_copilot (own schema only) |

Energy keeps the public schema so none of the ~40 raw SQL strings and views naming public.* change. Only account and copilot tables move (ALTER TABLE ... SET SCHEMA).

Shared: app/common (exceptions and {detail, code} body, base model, config, new http.py, identity.py, events.py; no business logic) copied into each image; one TimescaleDB instance, 3 schemas, 3 roles (grants make cross-schema reads impossible; test in tests/db/test_roles.py); Keycloak, its DB, mailpit; RabbitMQ (new); Envoy (new, only published port 11093); text2sql agent external (include its compose).

## 3. REST endpoints and 4xx per service

All public paths stay under /api/v1 so the dashboard's single API_BASE_URL does not change. /internal/* is never routed by Envoy.

### account
| Method and path | Source | Business 4xx |
|---|---|---|
| GET /users/me | auth/routes/user.py:18 | 403 inactive_user |
| GET, PATCH /users/me/preferences | user.py:23,28 | |
| GET /users/me/consents, PUT /users/me/consents/{purpose} | user.py:35,40 | |
| GET /users/me/outbound | user.py:47 | |
| DELETE /users/me (saga, section 6) | user.py:52 | 409 home_has_members; new 409 account_deleting |
| GET /users (admin) | user.py:61 | 403 admin_required |
| GET /demo/homes, POST /demo/homes/{key}/view, POST /demo/homes/{key}/guest | auth/routes/demo.py | 404 demo_home_not_found, 409 demo_not_for_members, 403 demo_forbidden, 429 demo_rate_limited, 503 demo_full |
| POST /homes/current/invites | home/routes/home.py:53 | 403 home_owner_required, 403 demo_home_read_only |
| POST /homes/invites/accept | home.py:58 | 409 already_has_home, 403 guest_cannot_join, 404 invite_invalid, 429 invite_rate_limited; new 409 home_closing |
| GET /homes/current/members, PATCH/DELETE /homes/current/members/{user_id}, DELETE /homes/current/membership | home.py:63-82 | 403 home_read_only, 404 member_not_found |
| GET /internal/authz (Envoy ext_authz) | new; reuses get_current_user + get_membership | 401, 403 inactive_user, 503 identity_provider_unavailable |
| GET /internal/homes/{id}/recipients, GET /internal/recipients/weekly | new; SQL moves from insight/services/mail.py:175,313 | |
| GET /health | new | |

### energy
| Method and path | Source | Business 4xx |
|---|---|---|
| GET /homes/current, GET /homes/current/privacy, PATCH /homes/current, DELETE /homes/current/history, GET /homes/provinces | home/routes/home.py:25-47,87 | 403 home_owner_required, 403 demo_home_read_only, 422 unknown_province |
| GET /energy/overview, /series, /stream (SSE), /devices, /devices/{id}, /activity, /weather | energy/routes/* | 403 detail_restricted, 404 device_not_found, 404 home_location_unset |
| GET /expected | expect/routes/__init__.py:18 | 403 detail_restricted |
| GET /billing/current, /history, /forecast, /devices/forecast | billing/routes/bill.py | 404 tariff_not_found, 404 forecast_unavailable |
| /insights/alerts, /cohort, /plans, /watches (14 routes) | insight/routes/* | 403 home_read_only, 409 plan_exists |
| POST /internal/tools/{name} | new; copilot/services/tools.py moves here | existing tool errors as JSON |
| GET /internal/homes/{id} | new; wraps read_home | 404 home_not_found |
| GET /health | moves from /api/v1/health | |

### copilot
| Method and path | Source | Business 4xx |
|---|---|---|
| POST /copilot/chat (SSE) | copilot/routes/copilot.py:44 | 429 copilot_rate_limited, 403 consent_required, 503 copilot_unavailable |
| GET /copilot/conversations, GET/PATCH/DELETE /copilot/conversations/{id}, DELETE /copilot/conversations | copilot.py:70-101 | 404 conversation_not_found |
| PUT /copilot/messages/{id}/feedback | copilot.py:106 | 404 message_not_found |
| POST /copilot/voice/transcribe, GET /copilot/messages/{id}/speech | copilot.py:152,180 | 413 audio_too_large, 503 voice_unavailable |
| GET /health | new | |

OpenAPI per service: each app exports openapi-<service>.json; each route raising an AppError declares it with responses={409: {"model": ErrorBody}} (closes the requirement-map gap "contract declares only 200, 201, 204, 422").

## 4. Data split

Recommendation: one instance, one schema and one role per service.

| Option | For | Against | Verdict |
|---|---|---|---|
| Separate Postgres per service | strongest reading of "own data" | 2 more DB containers on a shared host; alembic history splits three ways; test setup x3 | no |
| Schema per service + role grants | isolation enforced by Postgres; small schema move; text2sql agent and copilot_ro unchanged | one instance is a shared failure point (true today, K6); one alembic history owned by energy | yes |
| Shared schema, agreed ownership | no work | fails "own data" | no |

shortcut: one alembic history for all three schemas; split into per-service version_table when a service must deploy alone.

FKs that cross service lines (drop, keep the uuid column):

| Table.column -> target | Replaced by |
|---|---|
| account tb_home_member.home_id -> tb_home (CASCADE) | saga deletes membership last |
| account tb_home_invite.home_id -> tb_home | saga revokes invites |
| account tb_outbound_log.home_id -> tb_home | 90-day prune (exists) |
| energy tb_watch.user_id, tb_savings_plan.user_id, tb_alert_feedback.user_id, tb_notification_log.user_id, tb_suggestion_feedback.user_id -> tb_users | account.member.removed / deletion command |
| copilot ai_conversation.user_id -> tb_users, ai_conversation.home_id -> tb_home | copilot deletion command |

tb_home_invite.used_by -> tb_users stays (both in account).

Cross-service reads and their removal:

| Read today | Replaced by |
|---|---|
| Membership, WritableMembership, DetailedMembership (12 import sites) | app/common/identity.py: same names built from Envoy headers X-Account-Id, X-Home-Id, X-Home-Role, X-Home-Detail, X-Home-Demo, X-User-Roles; same errors |
| _is_demo_home in energy (home/services/home.py:68,89,98) | X-Home-Demo header |
| insight mail (mail.py:175,313) | sync GET account /internal/homes/{id}/recipients and /internal/recipients/weekly; emails never copied into energy |
| watches.py:107 member detail, plans.py owner role | public.member_ref(user_id PK, home_id, role, detail, version), projection fed by account events |
| account.py:43-58 (ai dims, ingest batch, meter, home) | energy's consumer for the deletion command (same SQL, moved) |
| jobs.py:34 deletes ai.ai_tool_call; jobs.py:180-182 prune speech | copilot's own hourly task |
| outbound.require/granted (consent) in copilot | X-Consents header from authz |
| outbound.record (writes tb_outbound_log from energy and copilot) | privacy.outbound.recorded event; account consumes it |
| copilot chat.py:325,342 (HomeMember, Home, ai_detail) | headers, plus one GET energy /internal/homes/{id} at chat start |
| demo read_home (account needs a HomeRead) | GET energy /internal/homes/{id} |

## 5. Communication

Sync calls go through one app/common/http.py. GET may retry; POST/PATCH/DELETE never retry unless the request carries an Idempotency-Key. Connect error or refusal becomes 503 <svc>_unavailable with Retry-After. Timeout becomes 504 <svc>_timeout. A 4xx from the other side passes through. Each target has a breaker (5 failures in a row: open 30 s, answer 503 at once) and a bulkhead (asyncio.Semaphore; full means 503 at once).

| From -> To | Call | Timeout (connect/total) | Retry | Bulkhead | On failure |
|---|---|---|---|---|---|
| Envoy -> account | GET /internal/authz on every token request | 0.5 s / 2 s | 0 | Envoy circuit_breakers.max_requests 200 | status_on_error 503 |
| account -> energy | GET /internal/homes/{id} (demo view) | 0.5 / 2 s | 2 | 10 | 503/504 to client; demo guest saga deletes the Keycloak user (demo.py:254) |
| energy insight worker -> account | recipients endpoints | 1 / 3 s | 2 | 4 | skip and log; next mail run resends |
| copilot -> energy | GET /internal/homes/{id} at chat start | 0.5 / 2 s | 2 | 20 | 503 copilot_unavailable before stream opens |
| copilot -> energy | POST /internal/tools/{name} (read tools) | 1 / 30 s; query_data 125 s (text2sql runs 120 s) | 1, connect error only | 10 | tool result {"error": "energy unavailable"}; chat still answers (as K1 today) |
| copilot -> energy | POST /internal/tools/{create_watch,cancel_watch} | 1 / 10 s | 0 | shared | same |
| energy -> text2sql | moved from copilot | 120 s | 0 | 4 | as today |
| account -> Keycloak | as today | 10 s | 3 in saga loop with backoff | | saga stays IDENTITY_DELETING |

Service-to-service calls authenticate with X-Service-Key (env, one per caller) on /internal/*. URLs from env: ACCOUNT_URL, ENERGY_URL, COPILOT_URL, RABBITMQ_URL.

Async events (RabbitMQ):

| Item | Value |
|---|---|
| Exchange | wattprint.events (topic, durable); dead-letter exchange wattprint.dlx (topic) |
| Queues | quorum, x-delivery-limit 5, x-dead-letter-exchange wattprint.dlx; after 5 failed deliveries the broker moves the message to <queue>.dlq |
| Envelope | {event_id: uuid7, type, occurred_at, producer, data}; AMQP message_id = event_id, persistent, publisher confirms |
| Idempotency | consumer inserts (consumer, event_id) into its own tb_processed_message in the same transaction as the effect; on conflict ack and skip |
| Ordering of member events | data.version (member row updated_at); projection ignores older version |
| Publishing from account | outbox: tb_outbox written in the same transaction as the change; lifespan loop publishes and marks sent |
| Publishing from energy, copilot | after commit; a lost reply is covered by the saga sweeper re-sending the command |
| Client library | aio-pika (new dependency) |

| Routing key | Producer | Queue -> consumer | data | Effect |
|---|---|---|---|---|
| account.member.changed | account | energy.account-events, copilot.account-events | home_id, user_id, role, detail, previous_detail, version | energy: upsert member_ref; when detail drops to daily, forget_fine_watches. copilot: when it drops to daily, delete_all_conversations(user, home) |
| account.member.removed | account | same two | home_id, user_id | energy: forget_member, delete member_ref. copilot: delete_all_conversations |
| account.deletion.erase_energy (command) | account saga | energy.account-events | saga_id, user_id, home_id?, erase_home | saga step 2 |
| account.deletion.erase_copilot (command) | account saga | copilot.account-events | saga_id, user_id | saga step 3 |
| energy.deletion.done / failed | energy | account.saga-replies | saga_id, reason? | moves the saga |
| copilot.deletion.done | copilot | account.saga-replies | saga_id | moves the saga |
| privacy.outbound.recorded | energy, copilot | account.outbound-log | user_id, home_id, party, purpose, data[], detail, at | insert into tb_outbound_log with event_id unique column |

B1 evidence for the report: publish a malformed account.member.removed from the RabbitMQ UI; show 5 redeliveries, then the message in energy.account-events.dlq. Re-publish the same good event twice; show one effect. privacy.outbound.recorded is published with confirm before the external call; if the broker refuses, the call is not made (keeps today's fail-closed order of outbound.record).

## 6. Saga: delete an account (orchestrated by account)

Chosen because it crosses all three services and Keycloak, has a business rule (409 home_has_members), needs a pending state, and one step is undoable. Today it runs in one transaction then Keycloak (auth/services/account.py:22-73).

States (account.tb_deletion_saga):

    REQUESTED --energy.done--> ENERGY_ERASED --copilot.done--> IDENTITY_DELETING --kc 204/404--> DONE
        |                                          ^                    |
        +--energy.failed or 10 min timeout--> COMPENSATED               +--kc error: retry with backoff (stays)

| # | Service | Action | Undoable | Compensation |
|---|---|---|---|---|
| 0 | account (request) | rules: Keycloak secret configured else 503 account_delete_unavailable; owner has no other members else 409 home_has_members; no open saga else 409 account_deleting | n/a | n/a |
| 1 | account (one transaction) | is_active=false (authz answers 403), revoke the home's unused invites (accept answers 409 home_closing), insert saga REQUESTED, add erase_energy to outbox | yes | is_active=true; mark revoked invites usable again (expires_at unchanged, may have expired) |
| 2 | energy consumer (one transaction) | if erase_home: erase_home_readings, delete ai.dim_* and tb_ingest_batch, detach meters, delete tb_home (cascades). Always: delete user's watches, plans, alert feedback, notification log. Reply energy.deletion.done; on business refusal reply energy.deletion.failed | no (data gone) | none; atomic: commits or nothing changed, so a failure is fully undone by compensating step 1 |
| 3 | copilot consumer | delete the user's conversations (messages, speech, tool calls cascade inside copilot). Reply copilot.deletion.done | no | forward recovery only: redelivery, then DLQ and tell_maintainers |
| 4 | account loop | Keycloak DELETE /users/{sub} (204 or 404 = success, demo.py:185) | no | forward recovery: backoff 1 min to 1 h; user stays inactive with no data |
| 5 | account (one transaction) | delete tb_home_member, set tb_home_invite.used_by null, delete consents, preferences, user; saga DONE | n/a | n/a |

Contract: DELETE /users/me polls the saga up to 8 s; DONE gives 204 (dashboard deleteAccount unchanged); otherwise 202 with {saga_id, status}. Sweeper every 60 s: re-send commands for sagas idle over 2 min (consumers idempotent); compensate REQUESTED sagas older than 10 min; retry Keycloak. Order matches today's comment: local data first, Keycloak last, same call repeatable.

## 7. Envoy (existing design, two changes)

Kept: envoyproxy/envoy:v1.40, port 11093, jwt_authn (RS256, iss, aud, remote_jwks async_fetch), claim_to_headers, x-request-id, local_ratelimit, no retry on POST.

Changes: (1) routes use today's /api/v1/* paths, not /api/core/*; the old core/nilm/insight/text2sql clusters collapse into energy. (2) add ext_authz (HTTP) to account /internal/authz: forward authorization; it always returns every X-Account-Id, X-Home-*, X-Consents, X-User-Roles header with value none when empty (allowed_upstream_headers overwrites, so client-sent values never survive); do not use route request_headers_to_remove for these (router stage runs after ext_authz and would strip trusted values).

| Order | Match | Cluster | JWT | ext_authz | Timeout | Retry (GET) | Notes |
|---|---|---|---|---|---|---|---|
| 1 | prefix /internal/ | none | | | | | direct_response 404 |
| 2 | exact /api/v1/health | energy (/health) | no | no | 2 s | 1 | gateway health |
| 3 | exact /api/v1/homes/provinces | energy | no | no | 5 s | 2 | public today |
| 4 | GET exact /api/v1/demo/homes | account | no | no | 5 s | 2 | public today |
| 5 | regex ^/api/v1/demo/homes/[^/]+/guest$ | account | no | no | 30 s | 0 | dashboard secret; Keycloak up to 10 s twice |
| 6 | prefix /api/v1/users, /api/v1/demo | account | yes | yes | 15 s | 2 | DELETE /users/me needs 10 s or more (8 s poll) |
| 7 | prefix /api/v1/homes/invites/, /homes/current/invites, /homes/current/members, /homes/current/membership | account | yes | yes | 5 s | 2 | before row 8 |
| 8 | prefix /api/v1/homes | energy | yes | yes | 15 s | 2 | |
| 9 | exact /api/v1/energy/stream | energy | yes | yes | 0s, idle_timeout 300 s | 0 | SSE |
| 10 | prefix /api/v1/energy, /expected, /billing, /insights | energy | yes | yes | 15 s (measure p99) | 2 | |
| 11 | exact /api/v1/copilot/chat | copilot | yes | yes | 0s, idle_timeout 150 s (above text2sql 120 s) | 0 | local_ratelimit as global guard only |
| 12 | prefix /api/v1/copilot | copilot | yes | yes | 30 s | 2 | |

Per-user 20 messages a minute stays in copilot (conversations.py:45, 429 copilot_rate_limited); Envoy local_ratelimit is per instance, not per user. Behaviour change: today JWKS down gives 503 identity_provider_unavailable (K3); behind Envoy a JWKS fetch failure on a cold cache gives 401 from jwt_authn. Report it as a measured difference.

## 8. Compose target (one docker compose up)

| Container | Image | Published port |
|---|---|---|
| gateway | envoy | 11093 |
| account | Dockerfile.account | none |
| energy-api, insight, nilm, replay | Dockerfile.energy (nilm with WITH_NILM=1) | none |
| copilot | Dockerfile.copilot | none |
| rabbitmq | rabbitmq:4-management | 127.0.0.1:15672 |
| db, keycloak-db, keycloak, mailpit | unchanged | as today |
| text2sql | include: of the agent's compose | as today |

Migrations run once from a one-shot migrate service that account, energy-api and copilot wait on (service_completed_successfully). Today api runs them.

## 9. Migration order (each step ends green)

Baseline: pytest 1070 passed / 4 skipped (2026-12-02), newman 14/14, module boundaries ok.

| # | Step | Size | Check | What breaks |
|---|---|---|---|---|
| 1 | extend scripts/check_boundaries.py with SERVICE map and a baseline of today's cross-service imports (~20); CI fails if the count grows | S | prints count; CI green | nothing |
| 2 | move members and invites into auth (HomeMember, HomeInvite, members.py, 5 member routes, Membership* dependencies); home keeps profile, devices, meters, catalogues | M | full pytest; newman | import paths in about 12 files and tests; routes unchanged |
| 3 | app/common/identity.py: Caller plus Membership* from headers behind TRUST_GATEWAY_HEADERS (off keeps JWT+DB path); add GET /internal/authz | M | pytest flag off, new module flag on | fixtures need a header variant |
| 4 | add Envoy and RabbitMQ to compose in front of the monolith (one cluster); flag on; api stops publishing 11093 | M | no token 401; real token 200; altered token 401; spoofed X-Home-Id no effect; newman via gateway | JWKS-down gives 401 not 503; direct calls to api port stop |
| 5 | app/common/http.py (timeouts, retry, 503/504, breaker, bulkhead) plus /health; rewire existing outbound HTTP | S | httpx.MockTransport unit tests: timeout 504, refused 503, 409 passes, breaker opens after 5 | none |
| 6 | events inside the monolith: outbox, tb_processed_message, member events, member_ref projection; consumers as a worker; replace lazy imports in members.py:138-150 with publishes; FKs stay as safety net | L | remove member, then watches and conversations gone within 5 s; publish twice, one effect; poison message in DLQ | tests asserting synchronous deletion must wait |
| 7 | deletion saga replaces delete_account | M | happy path 204; Keycloak down gives pending 202 and sweeper finishes; energy failure COMPENSATED and user active; accept during deletion 409 home_closing | DELETE /users/me may answer 202 (check dashboard apiFetch) |
| 8 | remove remaining cross reads (section 4): recipients endpoints, X-Home-Demo, X-Consents, outbound log as event, copilot prune task | M | boundaries baseline shrinks; pytest | mail tests need stubbed account client |
| 9 | move copilot data tools to energy POST /internal/tools/{name}; copilot keeps search_documents and LLM loop; tool responses carry sent for the "Sent outside" line | L | moved tool tests pass; chat with energy stopped still answers 200 with a tool error | progress steps of long tools (ctx.report) lost; shortcut: stream NDJSON if missed |
| 10 | schema move: account tables to account, copilot tables to copilot; drop the 10 cross FKs; roles wattprint_account, wattprint_copilot with grants on own schema only | M | pytest -m migrations; tests/db/test_roles.py; account role cannot SELECT public.tb_home | scripts/seed_demo_homes.py writes users and homes: must use owner role |
| 11 | three entry points (main_account.py, main_energy.py, main_copilot.py), three Dockerfiles, compose as section 8, Envoy cluster per service; boundaries baseline 0 | M | docker compose up all healthy; newman via gateway | anything still imported across services fails to start |
| 12 | per-service OpenAPI with 4xx declared; Postman split per service | S | each openapi-<svc>.json lists at least 1 business 4xx | none |
| 13 | CI: pytest job with timescaledb service container plus newman against docker compose up | M | green GitHub Actions run | remove the CI shortcut: comment |

Steps 1-5 leave a working monolith behind a gateway: M4, M5, B2 met even if the team stops there. Steps 6-7 deliver M6 and B1. Steps 10-11 deliver M2. One owner per service after step 4; Envoy, broker and CI shared.

## 10. Not done on purpose, and risks

| Item | Decision |
|---|---|
| split billing, insight, expect, nilm or ops out of energy | no: per-home transactions, NILM checkpoint atomicity, continuous aggregates |
| separate DB instances | no; schema plus role can later move out with pg_dump -n |
| HTTP ingest (/api/core/ingest/batches in the old design) | not built: no device sends data; replay ingests in-process |
| rename ai and copilot_ro schemas | no: energy's published read model, text2sql agent depends on the names |
| per-instance counters (members.py:34, demo.py:49-50, copilot rate limit) | unchanged; correct while one replica per service (existing shortcut: comments) |

| Risk | Mitigation |
|---|---|
| ext_authz puts account on the path of every request | indexed lookup, status_on_error 503; same failure domain as today's DB and Keycloak |
| read-your-writes lag in member_ref | the cut also deletes fine watches in the same consumer; request-time authorization uses authz headers, not the projection |
| erasure no longer one transaction | saga with pending state and compensation for the one undoable step; energy step stays one transaction |
| 1073 tests assume one process and one DB | steps 3, 6, 9 name the fixtures they change; run the full suite at each step |

Not checked by the planner: every insight and plans service in full, dashboard apiFetch handling of 202, the text2sql agent repo. Billing and insight route timeouts are starting points until p99 is measured. Largest steps: 9 and 6; stopping after step 8 still gives three schemas and events with copilot in-process with energy.
