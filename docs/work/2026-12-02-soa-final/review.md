# Review

R1 (sdlc:reviewer, opus), 15 phát hiện, verdict: sửa 1-6 trước khi dùng làm hợp đồng triển khai. Đã sửa trong target.md: 1 (hai chỗ chéo bằng ORM, mục 3), 2 (tb_suggestion về energy-db), 3 (xóa lịch sử một phần trong export erased), 4 và 5 (pha 1 không gọi account; recipients và đồng ý kiểm ở pha 2, account lỗi không tính attempts, có phát lại DLQ), 6 (consumer member.* của energy và copilot ở M3.1), 7 (lease 60 s, lease_token, hết hạn tính attempts), 8 (hạn 1 ngày, loại viewer), 9 (ON CONFLICT DO NOTHING, target), 10 (azp/typ ở /internal/authz), 11 (phụ thuộc M6.2, M7; job cleanup ai_tool_call), 12 (lý do giữ copilot_ro), 13 (đếm test, plans.py:314). Sơ đồ target-alert-flow vẽ lại theo hai pha.

Chưa làm: R2 scoped; mục 14 (tb_idempotency ở copilot/notification) và 15 (test thứ tự route Envoy) ghi nhận, chưa đưa vào mốc. Không kiểm: demo.py, detectors.py:324-347, outbound.py:105-160, chat.py:360-436 và các repo web/Expo/agent.
