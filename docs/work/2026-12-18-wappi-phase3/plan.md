# Wappi Phase 3 backend: intent, spec, plan

Record: Orca task task_054a1b076da9 (dispatch ctx_8af3f9ea4f53). Base: d5b5f29. Lane L: a new table and migration, four services, and the SSE contract.
The owner delegated every decision and is asleep. Intent, spec and plan are written inline here (sdlc: brainstorming is skipped when the user will not answer), and the decisions below count as approved.

## Intent

The source is `docs/work/2026-12-17-wappi-actions/spec.md`, Phase 3: "Bảng `tb_action`, đề xuất chủ động từ hệ thống, check-in plan giữa kỳ, đẩy `action_result` qua SSE" (research.md section 5, Phase 3). The outcome: Wappi can bring a prepared proposal to the user when the forecast passes their budget, the user hears how their plan is going halfway through, and a client can wait for a long action's result on a stream. The two non-goals still hold: no write without a tap, and no auto-execute.

## Decisions

| # | Decision | Why |
|---|---|---|
| P1 | The table is `ai.ai_action` in the copilot database: id (the action id), message_id (FK ai_message ON DELETE CASCADE), ord, kind, status, body jsonb (the whole `Action`), created_at, updated_at. A partial index covers the proposed and executing rows. | The spec's "tb_action" names the idea. The copilot's own tables live in schema `ai` with an `ai_` prefix. Keeping the whole `Action` in `body` keeps one shape, the contract's. kind and status are columns so pending proposals can be queried. The cascade keeps erase and conversation delete correct. |
| P2 | The migration copies every `reply.actions[]` element into `ai_action` (ord is its position) and removes the `actions` key from reply. Downgrade puts them back in ord order and drops the table. | The data is moved, not copied, so it has one source of truth, and the round trip loses nothing. |
| P3 | Old rows are still read. A `reply.actions` written by code older than the migration (the deploy window) is still found by confirm, cancel, undo and classify. On first use it is moved into the table. History merges the rows over the reply. | The task asks for it, and a rolling deploy can write one. |
| P4 | The client contract does not change for stored answers: `done.reply.actions` and history `reply.actions` keep the same shape. | Expo and Next need no change to keep working. |
| P5 | Proactive proposal. Copilot consumes `energy.alert.opened`. It acts when the alert is a money watch (a bill_vnd or forecast_vnd metric, op gt) owned by a member who is not a viewer, is a member of the home, and has given consent `wappi`; the account membership check adds `wappi`. It drafts one proposal without the LLM: `start_plan` with the top 3 device_forecast advice ids when no plan is running, else `set_notification_preference notify_tier=true` when that is off, else nothing. It stores a new conversation with one assistant message (fixed text) and the action (provenance source `system`, TTL 24 h). It emits `copilot.proposal.ready`, and notification queues a push (kind `wappi`, nav_target `wappi`, conversation_id). The user still confirms on the card. | No auto-execute (non-goal). A fixed text costs no model call and cannot be steered by injection. Confirm checks membership, consent and the args hash again. |
| P6 | Plan check-in. An hourly core insight job (it emits only in the home's 08:00 hour) finds active plans past their midpoint and not over, and emits `energy.plan.checkin` {user_id, home_id, plan_id, progress}. Notification queues one push per plan (kind `plan_checkin`, ref plan_id, nav_target `plan`), with the body written by the existing `plan_line`. | Once per plan through notification's unique (user, kind, ref), so a worker that missed a day still sends it. |
| P7 | `action_result` over SSE: `GET /copilot/actions/{id}/events`. It sends `action_result` (the `ActionResult` body) as soon as the action is not `executing`, and closes. It polls once a second for at most 3 minutes (STUCK); after that it sends the current state. | A confirm that returned 409 `action_running` (a retry, or another device) can wait for the outcome. Polling needs no LISTEN/NOTIFY wiring; it is marked `shortcut:`. |
| P8 | Notification `nav_target` gains `wappi` (a new revision). `NotificationRead` gains `conversation_id` (null unless the target is wappi). Push data gains `conversation_id`. | Clients map an unknown target to /notifications (Expo `routes.ts`), so old apps degrade without breaking. |

## Plan (stages, one commit each)

1. S1 `ai_action`: model, migration (P1, P2), storage in actions.py and chat.py, history merge (P3, P4). Tests: the migration round trip (`-m migrations`), legacy-row confirm, history shape, plus the existing action tests unchanged.
2. S2 SSE (P7): route and service. Tests: an executing action ends with action_result once it finishes; a done one answers at once; another user's id is 404.
3. S3 check-in (P6): core job and event, notification consumer and template. Tests: the midpoint rule, one push per plan.
4. S4 proactive (P5, P8): account membership `wappi`, the core watch alert payload `metric`, the copilot consumer, the notification consumer, migration and read schema. Tests: each branch of the choice, and the viewer, no-consent and non-money skips.
5. S5 docs, contract (`ActionResult` description, provenance `system`) and contract.schema.json regenerated, status.md.
6. One Opus R1 over the whole change, scoped rounds for fixes, full suite once, live e2e with the seeded owner, push to main (authorized).

Standards: `.claude/rules/copilot.md`, `.claude/rules/data.md`, `.claude/rules/tests.md`. Migrations are new revisions only.

## State (update as stages land)

- S1: done (ai_action table, migration 4c1e8a7d2b95, storage, history merge, legacy adoption); copilot tests 233 passed
- S2: done (GET /copilot/actions/{id}/events, keep-alive, envoy route added to envoy.yaml: active only after the next envoy restart, which the coordinator forbids now); copilot tests 237 passed
- S3: done (core daily job plan_checkins emits energy.plan.checkin from halfway to end; notification consumer notification.plans queues one push per plan, kind plan_checkin, target plan; daily members get coarse text; home re-checked at send)
- S4: done (account membership gains wappi_consent; watch alert payload gains metric; copilot consumer copilot.proactive drafts start_plan top-3 advice or notify_tier, 24 h TTL, provenance system, emits copilot.proposal.ready; notification revision 5a9d3e1c7b42 adds target wappi, consumer notification.wappi, conversation_id = ref in list and push data)
- S5: done (contract: provenance description, SYSTEM_PROPOSAL_TTL_HOURS, ActionResult streamed; schema regenerated and compared; business 06/07, README, design.md, debt paid)
- Review: R1 Opus must 0 should 1 minor 4, all fixed (2cc213a); R2 scoped ship. Live e2e via Envoy with the seeded owner passed (skip without consent; card, confirm, action_result stream, undo; plan_checkin row); test data removed.
