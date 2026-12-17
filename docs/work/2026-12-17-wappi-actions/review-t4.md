# T4 copilot: review

Base: fe4ce69d6fd1dd79194aae4884898d7405e9751d (clean tree). R1 package: `sdlc-review-fe4ce69-2e8cef1.md` (Snapshot 2e8cef1).
Budget: R1 full (Opus) + up to two scoped rounds. Verifier skipped: the live core dry run and the notification PATCH were exercised by hand from the api container (see status.md T4).

## R1 (full, Opus): must=1 should=3 minor=5

1. Must: confirm can lose a write that happened (STUCK 120 s < WRITE_TOTAL_S 130 s; BUSY sent the action back to proposed; an upstream retry after expires_at was expired). Fix: STUCK 3 min, BUSY keeps `executing` (409 action_running), an action with an attempt is never expired. Tests added.
2. Should: `services/core/scripts/eval_wappi.py` / `scripts/wappi_scenarios.py` judged alerts by a saved watch row. Fix: the eval sends `actions_v1` and judges the proposal's args.
3. Should: custom-watch SQL no longer reached `ai_tool_call.sql_text`. Fix: the proposal outcome carries the dry run's SQL; the confirm row stores it.
4. Should (scope): `alert_feedback` gained `writable`. Ruling: keep — the task asked T4 to confirm T1's needs; core's `POST /insights/alerts/{id}/feedback` takes `WritableMembership`, so the contract was wrong; pinned by `test_home_writes_need_a_writable_role` — cost if wrong: a Phase 2 viewer loses a tool core would refuse anyway.
5-9. Minor: fixed after the loop (see below).

## R2 (scoped, package `sdlc-review-2e8cef1-68d5115.md`): verdict ship, must=0 should=0 minor=1

Findings 1-3 addressed; minors 5-9 in place: upstream message, undo of an alert already gone ends `undone`, a failed result keeps energy's `value_now`, the result message speaks the proposal's language (`lang` query removed: one language per card), a preference undo sets the opposite of what was set.

## After the loop (Minor pass, each with a test that failed first)

- R2 minor: the `create_watch:undo` audit row copied the create query into `sql_text`; it now stores none (the undo runs `cancel_watch`).
- R2 outside-scope, same class as R1-1: dismissing an action whose attempt may have reached energy left a possibly saved watch with no undo. `cancel` now refuses (`409 action_conflict`) until a confirm settles it.

Rounds used: 2 of 3. No open finding.

## Sau vòng review: tên thiết bị và hồi quy T2 (2026-12-18)

- Core (coordinator duyệt): `_watch_view` và dry run `create_watch` trả `device`. Test `test_watch_views_name_the_device_from_the_home` đỏ trước (`KeyError: 'device'`), xanh sau. Preview huỷ cảnh báo của copilot thêm `device` (test đỏ trước).
- Bộ test đầy đủ (23 phút): 1522 passed, 5 failed. Một lỗi là snapshot (container không mount `docs/`; so bằng `cmp` ở máy: khớp). Ba lỗi là hồi quy của T2 (112dac7): chặn cảnh báo trùng làm hỏng `test_watches` (10 cảnh báo giống nhau) và ma trận quyền (POST trùng cảnh báo có sẵn trong fixture). Đã sửa chỉ trong test, bằng ngưỡng khác nhau; hành vi chặn trùng giữ nguyên. Chạy lại các file liên quan: 270 passed.
