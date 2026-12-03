# Chương 6. Đánh giá và hạn chế

Chương này đối chiếu hệ thống với đề bài và nêu giới hạn. Bảng từng yêu cầu kèm số dòng bằng chứng nằm ở `docs/course/soa/requirement-map.md`; chương này lấy kết luận và trỏ về đó. Trạng thái: **Có** (đủ theo chữ của đề), **Một phần**, **Chưa**.

## 6.1 Tóm tắt

| Nhóm | Có | Một phần | Chưa |
|---|---|---|---|
| Yêu cầu bắt buộc (8) | 6 | 2 (M3, M7) | 0 |
| Điểm cộng (4) | 4 (B4 hẹp) | 0 | 0 |

Hệ thống đã tách thành năm service sau một gateway. Hai điểm chưa đủ chữ của đề: tệp OpenAPI của text2sql chưa khai lỗi 4xx, và text2sql cần một lệnh compose thứ hai.

## 6.2 Yêu cầu bắt buộc

| # | Đề bài đòi | Hiện trạng | Trạng thái |
|---|---|---|---|
| M1 | Bài toán, người dùng, ít nhất 5 quy tắc | Chương 1; chín nhóm quy tắc có mã lỗi | Có |
| M2 | Ít nhất 3 service có mã và dữ liệu riêng, giải thích cách chia | Năm service, mỗi service một thư mục, Dockerfile, database; `check_ownership.py`: 0 khóa ngoại, 0 SQL, 0 import chéo. Còn dùng chung thư viện `wattprint_common` | Có |
| M3 | Mỗi service ít nhất 4 endpoint REST, một endpoint trả 4xx theo nghiệp vụ, một tệp OpenAPI | Account 15, energy 30, copilot 9, notification 4; bốn tệp OpenAPI khai 4xx. Tệp của text2sql chỉ khai 200, 201, 204, 422 | Một phần |
| M4 | Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách | Envoy là cổng công bố duy nhất của bốn service; `/api/v1/internal` trả 404. Compose của agent có cổng riêng 11101 cho text2sql | Có |
| M5 | Timeout và thử lại cho mọi lời gọi; phân biệt 4xx với 503, 504; địa chỉ từ biến môi trường; `/health` | Mục 4.2; `ServiceClient`; bốn service có `/health` với `SELECT 1`. Giới hạn: lỗi LLM và text2sql sau khi luồng mở không thành 503 hay 504; địa chỉ upstream của Envoy viết cứng | Có |
| M6 | Luồng qua ít nhất 2 service có hoàn tác hoặc trạng thái chờ | Saga xóa tài khoản qua năm bên (chương 8); khách demo xóa ngược khi lỗi, không xóa được thì `ORPHAN` | Có |
| M7 | Dockerfile mỗi service, một lệnh `docker compose up` chạy cả hệ thống | Bốn Dockerfile, một lệnh cho backend. Text2sql chạy bằng compose thứ hai | Một phần |
| M8 | Postman ít nhất 10 request có lỗi nghiệp vụ; ít nhất 2 tình huống lỗi có số liệu trước và sau | Bốn bộ, 60 request, 88 assertion, 0 lỗi; chín kịch bản lỗi sau khi tách, "trước" lấy từ K1 đến K6 | Có |

## 6.3 Điểm cộng

| # | Đề bài đòi | Hiện trạng | Trạng thái |
|---|---|---|---|
| B1 | RabbitMQ, consumer idempotent, DLQ | Outbox, inbox `tb_processed_message`, queue quorum giao tối đa 5 lần rồi vào `<queue>.dlq`, script phát lại | Có |
| B2 | JWT kiểm ở gateway | `jwt_authn` (chữ ký, `iss`, `aud`), sau đó `ext_authz` | Có |
| B3 | Circuit breaker hoặc bulkhead | Cả hai trong `ServiceClient`; Envoy giới hạn yêu cầu mỗi cluster. Lời gọi tới LLM, text2sql, Keycloak không qua `ServiceClient` | Có |
| B4 | CI chạy test hoặc log tập trung | CI chạy lint, kiểm ranh giới và pytest; lần chạy `main` gần nhất đã kiểm đỏ; Newman không trong CI; không có log tập trung | Có (hẹp) |

## 6.4 Nhận xét theo tiêu chí

Nhận xét của nhóm, không phải điểm.

| Tiêu chí | Điểm mạnh | Điểm yếu |
|---|---|---|
| Phân tích nghiệp vụ | Bài toán thật, chín quy tắc có mã lỗi, biểu giá theo văn bản pháp lý | Thiếu đăng ký nhà và nhận số đo thật; nghiệp vụ chứng minh trên dữ liệu REFIT phát lại |
| Thiết kế kiến trúc | Ranh giới theo dữ liệu, kiểm bằng script; một cổng; sự kiện có outbox và inbox | Account là điểm hỏng chung; một bản mỗi service |
| API và OpenAPI | 58 route công khai đúng quy ước; thân lỗi thống nhất; OpenAPI khai 4xx cho bốn service | OpenAPI của text2sql chưa khai 4xx; lỗi của Envoy dùng thân khác |
| Độ tin cậy, có số liệu | Timeout, thử lại, breaker, bulkhead; saga có bù trừ; đo trước và sau | Lỗi LLM và text2sql sau khi luồng mở là 200 kèm lỗi; vài 503 của copilot chưa rõ nguyên nhân |
| Triển khai và kiểm thử | Một lệnh cho backend, 60 request Postman, 1276 test xanh ở lần chạy 04/12 | Text2sql cần lệnh thứ hai; CI đỏ ở lần chạy gần nhất đã kiểm; Newman ngoài CI |

## 6.5 Hạn chế

| Hạn chế | Hệ quả | Nơi ghi |
|---|---|---|
| Không có số đo thật | Chưa chứng minh được với công tơ thật | Mục 1.4 |
| Account là điểm hỏng chung của đường đăng nhập | Chết thì mọi route đăng nhập trả 503 | Mục 4.8 |
| Bản cũ của bảng account, copilot, notification còn trong `db` của energy | Dữ liệu trùng; cây Alembic của energy vẫn tạo chúng. Giữ làm đường lùi, dọn sau một tuần chạy ổn (cần chủ repo duyệt) | `docs/debt.md` |
| Một khóa `TEXT2SQL_SERVICE_KEY` cho hai việc (xác thực API, ký claim) | Lộ khóa thì giả được cả hai. Việc kéo bản đọc đã tách khóa riêng | Mục 2.5 |
| Giọng nói tạm dừng | Hai route trả 503 `voice_unavailable` | Mục 1.4 |
| Giới hạn tốc độ nằm trong bộ nhớ | Chạy nhiều bản thì mỗi bản đếm riêng | Mục 4.8 |
| Chưa đo lại SSE khi database dừng, chưa đo `DEAD` của hàng gửi | Hành vi chỉ được test phủ hoặc đo trước khi tách | Mục 5.6 |

## 6.6 Việc cần làm để đóng khoảng cách

| Việc | Đóng yêu cầu |
|---|---|
| Khai 4xx trong OpenAPI của text2sql | M3 |
| Một lệnh cho cả hệ thống: gộp compose của agent hoặc script gọi cả hai | M7 |
| Sửa CI về xanh, thêm Newman vào CI | B4 |
| Xóa bản cũ của bảng trong `db` | Hạn chế mục 6.5 |
| Tìm nguyên nhân 503 của copilot khi energy dừng; đo lại SSE | Độ tin cậy |
