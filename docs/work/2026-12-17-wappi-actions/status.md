# Trạng thái: Wappi thao tác trong app

Cập nhật: 2026-12-17. Chủ project giao toàn quyền triển khai đến khi xong triệt để (không chừa hạn chế, không bỏ ý hay vì muốn kết thúc sớm). Lane L. Commit local, không push.

## Phạm vi (mở rộng)

Cả ba giai đoạn trong `spec.md` đều làm: Phase 1, Phase 2 và Phase 3 (đề xuất chủ động, `tb_action`, check-in plan, đẩy `action_result`). Non-goals an toàn (D15, T3 tier) giữ nguyên vì là ràng buộc bảo mật, không phải ý hay bị bỏ.

## Đọc trước khi tiếp tục sau compact

`spec.md` → `plan.md` → `research.md` → `voice-reply-cases.md`. Ghi tiến độ vào bảng dưới.

## Tiến độ

| Task | Worker | Trạng thái | Commit |
|---|---|---|---|
| T1 contract | worker T1 | xong (contract: `libs/wattprint_common/wattprint_common/actions.py`, snapshot `contract.schema.json`, test `tests/contract/test_actions_contract.py`) | cd6cbf2 |
| T2 core dry_run | claude | xong | 112dac7 |
| T3 notification prefs internal | claude (sonnet) | xong | 3ac086d |
| T4 copilot | claude (opus) | xong, xem ghi chú T4 và `review-t4.md` | 41f5d4b, 1f454a7, 727a902 |
| T5/T5b voice + phân loại | T5b backend: claude (opus); T5 Expo chưa | T5b backend xong, xem ghi chú T5b và `review.md`; T5 (Expo): code, jest và `pnpm check` xanh (228 suite, 1711 test), voice gửi `capabilities`; kiểm thiết bị NOT RUN (không có tài khoản ghi, chưa có mic thật), xem `wattprint-expo/docs/work/2026-12-17-wappi-actions/review.md` | b5981c4, 3da9bb7 |
| T6 Expo | worker T6 (sonnet) | xong code + jest, `pnpm format:check && pnpm check` xanh (226 suite, 1671 test). Chưa kiểm trên Pixel 8a (màn hình tối/khoá, `.env` trỏ API công khai, không có user Keycloak local); xem `wattprint-expo/docs/work/2026-12-17-wappi-actions/status.md`. Voice chưa gửi `capabilities` (T5). Hook dùng lại cho voice: `screens/wappi/use-action-mutations.ts` | 620c534 |
| T7 Next | worker T7 | xong, xem ghi chú T7 | 5d1abdf (wattprint-nextjs) |
| T8 tích hợp + thiết bị | | chưa | |
| Phase 2 | backend: claude (opus) | backend xong (core, copilot, notification, contract `follow_up`), kiểm live qua Envoy bằng tài khoản demo, xem `review-phase2.md`; Expo/Next cần render widget `plan_progress`, thẻ `start_plan`/`stop_plan`/`alert_feedback` và `follow_up`. Thêm 2026-12-18: preview `create_watch` có `repeat` (`docs/work/2026-12-18-watch-preview-repeat/`), Wappi nói rõ với viewer là chỉ xem được và gắn link alerts/devices/bill khi bị từ chối (`docs/work/2026-12-18-wappi-viewer-read-only/`). Full suite 1578 passed (trừ test snapshot không chạy được trong container vì thiếu docs/, đã so tay) | ba39de0, 6927164, aad0fb8, 7780d96, 53cec79 |
| T9 Expo Phase 2 | worker T9 (sonnet) | xong code + jest, `pnpm format:check && pnpm check` xanh (234 suite, 1758 test): thẻ `stop_plan` (giữ để xác nhận), `alert_feedback`, widget `plan_progress`, `follow_up`, dòng "đang lưu" trên Alerts và Plan, cả khi xác nhận bằng giọng nói. Chưa kiểm trên thiết bị và chưa chạy R1 sdlc; xem `wattprint-expo/docs/work/2026-12-17-wappi-actions/status.md` | a9656c9 |
| Phase 3 | backend: claude (opus) | backend xong, xem `docs/work/2026-12-18-wappi-phase3/` (plan.md, review.md): bảng `ai.ai_action`, luồng `GET /copilot/actions/{id}/events` (`action_result`), đề xuất chủ động khi watch tiền điện nổ (push `wappi` mở hội thoại có thẻ chờ xác nhận), push check-in giữa kỳ kế hoạch (`plan_checkin`). Kiểm live qua Envoy bằng tài khoản demo. Route Envoy riêng cho luồng (không giới hạn 30 s) chỉ có hiệu lực sau lần khởi động lại Envoy kế tiếp. Expo/Next cần: mở hội thoại từ push `target=wappi` + `conversation_id`, mục `plan_checkin` trong danh sách, chờ `action_result` khi confirm trả 409 `action_running` | 52aae43, 40eb1af, 27920c5, a46e4a9, b1a6755, 7faaa6e, 2cc213a |

## Quy ước worker

Mỗi worker một phạm vi file riêng. Chỉ `git add <đường dẫn của mình>` rồi `git commit` (nếu gặp `index.lock`, đợi vài giây rồi thử lại). Conventional commit, không attribution, không push. Chạy test chỉ file bị đụng; full suite 1 lần ở cuối giai đoạn. Báo cáo: lệnh đã chạy, kết quả, commit hash, phần chưa làm được và lý do.

## Ghi chú T4 (2026-12-18)

- Code: `services/copilot/copilot_service/services/actions.py` (lọc tool, đề xuất, confirm/cancel/undo), `chat.py` (event `action_proposal`, `ui_command`, `reply.actions`, `reply.ui_commands`), `routes/copilot.py` (`POST /copilot/actions/{id}/confirm|cancel|undo`). Test: `services/copilot/tests/test_copilot_actions.py`.
- Cho T6/T7: `reply.ui_commands[]` lưu các `UiCommand` của câu trả lời (để mở lại lịch sử vẫn có chip). `ui_command` gửi ngay trước `done`; `auto` chỉ true khi câu trả lời có đúng một lệnh `navigate`. Thông điệp kết quả dùng ngôn ngữ của đề xuất (không có tham số `lang`). Lỗi 409: `action_conflict`, `action_running`, `undo_expired`, `undo_failed`, `action_forbidden`; 404 `action_not_found`. `proposed` + `error: upstream` = chưa gọi được dịch vụ, bấm xác nhận lại (không hết hạn, không cho bỏ qua).
- Contract (libs): thêm `Action.updated_at`; `alert_feedback` cần thêm `writable` (core dùng `WritableMembership`). Snapshot đã sinh lại.
- Quyết định (sửa ngày 2026-12-18, follow-up): viewer chỉ bị chặn việc ghi dữ liệu nhà (`needs` có `writable`); viewer được bật/tắt thông báo của chính mình. Client cũ (không `actions_v1`) chỉ có `navigate` dạng link: trả widget `links`, không `ui_command`, chỉ các trang widget `links` mở được (`alerts`, `devices`, `bill`, `statistics`, `settings`).
- Tên thiết bị: coordinator duyệt cho T4 sửa core; `_watch_view` và dry run `create_watch` trả `device` (tên trong nhà), preview của copilot lấy field này. Commit riêng `feat(core)`.
- `start_plan`/`stop_plan` giữ `writable` (core `plans.py` chỉ dùng `Membership`; Wappi chặt hơn để viewer demo không đổi trang kế hoạch của nhà demo). Test hợp đồng ghim điều này.
- Kiểm live: dry run `create_watch` thật qua core (0 dòng ghi), `PATCH {}` thật tới notification. Đã build lại container `notification` (image cũ chưa có route T3) và `copilot`.

## Ghi chú T5b (2026-12-18, backend)

- `POST /copilot/voice/classify-reply` body `{transcript, action_id, locale}` → `{label, confidence, modify_hint}`. `label`: `confirm` (client được gọi confirm), `needs_tap` (confirm cho việc không undo được), `modify` (mở lượt chat mới với `modify_hint`), `cancel`, `unclear` (hỏi lại một lần rồi về nút). Không thực thi gì. Lỗi: 403 `consent_required`, 404 `action_not_found`, 409 `action_conflict` (đề xuất không còn chờ hoặc đã hết hạn), 429 `voice_rate_limited` (chung quota voice), 503 `voice_unavailable` (không có key, lỗi, hoặc quá 20 s).
- Code: `services/copilot/copilot_service/services/reply.py` (prompt, schema, `judge`), `actions.classify`, route trong `routes/copilot.py`. Eval: `services/copilot/scripts/eval_voice_reply.py`, số liệu trong `review.md` (19/19, 0 confirm nhầm, p50 khoảng 2 s).
- Cho T5/T6/T7: widget `links` có khoá mới `alerts` (`/dashboard/alerts`). Client nào chưa thêm khoá vào enum sẽ bỏ cả widget `links` (câu trả lời vẫn hiện); thêm `alerts` vào enum ở Expo và Next.

## Ghi chú T7 (2026-12-18)

- Code (wattprint-nextjs/apps/dashboard): `features/copilot/{schemas,stream,threads,target,actions,server}.ts`, `components/{action-card,ui-commands}.tsx`, BFF `app/api/copilot/chat/route.ts` (nhận `capabilities: ["actions_v1"]`), server action `runWappiAction(id, confirm|cancel|undo)`. Ghi chép quyết định: `wattprint-nextjs/docs/work/2026-12-18-wappi-actions-web/notes.md`.
- Hợp đồng đã dùng: event lạ và `action_proposal`/`ui_command` không đọc được thì bỏ qua; lỗi 409 trả về card theo `code` (`undo_expired`, `action_conflict`...). Card lấy lý do thất bại theo `error` (i18n), không dùng `message` vì lịch sử không lưu `message`.
- Thêm `next-themes` vào dashboard. Locale-switch dùng chung `i18n/switch-locale.ts`.
- Kiểm: `pnpm check` xanh (92 file, 491 test), eslint sạch. **Chưa kiểm trên app chạy thật** (cần đăng nhập và một đề xuất ghi thật từ LLM); chưa chạy R1 review và verifier của sdlc. T8 nên kiểm card live (confirm, undo, đổi ngôn ngữ sau `done`).
