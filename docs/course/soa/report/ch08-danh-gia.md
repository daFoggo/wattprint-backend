# Chương 8. Đánh giá và hạn chế

Chương này đối chiếu trung thực kết quả xây dựng WattPrint với các yêu cầu của đề bài, tổng hợp nợ kỹ thuật đang mở trong `docs/debt.md` và xác định các việc cần làm tiếp theo khi mở rộng quy mô vận hành.

## 8.1. Đánh giá trung thực theo yêu cầu

Đáp ứng M1 đến M8, B1 đến B4.

Ở phần kiến trúc và kiểm chứng kỹ thuật, hệ thống đạt các kết quả đo được sau:

- Phân rã dịch vụ và sở hữu dữ liệu (M2): năm service (`account`, `energy`, `copilot`, `notification`, `text2sql`) có thư mục mã, Dockerfile và cơ sở dữ liệu riêng. Công cụ `services/core/scripts/check_ownership.py` xác nhận `0` khóa ngoại, `0` câu SQL và `0` import chéo. Các bảng cũ của `account`, `copilot` và `notification` trong cơ sở dữ liệu `energy` đã được xóa bằng hai migration `a8d3f6b1c4e7` và `c5e9a2d7f1b8` sau khi sao lưu và kiểm tra khôi phục (`docs/work/2026-12-09-course-docs/evidence.md:161-176`).
- Cổng vào và hợp đồng API (M3, M4, B2): Envoy là điểm vào duy nhất cho bốn service công khai, xác thực JWT bằng JWKS và kiểm tra quyền qua `ext_authz` theo cơ chế fail-closed (`envoy/envoy.yaml:57-87`). Năm tệp OpenAPI có tổng cộng 129 operation (124 nghiệp vụ và 5 `/health`), khớp với hợp đồng `tests/contract/test_openapi_contract.py`.
- Độ tin cậy và luồng nhiều bước (M5, M6, B1, B3): `ServiceClient` cung cấp timeout, thử lại có giới hạn, circuit breaker có sửa lỗi half-open và bulkhead. Thí nghiệm lỗi chứng minh việc cô lập lỗi khi tắt `energy`, `copilot-db` hay `text2sql`, outbox giữ sự kiện khi tắt RabbitMQ, saga xóa tài khoản tự hoàn tất sau khi Keycloak hết treo và tin nhắn hỏng đi vào DLQ sau 6 lần giao.
- Kiểm thử và CI (M8, B4): 4 bộ Postman qua cổng Envoy đạt 60 request, 88/88 assertion xanh với `CONSENT_ENFORCED=true`; bộ `pytest` thu thập 1 360 test trong container `api` và 380 test đạt trên `text2sql`; CI GitHub Actions xanh trên 5 lần chạy gần nhất của nhánh `main` (run `48171174316`).

Bên cạnh các hạng mục đạt yêu cầu, nhóm ghi nhận thẳng thắn năm hạn chế hiện tại:

1. Dựng máy sạch và môi trường sản xuất (M7): phép thử `docker compose up` trên bản clone sạch ngày 09/12/2026 mới hoàn tất bước build 22 image (`189 s`) rồi dừng do máy ảo Docker 8 GB cạn RAM khi chạy song song stack dev (`evidence.md:178-186`). Tệp `docker-compose.prod.yml` mới được kiểm tra bằng `docker compose config` và 8 contract test, đã chạy trên máy chủ thật từ ngày 09/12/2026 nhưng cơ sở dữ liệu energy vẫn là container `db` của compose, chưa thử với PostgreSQL ngoài (`docs/system/deploy.md:3,66`).
2. Phạm vi CI và giám sát (B4): hệ thống mới đáp ứng phần CI chạy kiểm thử tự động. Bộ Newman chưa chạy trong CI vì cần toàn bộ stack và dữ liệu mẫu (`docs/debt.md:110`), và hệ thống chưa có công cụ gom log tập trung.
3. Ứng dụng di động Expo trong hệ sinh thái: ngoài giao diện web (`wattprint-nextjs`), hệ thống có ứng dụng Android (`wattprint-expo`) gọi cùng cổng Envoy và Keycloak PKCE. Hiện bảy miền (`auth`, `profile`, `household`, `privacy`, `notifications`, `billing` và danh sách `devices`) đã nối API thật; năm phần còn lại (chi tiết `devices`, `energy`, `alerts`, `plan`, `copilot`) vẫn dùng dữ liệu mock và chưa được chạy kiểm chứng trên điện thoại thật (`docs/work/2026-12-09-course-docs/decisions.md` D25, `status.md:149`).
4. Hai tính năng tạm ngưng hoặc chưa khép kín: hai endpoint giọng nói của `copilot` (`/copilot/voice/transcribe`, `/copilot/messages/{id}/speech`) đang tạm trả `503 voice_unavailable` do chưa có nhà cung cấp mới (`README.md:136`); route `GET /copilot/conversations` còn xuất hiện 2 đến 3 lần `503` trên 10 mẫu khi `energy` ngừng (`docs/course/soa/api/fault-results.md:134,139`).
5. Ràng buộc dùng chung mã nguồn: năm service vẫn dùng chung thư viện nội bộ `libs/wattprint_common` và một tệp khóa `uv.lock` trong cùng monorepo (`docs/course/soa/requirement-map.md:14`).

## 8.2. Nợ kỹ thuật đã ghi nhận

Tất cả các lối tắt chấp nhận trong quá trình phát triển được đánh dấu bằng chú thích `shortcut:` trong mã và tổng hợp tại `docs/debt.md`. Bảng 8.1 phân nhóm các khoản nợ kỹ thuật chính kèm điều kiện phải trả.

*Bảng 8.1. Tổng hợp nợ kỹ thuật đang mở từ `docs/debt.md`.*

| Nhóm | Nợ kỹ thuật | Vị trí trong mã / tài liệu | Điều kiện cần trả |
|---|---|---|---|
| Giao tiếp SOA | `copilot` gọi `text2sql` bằng luồng `httpx` trực tiếp, chưa đi qua `ServiceClient` nên không có circuit breaker | `services/copilot/copilot_service/services/tools.py`, `docs/debt.md:15` | Khi lưu lượng hỏi SQL tăng và cần ngắt mạch riêng cho luồng mở stream |
| Giao tiếp SOA | Giới hạn tần suất đếm trong bộ nhớ từng tiến trình API (N worker sẽ cho phép gấp N lần ngưỡng) | `account_service/services/demo.py:46`, `members.py:33`, `copilot_service/routes/copilot.py:149` | Khi mở rộng nhiều bản sao (worker/replica) của `account` hoặc `copilot` |
| Hàng đợi sự kiện | Sự kiện RabbitMQ không đặt cờ `mandatory`; consumer xử lý từng tin một; `created_at` của outbox lấy giờ mở giao dịch | `libs/wattprint_common/wattprint_common/events.py:80,97,243`, `docs/debt.md:24-26` | Khi thêm sự kiện mới có nguy cơ thiếu queue gắn, có handler chậm hoặc cần thứ tự chặt |
| Hàng đợi sự kiện | Lease gửi thông báo 60 s và vòng quét xóa tài khoản 60 s chỉ an toàn khi chạy một tiến trình worker | `docs/debt.md:99,101` | Khi chạy nhiều bản sao `notification` hoặc nhiều worker xóa tài khoản |
| `text2sql` | Chỉ một `text2sql-worker` kéo bản đọc; xóa connection không xóa vector trong Qdrant; `/internal/export` chưa phân trang | `analytics_sync.py`, `docs/debt.md:16-17,104` | Khi chạy nhiều worker đồng bộ, xóa tạo connection thường xuyên hoặc dữ liệu xuất đạt vài chục nghìn dòng |
| Kiểm thử & CI | Bộ Postman (Newman) chưa tích hợp vào `.github/workflows/ci.yml` | `docs/debt.md:110` | Khi bổ sung bộ dữ liệu seed nhỏ gọn trong git không phụ thuộc REFIT CSV lớn |
| Quyền riêng tư & AI | Thành viên mức `daily` vẫn thấy số hôm nay theo thiết bị chạy liên tục; bộ lọc PII chưa dùng NER cho tên, địa chỉ; kho RAG thiếu toàn văn một số văn bản PDF ảnh | `docs/debt.md:35-43` | Khi siết chặt quy tắc mức `daily`, nâng cấp ẩn danh PII và OCR bổ sung văn bản pháp luật |
| Dự báo & NILM | Mô hình dự báo thua trung bình ngày trong tuần ở House 2 (MAPE 14,8% so với 9,3%), độ phủ P10–P90 đạt 35–65%; chỉ 5/18 mô hình thiết bị NILM thắng trung bình | `docs/debt.md:44-65` | Khi có thêm lịch sử đo dài hơn và tinh chỉnh đặc trưng đếm lượt chạy thiết bị |

Chạy lại liệt kê các dòng `shortcut:` trong mã: `rg "shortcut:" services libs`.

## 8.3. Hướng phát triển tiếp theo

Từ các hạn chế ở Mục 8.1 và điều kiện trả nợ ở Bảng 8.1, nhóm xác định năm việc ưu tiên theo thứ tự tác động thực tế:

1. Hoàn tất phép đo dựng máy sạch và triển khai máy chủ thật: chạy lại `docker compose up -d --wait` và `scripts/smoke_up.sh` trên bản clone sạch khi dừng stack dev (hoặc máy có trên 8 GB RAM) để chốt thời gian dựng chuẩn; kiểm thử khởi động `docker-compose.prod.yml` cùng PostgreSQL ngoài và khôi phục từ `deploy/backup.sh`.
2. Đưa bộ Newman vào CI và bổ sung log tập trung: tạo bộ dữ liệu seed nhẹ cho một nhà mẫu để chạy 4 collection Newman tự động trong GitHub Actions; gom access log của Envoy và log ứng dụng vào một điểm tập trung theo `X-Request-Id`.
3. Khép kín chịu lỗi cho `copilot` và `text2sql`: bọc đường mở luồng stream tới `text2sql` bằng breaker riêng, xử lý nguyên nhân 2–3 mẫu `503` của `/copilot/conversations` khi `energy` dừng, và sửa điều kiện nghỉ LLM khi chỉ cấu hình một nhà cung cấp.
4. Chuẩn bị mở rộng nhiều bản sao (horizontal scaling): chuyển bộ đếm giới hạn tần suất sang kho dùng chung (như Redis hoặc bảng khóa), thêm khóa phân tán cho worker `notification` và `text2sql-worker`, đồng thời tách `uv.lock` nếu các service cần phát hành độc lập.
5. Hoàn thiện phần người dùng cuối: nối nốt năm miền còn mock trên ứng dụng di động `wattprint-expo` sau khi thống nhất API chi tiết, kiểm thử trên thiết bị thật và bổ sung nhà cung cấp giọng nói mới cho Wappi.
