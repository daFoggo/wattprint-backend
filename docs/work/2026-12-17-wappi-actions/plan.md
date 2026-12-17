# Wappi thao tác trong app: plan

Chưa triển khai. Spec: `spec.md`. Chi tiết kỹ thuật và `file:line`: `research.md`. Lane L. Khi bắt đầu: chạy `superpowers:writing-plans` nếu cần chia nhỏ hơn, giao worker theo bảng dưới. Mỗi worker một phạm vi file không chồng nhau.

## Thứ tự và phụ thuộc

```
T1 contract ──┬─> T2 core ──┐
              ├─> T3 notification ──┼─> T4 copilot ──┬─> T6 Expo
              └─────────────────────┘                └─> T7 Next
                                          T5 voice (Expo) phụ thuộc T6
T8 kiểm thử tích hợp + thiết bị: sau cùng
```

## Phase 1

| Task | Repo, phạm vi | Việc | Kiểm chứng |
|---|---|---|---|
| T1 Contract | `wattprint-fastapi/libs` (schema chung) + `docs` | Định nghĩa `ChatIn.capabilities`, `Action`, `ActionResult`, danh sách `target.key`, `resources`. Một nơi duy nhất, test hợp đồng khoá | contract test xanh |
| T2 Core | `services/core/.../tools` | `ToolIn.dry_run` cho `create_watch`/`cancel_watch` (tách validate khỏi commit, rollback ở dry-run); nhận `sql` từ copilot cho watch custom; chặn watch trùng ở propose | unit test: dry-run không ghi DB; trùng bị từ chối |
| T3 Notification | `services/notification` | `PATCH /internal/users/{id}/preferences` (service key) dùng lại `update_preferences` | test: chỉ service key gọi được; chỉ 3 trường hợp lệ |
| T4 Copilot | `services/copilot` | `capabilities`; lọc SPECS theo role, consent, `detail`, capability (D8); đổi `create_watch`/`cancel_watch` sang propose; tool `navigate`/`set_theme`/`set_language`/`set_notification_preference`; `reply.actions`; 3 endpoint confirm/cancel/undo (khoá hàng, kiểm lại quyền và precondition, replay khi đã `succeeded`, hết hạn 10 phút); một nguồn `WRITES`; sửa prompt `chat.py:130`; gắn `untrusted` cho trường text tự do | test: tap kép = 1 watch; viewer không thấy tool ghi; hết hạn → `expired`; client không capability không thấy tool ghi |
| T6 Expo | `wattprint-expo/src/features/copilot`, `src/screens/wappi` | parser chấp nhận event mới; `ActionCard` (trước → sau, nút Xác nhận chỉ bật sau `done`); `features/copilot/actions/invalidate.ts` thay `WATCH_TOOLS`; map target sang route; snackbar cho theme/ngôn ngữ; mutation confirm có `scope` | jest + `pnpm check` |
| T7 Next | `wattprint-nextjs/apps/dashboard/features/copilot`, `app/api/copilot/chat` | BFF cho phép `capabilities`; schema; `ActionCard`; server action `confirmWappiAction` + `refresh()`; đổi ngôn ngữ sau `done` và sau khi user bấm | typecheck, test |
| T5 Voice | `wattprint-expo/src/features/copilot/voice`, `src/screens/wappi/components` | pha `confirming`: TTS đọc câu dựng từ `preview`, ghi âm ≤4s, khớp client theo locale đang chọn, từ khoá lấy từ i18n (D4), nhắc lại 1 lần rồi chuyển về nút; card thu gọn dưới avatar; nút Interrupt = Huỷ; hành động không undo chỉ nhận bấm; invalidate sau thực thi | jest cho grammar (bảng ca khớp/không khớp cho từng locale vi và en, gồm "yes" khi app tiếng Việt thì không khớp), kiểm Pixel 8a. Việc cần kiểm trước khi code: STT của voice có nhận tham số ngôn ngữ không, nếu không thì transcript có thể sai locale |
| T5b Phân loại trả lời | `services/copilot` (endpoint `POST /copilot/voice/classify-reply`) + Expo voice | Bộ phân loại LLM nhỏ, structured output `{confirm,cancel,modify,unclear,confidence}`, không tool, chỉ nhận transcript + `preview` một đề xuất; tính vào `_voice_quota`; client chỉ gọi khi tầng 1 không khớp; bỏ qua backchannel trong lúc TTS; bộ ca đánh giá (vi/en, nhiễu, mơ hồ) và đo độ chính xác, độ trễ trên máy thật | eval đạt ngưỡng ghi trong `review.md`; test: `confirm` với việc không undo vẫn không thực thi |
| T8 Tích hợp | cả ba repo | Luồng đầy đủ: nói "báo tôi khi hoá đơn vượt 1 triệu" → card → "xác nhận" → watch hiện ở tab Cảnh báo. Lặp lại bằng nút trên Expo và Next. Ảnh chụp sáng/tối vi/en | evidence trong `review.md` |

## Phase 2 (sau khi Phase 1 xong và được duyệt)

`start_plan`, `plan_progress`, `stop_plan`, feedback alert, chip ngân sách, dòng plan trong tổng kết tuần, cờ `discard`. Chia task tương tự, viết plan chi tiết lúc bắt đầu.

## Quy trình khi triển khai

- Worker theo bảng trong `CLAUDE.md` gốc: code theo task rõ → `agy` gemini-4-neon (hết usage thì Claude Sonnet hoặc codex gpt-6.2-sol); T4 và review R1 dùng Claude Opus.
- Review: R1 Opus toàn bộ, vòng sau scoped. Commit local sau mỗi task, không push.
- Mỗi repo tự chạy `pnpm check` hoặc bộ test của nó trước khi báo xong.
- Ghi tiến độ vào `status.md` trong thư mục này.

## Chưa làm trong đợt này

Toàn bộ code. Đợt này chỉ lưu spec, plan và báo cáo nghiên cứu.
