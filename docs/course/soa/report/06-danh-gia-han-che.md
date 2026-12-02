# Chương 6. Đánh giá và hạn chế

> **Chương cũ, chưa viết lại.** Cột đề xuất nói về bản ba service; thiết kế hiện hành: [target.md](../../../architecture/target.md).

Chương này đối chiếu từng yêu cầu của đề bài với hệ thống, ghi trạng thái **Có**, **Một phần** hoặc **Chưa**, kèm đường dẫn tệp và số dòng làm bằng chứng. Sau đó đánh giá chất lượng, liệt kê hạn chế và nêu việc cần làm để đóng từng khoảng cách. Trạng thái dựa trên chữ của đề bài, không dựa trên ý định của nhóm. Mọi trạng thái trong chương là của hệ thống **đang chạy**. Điều nhóm **đề xuất** làm thêm nằm ở chương 8 và không được tính vào bảng nào ở đây.

## 6.1 Tóm tắt

| Nhóm | Có | Một phần | Chưa |
|---|---|---|---|
| Yêu cầu bắt buộc (8) | 3 (#1, #6, #8) | 4 (#2, #3, #5, #7) | 1 (#4) |
| Điểm cộng (4) | 0 | 2 (circuit breaker, CI) | 2 (hàng đợi, JWT tại gateway) |

## 6.2 Yêu cầu bắt buộc

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| 1 | Nêu bài toán, người dùng, ít nhất 5 quy tắc nghiệp vụ | Chương 1. Chín nhóm quy tắc R1 đến R9, mỗi nhóm có mã lỗi riêng | Có | `app/modules/home/services/members.py:31-95`, `app/modules/home/dependencies.py:27,37`, `app/modules/auth/services/account.py:34-40`, `app/modules/auth/services/demo.py:44-47,128`, `app/common/outbound.py:37` |
| 2 | Ít nhất 3 service nghiệp vụ (nhóm 3 người), mỗi service có mã nguồn và dữ liệu riêng, giải thích lý do chia | Hai khối tách hẳn mã và dữ liệu: backend (api, insight, nilm, replay) và agent Text2SQL. Bốn tiến trình backend chung một repo, một Dockerfile và một TimescaleDB. Keycloak là hạ tầng có sẵn. Lý do chia ở mục 2.4 | Một phần | `docker-compose.yml:122,164,181,205-210` (ba tiến trình dùng chung `Dockerfile`, nilm thêm tham số), `app/config.py:11,88` (một `database_url`, agent qua URL) |
| 3 | Mỗi service ít nhất 4 endpoint REST đúng quy ước, ít nhất 1 endpoint trả 4xx có nghĩa, mỗi service có tệp OpenAPI | api 57 route, agent 97 route. 4xx nghiệp vụ có trong mã (mục 3.4). Hợp đồng chỉ khai 200, 201, 204, 422. Có hai tệp OpenAPI xuất ở `docs/course/soa/api/` | Một phần | `app/common/exceptions.py:69-76`, `GET /openapi.json`, `docs/course/soa/api/openapi-wattprint-*.json` |
| 4 | API Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách, không chứa luật nghiệp vụ | Không có gateway. Server của dashboard gọi thẳng FastAPI. Envoy là phương án đề xuất (chương 7) | Chưa | `docker-compose.yml` không có service gateway, `docker-compose.yml:147` (api mở cổng 11093 trực tiếp), `wattprint-nextjs/apps/dashboard/lib/http.ts:60` |
| 5 | Mọi lời gọi có timeout và quy tắc thử lại. Phân biệt 4xx và 503/504. Địa chỉ từ biến môi trường. Mỗi service có `GET /health` | Timeout: có ở mọi lời gọi ra ngoài của api (mục 4.2), thiếu ở web. Thử lại: không có vòng thử lại. 503: có. 504: không bao giờ trả. Địa chỉ: có, từ biến môi trường. Health: api có ở `/api/v1/health`, agent không có | Một phần | `app/modules/copilot/services/llm.py:146`, `tools.py:828`, `weather.py:25`, `token.py:9`, `demo.py:241`, `app/config.py:88`, `app/routers/health.py:9` |
| 6 | Ít nhất một luồng qua ít nhất 2 service, có xử lý lỗi giữa chừng (hoàn tác theo thứ tự ngược, hoặc trạng thái PENDING) | Tạo khách demo: api và Keycloak, lỗi sau khi tạo user thì xóa user vừa tạo. Xóa tài khoản: dữ liệu trước, Keycloak sau, Keycloak lỗi thì 503 và gọi lại được. Chat Wappi qua Text2SQL: lỗi thành kết quả công cụ | Có | `app/modules/auth/services/demo.py:228-260` (hoàn tác ở dòng 255), `app/modules/auth/services/account.py:22-73`, `app/modules/copilot/services/tools.py:809-850` |
| 7 | Dockerfile cho từng service và `docker-compose.yml`, chạy cả hệ thống bằng một lệnh | Backend: 8 service, một Dockerfile dùng chung. Agent: compose riêng, Dockerfile riêng. Cần hai lệnh `compose up` | Một phần | `docker-compose.yml`, `Dockerfile`, `wattprint-agent/compose.yaml`, `wattprint-agent/backend/Dockerfile` |
| 8 | Postman ít nhất 10 request (có lỗi nghiệp vụ). Thử ít nhất 2 tình huống lỗi, có số liệu trước và sau | Có bộ Postman 14 request (thành công, lỗi xác thực, lỗi nghiệp vụ, lỗi đầu vào), chạy bằng newman: 14 request, 28 assertion, 0 thất bại. Đã đo sáu phép thử tắt hoặc làm chậm dịch vụ kèm số liệu trước, trong và sau (mục 5.6). pytest có 1073 ca (đếm ngày 02/12/2026), gồm các ca cho từng mã lỗi nghiệp vụ | Có | `tests/test_members.py`, `tests/test_delete_account.py`, `tests/test_demo_api.py`. Bộ Postman: `docs/course/soa/api/wattprint.postman_collection.json`. Số liệu: `docs/course/soa/api/newman-run.txt`, `docs/course/soa/api/fault-results.md` (K1: chat 200 khi agent dừng; K4: 503 sau 10,019 giây, gọi lại 204) |

Về yêu cầu 6: đề bài nhắc "trạng thái PENDING khi không biết kết quả". Hệ thống không có cột trạng thái này. Luồng xóa tài khoản có trạng thái chờ ngầm (mục 4.6, trạng thái S3). Nhóm xếp luồng này vào "Có" vì luồng tạo khách demo có hoàn tác theo thứ tự ngược đúng chữ của đề.

Về yêu cầu 2: đây là khoảng cách lớn nhất về thiết kế. Khoảng cách này do lựa chọn có chủ đích (mục 2.4), nhưng đề bài ghi rõ "dữ liệu riêng", nên nhóm không tự xếp là đạt.

## 6.3 Điểm cộng

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| B1 | Hàng đợi thông điệp cho một luồng phụ, consumer idempotent, DLQ (+0,5) | Không có broker. Nạp số đo chống trùng bằng bảng tạm và khóa duy nhất, nhưng không có hàng đợi hay DLQ | Chưa | `app/modules/ops/services/ingest.py:47-60` |
| B2 | JWT kiểm ở gateway (+0,25) | Không có gateway. JWT kiểm ở FastAPI | Chưa | `app/modules/auth/dependencies.py:26` |
| B3 | Circuit breaker hoặc bulkhead (+0,25) | Provider LLM lỗi cứng nghỉ 60 giây, các lần gọi sau bỏ qua nó. Trạng thái nằm trong từng tiến trình, không có trạng thái nửa mở. Không có bulkhead | Một phần | `app/modules/copilot/services/llm.py:28,70,92-125`, `app/config.py:80` |
| B4 | CI chạy test tự động hoặc log, giám sát tập trung (+0,25) | Repo web: CI chạy lint, kiểm kiểu, test, build. Repo backend: CI chỉ chạy ruff và kiểm ranh giới mô-đun, không chạy pytest. Không có log tập trung | Một phần | `wattprint-nextjs/.github/workflows/ci.yml:25`, `.github/workflows/ci.yml:16-20` |

## 6.4 Đánh giá theo tiêu chí của đề

Đề bài chấm báo cáo theo năm tiêu chí. Bảng dưới là nhận xét của nhóm, không phải điểm.

| Tiêu chí | Điểm mạnh | Điểm yếu |
|---|---|---|
| Phân tích nghiệp vụ và yêu cầu | Bài toán thật, chín quy tắc có mã lỗi, nguồn pháp lý của biểu giá | Thiếu luồng đăng ký nhà và nhận số đo thật. Nghiệp vụ được chứng minh trên dữ liệu REFIT phát lại |
| Thiết kế kiến trúc | Lý do chia dựa trên nhịp chạy và rủi ro. Ranh giới mô-đun kiểm bằng script. Mọi lời gọi ra ngoài đi qua một điểm | Một database chung. Chưa có gateway. Chỉ hai khối tách hẳn |
| Thiết kế API và OpenAPI | 57 route đúng quy ước. Dạng lỗi nhất quán. 43 mã lỗi có tên | Hợp đồng OpenAPI chưa khai 4xx nghiệp vụ |
| Độ tin cậy và xử lý lỗi, có số liệu | Timeout ở mọi lời gọi ra ngoài. Hoàn tác theo thứ tự ngược. Thứ tự xóa tài khoản có lý do. Ghi dữ liệu idempotent | Không có vòng thử lại, không có 504. Mất database trả 500 thân văn bản, SSE đóng im lặng, LLM từ chối vẫn trả 200 kèm sự kiện `error` (mục 4.10 điểm 9 đến 12) |
| Triển khai và kiểm thử | 1073 ca pytest, một Dockerfile, compose có thứ tự khởi động, CI kiểm tĩnh | Cần hai lệnh để chạy. Có bộ Postman 14 request nhưng chưa nằm trong CI. CI không chạy pytest |

## 6.5 Hạn chế

Bảng xếp theo mức ảnh hưởng tới yêu cầu của đề bài, rồi tới rủi ro vận hành.

| # | Hạn chế | Ảnh hưởng | Bằng chứng |
|---|---|---|---|
| L1 | Không có API gateway | Yêu cầu #4 và điểm cộng B2 chưa đạt. Mỗi client tự gọi api | Mục 6.2 |
| L2 | api, insight, nilm dùng chung một database | Yêu cầu #2. Thay đổi schema ảnh hưởng nhiều tiến trình | `app/config.py:11`, `docker-compose.yml` (cùng `DATABASE_URL`) |
| L3 | Không có vòng thử lại, không trả 504 | Yêu cầu #5 | Mục 4.3 |
| L4 | Postman, tệp OpenAPI và số đo phép thử lỗi đã có ở `docs/course/soa/api/` nhưng chưa chạy trong CI. Hợp đồng OpenAPI chưa khai 4xx nghiệp vụ | Yêu cầu #3 | Chương 3 và 5 |
| L5 | Không có hàng đợi thông điệp | Điểm cộng B1 | `app/modules/ops/services/ingest.py` |
| L6 | Không tạo được nhà, không gắn công tơ, không nhận số đo thật | Nghiệp vụ chỉ chạy được trên nhà demo | `/openapi.json`, mục 1.4 |
| L7 | Khóa dịch vụ Text2SQL rỗng theo mặc định ở cả hai phía. Agent bỏ kiểm khi khóa rỗng | Bất kỳ ai tới được cổng 11101 gọi chat Text2SQL | `app/config.py:90`, `wattprint-agent/backend/modules/text2sql/routes/router_chat.py:20-28` |
| L8 | Phần lớn route quản trị của agent không có xác thực | Theo audit: khoảng 90 route, gồm sửa kết nối cơ sở dữ liệu mà Wappi dùng | audit backend mục 3.2, chưa kiểm lại |
| L9 | Cờ `CONSENT_ENFORCED` và `RETENTION_TIERS` mặc định tắt | Bản triển khai mới gửi dữ liệu cho nhà cung cấp mô hình mà chưa hỏi đồng ý, trừ khi `.env` bật cờ | `app/config.py:87,44`, `docker-compose.yml:12-13` |
| L10 | api và worker kết nối bằng tài khoản `POSTGRES_USER` của database, không dùng các role ít quyền đã tạo | Role ít quyền tồn tại nhưng chưa bảo vệ gì ở thời gian chạy (theo audit) | `docker-compose.yml:126,168,184,212` (`DATABASE_URL` dùng `POSTGRES_USER`) |
| L11 | Compose của backend chạy api với `--reload` và gắn mã nguồn | Đây là cấu hình phát triển, chưa tách cấu hình sản xuất | `docker-compose.yml:159` |
| L12 | Hạn mức tạo khách, hạn mức mã mời và trạng thái nghỉ 60 giây tính theo từng tiến trình | Chạy nhiều tiến trình api thì hạn mức nhân lên | `demo.py:42-43`, `members.py:33` (ghi `shortcut:`) |
| L13 | Web không đặt timeout khi gọi api | Yêu cầu treo khi api treo | `wattprint-nextjs/apps/dashboard/lib/http.ts` |
| L14 | Backend CI không chạy pytest | Lỗi chức năng chỉ lộ khi chạy tay | `.github/workflows/ci.yml` |
| L15 | Ứng dụng di động mới có đăng nhập và hồ sơ. Ba tab dữ liệu là dữ liệu giả | Chỉ web dùng đủ chức năng | audit clients |

Các mục L7 đến L10 và L15 trích từ audit ngày 02/12/2026. Nhóm đã kiểm lại L7 (mã và cấu hình), L9 và L10 (cấu hình compose và `config.py`), L11. L8 và L15 chưa kiểm lại trong báo cáo này.

## 6.6 Việc cần làm để đóng khoảng cách

| Khoảng cách | Việc cần làm | Đóng yêu cầu |
|---|---|---|
| Gateway | Thêm service `envoy` vào compose theo chương 7, đổi cổng công khai, kiểm JWT bằng `jwt_authn`. Đề xuất: bước 3 và 4 ở mục 8.9 | #4, B2 |
| Tệp OpenAPI | Đã xuất vào `docs/course/soa/api/`. Còn lại: bổ sung `responses` cho `AppError`, commit | #3 |
| Postman | Đã dựng và chạy (14/14). Còn lại: commit, đưa vào CI nếu cần | #8 |
| Phép thử lỗi | Đã chạy K1 đến K6. Còn lại: đăng ký kết nối Text2SQL để K1 đo một câu `query_data` thành công, sửa các điểm yếu 9 đến 12 ở mục 4.10 | #8 |
| Thử lại, 504 | Thêm bộ thử lại cho lời gọi đọc, bắt timeout riêng đổi thành 504. Đề xuất: bước 5 ở mục 8.9 (cũng thêm breaker và bulkhead cho B3) | #5, B3 |
| Health của agent | Thêm `GET /health` ở agent | #5 |
| Một lệnh | Đưa service agent vào compose backend bằng `include:`. Đề xuất: bước 11 ở mục 8.9 | #7 |
| Dữ liệu riêng | Cắt database theo mô-đun, bỏ phép nối chéo giữa insight và api, đổi thành gọi qua `api.py`. Đề xuất: ba service với ba schema và ba role, bước 10 và 11 ở mục 8.9 | #2 |
| Hàng đợi | Thêm broker cho luồng phụ (thư cảnh báo là ứng viên: đã có thử lại ở lượt chạy sau). Đề xuất: RabbitMQ cho sự kiện thành viên và saga xóa tài khoản, bước 6 và 7 ở mục 8.9 | B1, M6 |
| CI chạy pytest | Thêm job có service container TimescaleDB. Đề xuất: bước 13 ở mục 8.9 | B4 |

Thứ tự nhóm đề nghị: commit tệp OpenAPI, Postman và kết quả phép thử lỗi trước (không đổi mã), rồi gateway, rồi một lệnh, rồi thử lại và 504. Hàng đợi và tách dữ liệu là các thay đổi lớn, chỉ làm nếu thời gian cho phép. Chương 8 là kế hoạch cho các thay đổi lớn đó; cho tới khi bước nào chạy và có số liệu, khoảng cách tương ứng ở bảng 6.2 và 6.3 vẫn giữ nguyên.
