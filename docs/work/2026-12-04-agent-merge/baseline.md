# Số liệu và hành vi trước khi gộp (đo 2026-12-04)

Mốc so sánh cho mọi bước. Mã: wattprint-fastapi `40fb802`, wattprint-agent `4634e90`.

## Kiểm thử

| Bộ | Lệnh | Kết quả |
|---|---|---|
| agent `verify.sh` | host, không có hạ tầng | 402 test, bỏ qua 19, 21s |
| agent đầy đủ | Postgres 17 + Qdrant tạm, `unittest discover` | 402 test, bỏ qua 0, 30s |
| fastapi | trong container `api`, bỏ 2 file cần sklearn | 1276 passed, 7 skipped, 26 deselected, 10 phút 26 giây |

API cũ: [openapi-agent-before.json](openapi-agent-before.json) (71 path).

## Bảng hành vi

| # | Hành vi | Trước khi gộp |
|---|---|---|
| 1 | Thiếu / sai `X-Service-Key` | 401 / 401; đúng khóa 200 |
| 2 | Claim giả | 401 "Claim phạm vi không hợp lệ hoặc đã hết hạn." |
| 3 | Câu hỏi số liệu 7 ngày, vẽ cột | 200 answered, 7 dòng, chart `bar` |
| 4 | `/chat/stream` | event preprocess, question_started, tool_started, tool, answer_delta, answer, question_answered, done |
| 5 | Câu mơ hồ rồi trả lời tiếp (`resume_id`) | needs_clarification, sau đó answered, 5 dòng, `bar_grouped` |
| 6 | Claim `daily` hỏi theo giờ | không có dòng theo giờ |
| 7 | Yêu cầu xóa cảnh báo | từ chối, không chạy SQL |
| 8 | Câu có số điện thoại | 200; số chỉ xuất hiện lại cho chính người hỏi (che khi gửi LLM: do `pii_masker` + test) |
| 9 | `/retrieve`; ingestion enqueue | 200; 202, cả 6 topic `succeeded` |
| 10 | Cảnh báo tự chọn (`_one_number_sql` thật) | sinh được SQL trên `copilot_ro` |
| 11 | Wappi qua gateway (khách demo, số liệu tự do) | 200; bước "Xem mô tả bảng", "Chạy truy vấn", "Dựng biểu đồ"; widget `table`; có nguồn |
| 12 | Worker kéo bản đọc, đủ 12 view | home 3, device 19, series 22, bill 33, bill_item 244, alert 23, suggestion 0, forecast_snapshot 90, reading_1h/1d và device_estimate_1h/1d > 0 |
| 13 | Nhà A đọc view `home` | 1 dòng, 0 dòng của nhà B; series thấy 6 = số series của A |
| 14 | Mức `daily` | `reading_1h` 0 dòng; `reading_1d.last_w` toàn NULL |
| 15 | Không có token | 0 dòng |
| 16 | `analytics_ro` DELETE view / đọc bảng gốc | permission denied / bị chặn |
| 17 | Khởi động lại stack | tự lên, 200, worker kéo lại, không traceback |

Chạy lại: script dò ở scratchpad của phiên làm việc, gọi đúng đường của core/copilot (URL, khóa lấy từ env container `api`).
