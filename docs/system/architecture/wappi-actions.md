# Kiến trúc hành động trong app của Wappi

Tài liệu này mô tả kiến trúc và các quyết định thiết kế đã chốt cho luồng hành động trong app của Wappi (`actions_v1`), đối chiếu với mã ngày 2026-12-18 và [spec gốc](../../work/2026-12-17-wappi-actions/spec.md).

## Luồng đề xuất, xác nhận và thực thi

Mọi thao tác ghi từ Wappi tách làm hai bước: mô hình chỉ gọi dry-run để tạo đề xuất (`Action`), còn server chỉ thực thi khi người dùng xác nhận qua HTTP mà không gọi lại mô hình. Hợp đồng chung nằm ở `libs/wattprint_common/wattprint_common/actions.py` và snapshot tại `docs/work/2026-12-17-wappi-actions/contract.schema.json`.

![Luồng trình tự Propose, Confirm, Execute, Verify và luồng SSE action_result khi confirm trả 409 action_running](../diagrams/wappi-actions-sequence.svg)

*Hình 1. Tách lập kế hoạch bằng mô hình khỏi bước thực thi có xác nhận và khóa idempotency.*

## Máy trạng thái của hành động

Mỗi đề xuất là một dòng trong `ai.ai_action` (migration `4c1e8a7d2b95` trong `services/copilot/alembic`). Trạng thái đi theo `ActionStatus` trong `libs/wattprint_common/wattprint_common/actions.py`.

![Máy trạng thái ActionStatus của ai.ai_action từ proposed qua executing tới succeeded, failed, cancelled, expired và undone](../diagrams/wappi-action-state.svg)

*Hình 2. Vòng đời trạng thái của một bản ghi `ai.ai_action`.*

## Đề xuất chủ động và thông báo giữa kỳ

- Khi watch tiền điện (`bill_vnd` hoặc `forecast_vnd`, điều kiện `gt`) nổ, `services/copilot/copilot_service/services/proactive.py` nhận `energy.alert.opened`. Nếu chủ watch không phải `viewer`, đã đồng ý `wappi` và chưa có thẻ hệ thống nào đang chờ trong nhà đó, Copilot tạo hội thoại mới kèm một thẻ `provenance.source=system` (sống 24 giờ, không gọi LLM) và phát `copilot.proposal.ready` để Notification gửi push mở đúng hội thoại (`target=wappi`, `conversation_id`).
- Worker `insight` chạy `plan_checkins` mỗi giờ và phát `energy.plan.checkin` trong khung 08:00 giờ nhà cho kế hoạch tiết kiệm đang chạy từ nửa kỳ tới ngày cuối. Notification gửi một push `plan_checkin` mỗi kế hoạch.

## Nhật ký quyết định thiết kế

Các quyết định sau được chốt trong [spec.md](../../work/2026-12-17-wappi-actions/spec.md) và giữ nguyên trong mã hiện hành (riêng D5 đã nâng cấp sang `ai.ai_action` ở Phase 3).

| Mã | Quyết định | Lý do |
|---|---|---|
| D1 | Tách Propose, Confirm, Execute và Verify; LLM chỉ đề xuất, server thực thi sau xác nhận | Ngăn prompt injection bằng tách quyền trong mã, không dựa vào prompt. |
| D2 | Hỗ trợ xác nhận bằng cả nút bấm và giọng nói từ Phase 1 | Chế độ giọng nói là bề mặt sử dụng chính của Wappi trên Expo. |
| D3 | Giọng nói chỉ xác nhận được hành động có hoàn tác; hành động không hoàn tác (`cancel_watch`, `stop_plan`, `alert_feedback`) bắt buộc bấm | Tránh mất dữ liệu khi nhận dạng giọng nói nghe nhầm. |
| D4b | Thay D4 và D4a bằng bộ phân loại LLM không phụ thuộc ngôn ngữ (`POST /copilot/voice/classify-reply`), bỏ danh sách từ khóa i18n; giữ chốt không phụ thuộc ngôn ngữ (cửa sổ sau TTS, bỏ tiếng đệm, ngưỡng độ tin cậy `0.8`, chỉ `confirm` khi hoàn tác được) | Luật từ khóa dễ sai ở cả hai chiều và không mở rộng được sang ngôn ngữ khác. |
| D5 | Phase 1 lưu đề xuất trong `Message.reply.actions[]`; Phase 3 chuyển sang bảng `ai.ai_action` kèm migration `4c1e8a7d2b95` | Phase 1 không cần migration; Phase 3 cần truy vấn thẻ đang chờ và khóa dòng theo `action_id`. |
| D6 | Confirm đi qua `POST /copilot/actions/{id}/confirm`, không gọi LLM, dùng khóa idempotency `action:{id}`, hạn 10 phút cho thẻ chat (24 giờ cho thẻ hệ thống) | Bấm kép hoặc thử lại mạng chỉ thực thi đúng một lần. |
| D7 | Tối đa một đề xuất ghi mỗi câu trả lời | Giao diện và giọng nói chỉ đọc và xác nhận một việc mỗi lượt. |
| D8 | Client khai báo `capabilities: ["actions_v1"]`; client cũ không thấy công cụ ghi và chỉ nhận liên kết | Tránh client cũ ghi dữ liệu mà không có bước xác nhận. |
| D9 | Liên kết sâu dùng khóa ngữ nghĩa `{key, params}` kèm danh sách cho phép ở từng client | Một hợp đồng dùng chung cho cả web Next.js và Android Expo. |
| D10 | Đổi giao diện và ngôn ngữ là lệnh phía client (`ui_command`) có hoàn tác bằng snackbar; web đổi ngôn ngữ sau `done` | Tránh tải lại trang làm đứt luồng SSE đang chạy. |
| D11 | Chế độ giọng nói không tự chuyển trang (`navigate` bị bỏ qua) | Tự chuyển trang sẽ đóng phiên giọng nói đang hoạt động. |
| D12 | Chặn đề xuất watch trùng ngay ở bước dry-run theo `metric`, `op`, `threshold` và `device` | Tránh tạo hai watch giống hệt nhau. |
| D13 | Watch tùy chỉnh lấy SQL ở bước dry-run và giữ trong `args` để confirm dùng lại | Tránh gọi Text2SQL hai lần và sinh ra hai câu SQL khác nhau. |
| D14 | Ngân sách tự đặt ("giữ hóa đơn dưới 800k") dùng watch `forecast_vnd gt`; thẻ ngân sách nối tiếp sau `start_plan` dùng `bill_vnd gt` với `ends_on` là ngày hết kế hoạch | Không cần thêm mô hình dữ liệu mới; `bill_vnd` tránh báo giả ngay lúc vừa bắt đầu kế hoạch. |
| D15 | Không thực hiện thao tác đổi nhà, tài khoản, bảo mật, đồng ý, thành viên, mức chi tiết hay xóa lịch sử qua Wappi (chỉ mở liên kết) | Các thao tác này cần xác minh và đồng ý riêng trên màn hình chuyên biệt. |
