# Trạng thái: Wappi thao tác trong app

Cập nhật ngày 2026-12-18. Phạm vi gồm cả ba giai đoạn trong [spec.md](spec.md): Phase 1, Phase 2 và Phase 3. Non-goals an toàn (giới hạn T3 và phân quyền ghi) giữ nguyên.

## Tiến độ

| Task | Repo | Trạng thái | Commit |
|---|---|---|---|
| T1 contract | `wattprint-fastapi` | Xong (`libs/wattprint_common/wattprint_common/actions.py`, `contract.schema.json`, `tests/contract/test_actions_contract.py`) | `cd6cbf2` |
| T2 core dry_run | `wattprint-fastapi` | Xong (dry-run và chặn watch trùng) | `112dac7` |
| T3 notification prefs internal | `wattprint-fastapi` | Xong (`PATCH /internal/users/{id}/preferences`, `POST /internal/users/{id}/notifications/read-all`) | `3ac086d` |
| T4 copilot | `wattprint-fastapi` | Xong, qua R1 Opus và R2 scoped (`review-t4.md`) | `41f5d4b`, `1f454a7`, `727a902` |
| T5b voice classify-reply | `wattprint-fastapi` | Xong, 19/19 ca kiểm thử văn bản, 0 xác nhận nhầm, p50 khoảng 2 giây (`review.md`) | `b5981c4`, `a1e881c` |
| T5 Expo voice | `wattprint-expo` | Xong code, kiểm thử và sửa sau R1/R2 (`review.md`) | `3da9bb7`, `14a9e16`, `1c14e9c`, `fe8596f`, `dbd4493` |
| T6 Expo Phase 1 | `wattprint-expo` | Xong thẻ hành động, confirm/cancel/undo, lệnh giao diện và hiển thị `repeat` | `620c534`, `6a7dfa8` |
| T7 Next Phase 1 | `wattprint-nextjs` | Xong thẻ hành động, confirm/cancel/undo, lệnh giao diện, khóa `alerts` và hiển thị `repeat` | `5d1abdf`, `1b479a6`, `69758eb`, `afe3ae3`, `78ea1f7`, `7f0afef` |
| T8 tích hợp và kiểm thiết bị | `wattprint-expo`, `wattprint-nextjs` | Xong luồng bấm thẻ trên Pixel 8a (`945972a`, `d4d8e23`) và kiểm live trên web (`1bc07ed`, `89c4f81`); các mục chưa kiểm ghi ở mục Chưa chạy bên dưới | `945972a`, `d4d8e23`, `1bc07ed`, `89c4f81` |
| Phase 2 backend | `wattprint-fastapi` | Xong `start_plan`, `stop_plan`, `plan_progress`, `alert_feedback`, `follow_up`, preview `repeat` và thông báo viewer chỉ xem (`review-phase2.md`) | `ba39de0`, `6927164`, `aad0fb8`, `7780d96`, `53cec79` |
| T9 Expo Phase 2 | `wattprint-expo` | Xong thẻ `stop_plan` (giữ để xác nhận), `alert_feedback`, widget `plan_progress`, `follow_up`, dòng đang lưu cho cả bấm và giọng nói | `a9656c9`, `928ab31` |
| Next Phase 2 | `wattprint-nextjs` | Xong thẻ kế hoạch, widget `plan_progress` và dòng đang lưu trên trang Cảnh báo và Kế hoạch | `cd09d59`, `9e929ef` |
| Phase 3 backend | `wattprint-fastapi` | Xong bảng `ai.ai_action`, luồng `GET /copilot/actions/{id}/events`, đề xuất chủ động khi watch tiền điện nổ, push `plan_checkin` và cập nhật OpenAPI ([review Phase 3](../2026-12-18-wappi-phase3/review.md)) | `52aae43`, `40eb1af`, `27920c5`, `a46e4a9`, `b1a6755`, `7faaa6e`, `2cc213a`, `7cbcfc0`, `bdd6ac2` |
| Phase 3 Expo và Next | `wattprint-expo`, `wattprint-nextjs` | Xong thông báo Phase 3, thẻ hệ thống, luồng SSE `action_result`, liên kết hội thoại và sửa theo review R1/R2 | `96d06d5`, `efd7f79`, `88e66b0` (Expo); `a80bf3c`, `d356be0`, `e7e4db7`, `89c4f81` (Next) |

## Kết quả cuối cùng

### Đã bàn giao

- Phase 1: hợp đồng `actions_v1` trong `libs/wattprint_common/wattprint_common/actions.py`, đề xuất và xác nhận, hủy hoặc hoàn tác cho watch và tùy chọn thông báo, lệnh giao diện (`navigate`, `set_theme`, `set_language`), phân loại câu trả lời bằng giọng nói (`POST /copilot/voice/classify-reply`).
- Phase 2: kế hoạch tiết kiệm (`start_plan`, `stop_plan` giữ nút xác nhận, widget `plan_progress`), phản hồi cảnh báo (`alert_feedback`), thẻ đề xuất ngân sách nối tiếp (`follow_up`), hiển thị chu kỳ lặp `repeat` trên thẻ tạo watch, và thông báo rõ quyền chỉ xem cho vai trò `viewer`.
- Phase 3: bảng `ai.ai_action` kèm migration chuyển dữ liệu cũ từ `reply.actions`, luồng SSE `GET /copilot/actions/{id}/events` trả `action_result`, đề xuất chủ động khi watch tiền điện nổ kèm push mở đúng hội thoại (`target=wappi`, `conversation_id`), và push check-in giữa kỳ kế hoạch (`plan_checkin`).

### Các vòng review theo repo

| Repo | Kết quả review |
|---|---|
| `wattprint-fastapi` | Opus R1 theo từng chặng và các vòng scoped (T4, T5b, Phase 2, Phase 3) đều đạt ship. Chi tiết ở [review-t4.md](review-t4.md), [review.md](review.md), [review-phase2.md](review-phase2.md) và [review Phase 3](../2026-12-18-wappi-phase3/review.md). |
| `wattprint-nextjs` | R1 có 3 Must, 3 Should và 2 Minor. Sau khi sửa, R2 đạt ship (`e7e4db7`, `89c4f81`). |
| `wattprint-expo` | R1 có 3 Must, 1 Should và 2 Minor. Sau khi sửa, R2 đạt ship và sửa thêm 1 Minor (`1c14e9c`, `fe8596f`, `dbd4493`). |

### CI xanh trên `main`

| Repo | CI run | Commit |
|---|---|---|
| `wattprint-fastapi` | `50173420198` | `bdd6ac2` |
| `wattprint-expo` | `50182843820` | `88e66b0` |
| `wattprint-nextjs` | `50178581507` | `89c4f81` |

### Lưu ý triển khai

1. Triển khai backend trước ứng dụng web và Android.
2. Migration tạo bảng `ai.ai_action` là một revision mới (`4c1e8a7d2b95` trong `services/copilot/alembic`), tự chạy khi container `copilot` khởi động và chuyển các hành động cũ từ `reply.actions` sang bảng mới.
3. Khởi động lại Envoy (`docker compose up -d --force-recreate envoy`) để áp route `/api/v1/copilot/actions/{id}/events` không giới hạn 30 giây.
4. Client cũ không gửi `actions_v1` nên không nhận công cụ ghi và tiếp tục hoạt động bình thường.

### Chưa chạy (NOT RUN)

- Độ chính xác và độ trễ nhận dạng giọng nói trên micro thật.
- Cuộc gọi đến và chuyển quyền âm thanh (audio-focus) trên điện thoại.
- Trình đọc màn hình TalkBack trên Android.
- Khóa và mở khóa màn hình khi thẻ hành động đang mở.
- Ảnh chụp phụ đề lúc Wappi đang nói ở giao diện tối và tiếng Anh.
- Giao diện web ở chiều rộng 375 px (cửa sổ trình duyệt đang phóng to).
- Thẻ hết hạn và thẻ do hệ thống tạo (`provenance.source=system`) trên môi trường thật.
- Thẻ `alert_feedback` trên môi trường thật.
- Tình huống tranh chấp 409 (`action_running`) trên môi trường thật.
- Ảnh chụp thiết bị Expo ở giao diện sáng và tiếng Việt.
- Luồng thông báo đẩy Phase 3 đầu cuối trên thiết bị thật.

### Quyết định mở cho chủ project

- Biểu đồ tụt giảm ngày 16 và 17/12 do hai ngày nghỉ trong dữ liệu REFIT khi dịch ngày với `shift_days=4368`. Chủ project cần chọn hiển thị banner vắng nhà hay đổi giá trị `shift_days`.

## Đợt dọn cuối, 18/12/2026 (vắng nhà)

- Đã xong: chip "Vắng nhà" ở tab Đang dùng (Expo `4d8d9df`) và ô tiền điện Overview (web `26f4ee9`); bỏ `deviceId`
  thừa ở `/add-watch` (`e12f4da`); tài liệu (`a4cac34`, `58f050c`, `3a6eb2e`). Một vòng review: ship, 3 minor
  (sửa 1; bác 2: `deviceLevels` còn được dùng, early return làm hai lượt đọc nối tiếp).
- Chưa kiểm: hai chip mới trên app đang chạy (điện thoại rút khỏi adb); thẻ so sánh bốn tuần và giao diện tối trên
  điện thoại; web 375 px và giao diện sáng; mic thật, cuộc gọi đến, TalkBack, push Phase 3.
- Còn lại cho chủ project: deploy (backend trước); đợt thiết kế lại phần cảnh báo (hoãn 11/12).
