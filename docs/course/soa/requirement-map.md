# Bản đồ yêu cầu SOA

Kiến trúc đích đáp ứng từng mục dưới đây: [target.md](../../architecture/target.md) mục 11.

Doc này đối chiếu đề bài lớn môn SOA (đề bài lớn, bản gốc không giữ trong repo) với code đang chạy của WattPrint. Nhóm có 3 người, nên đề đòi 3 service nghiệp vụ. Envoy ([thiết kế](../../architecture/target.md)) và RabbitMQ là phương án, chưa có trong code. Mỗi ô dưới đây ghi hiện trạng thật (đang chạy), kiểm ngày 2026-12-02. Kiến trúc ba service là **đề xuất**, chưa triển khai: xem [chương 8](report/08-kien-truc-muc-tieu.md) và mục "Đề xuất kiến trúc mục tiêu" cuối doc này.

Trạng thái: **Có** (đủ theo chữ của đề), **Một phần**, **Chưa**.

## Yêu cầu bắt buộc

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| M1 | Nêu bài toán, người dùng, ≥5 quy tắc nghiệp vụ | 9 quy tắc có mã lỗi riêng, liệt kê ở bảng "Quy tắc nghiệp vụ" bên dưới | Có | bảng dưới |
| M2 | ≥3 service nghiệp vụ (nhóm 3 người), mỗi service có mã nguồn và dữ liệu riêng, giải thích lý do chia | Chỉ có 2 khối tách hẳn mã và dữ liệu: backend (api, insight, nilm, replay) và agent text2sql. Bốn tiến trình của backend chung một repo, một ảnh Docker và một TimescaleDB. Keycloak là thành phần có sẵn, không phải service nghiệp vụ | Một phần | `docker-compose.yml:121` (`build: .` cho api), `docker-compose.yml:164,181` (insight, replay dùng lại cùng build), `docker-compose.yml:203-209` (nilm), `app/config.py:88` (agent qua URL) |
| M3 | Mỗi service ≥4 endpoint REST đúng quy ước, ≥1 endpoint trả 4xx theo quy tắc nghiệp vụ, mỗi service có tệp OpenAPI | API có 57 route (48 đường dẫn), agent có 97 route (71 đường dẫn), đếm từ `/openapi.json` đang chạy. 4xx theo quy tắc có thật trong code và đã chạy qua Postman (`home_read_only`, `guest_cannot_join`, `demo_forbidden`, `demo_home_not_found`). Hợp đồng OpenAPI chỉ khai 200, 201, 204, 422; không khai 4xx nghiệp vụ. Hai tệp OpenAPI đã xuất | Một phần | `app/common/exceptions.py:75`, `docs/course/soa/api/openapi-wattprint-api.json`, `docs/course/soa/api/openapi-wattprint-agent.json` |
| M4 | API Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách | Không có gateway. Trình duyệt gọi dashboard (Next.js), server của dashboard gọi thẳng FastAPI. Route handler Next.js chỉ chuyển tiếp chat Wappi | Chưa | `wattprint-nextjs:apps/dashboard/lib/http.ts:60` |
| M5 | Mọi lời gọi có timeout và quy tắc thử lại; phân biệt 4xx và 503/504; địa chỉ từ biến môi trường; mỗi service có `GET /health` | Timeout: có ở mọi lời gọi ra ngoài (bảng "Độ tin cậy"), và đã đo: Text2SQL treo cắt đúng ở 120 s (K2), Keycloak xóa tài khoản cắt ở 10 s (K4), JWKS mất tới 4 s khi Keycloak dừng (K3). Thử lại: không có vòng retry; chuyển provider LLM khác (chỉ một provider cấu hình), cooldown 60 s (K5 đo: với một provider, cooldown không bỏ qua lời gọi), backoff của nilm. 503: có (Keycloak: K3, K4). LLM từ chối khi luồng đã mở trả 200 kèm sự kiện `error` `copilot_unavailable`, không phải 503 (K5). Mất database trả 500 thân văn bản, không phải 503 (K6). 504: không bao giờ trả. Địa chỉ: có, từ biến môi trường. `/health`: chỉ API có, ở `/api/v1/health` (K6: trả 500 khi database mất); agent không có route health trong OpenAPI | Một phần | bảng "Độ tin cậy", `docs/course/soa/api/fault-results.md` |
| M6 | ≥1 luồng qua ≥2 service, có xử lý lỗi giữa chừng (hoàn tác ngược hoặc trạng thái chờ) | Tạo khách demo: api và Keycloak; lỗi sau khi tạo tài khoản thì xóa tài khoản vừa tạo. Xóa tài khoản: xóa dữ liệu trong DB trước, Keycloak sau; Keycloak lỗi thì trả 503 và gọi lại được. Chat Wappi qua agent text2sql: lỗi agent thành kết quả công cụ báo lỗi, không có hoàn tác (luồng chỉ đọc) | Có | `app/modules/auth/services/demo.py:255`, `app/modules/auth/services/account.py:22-73`, `app/modules/copilot/services/tools.py:809-850` |
| M7 | Dockerfile cho từng service, `docker compose up` chạy cả hệ thống | Backend: 8 service trong compose (db, keycloak-db, keycloak, mailpit, api, replay, insight, nilm), một Dockerfile dùng chung. Agent: compose riêng, chạy ở project khác. Cả hệ thống cần hai lệnh `compose up` | Một phần | `docker-compose.yml` (`docker compose config --services` in 8 tên), `Dockerfile`, `wattprint-agent:compose.yaml` |
| M8 | Postman ≥10 request (có lỗi nghiệp vụ); thử ≥2 tình huống lỗi, có số liệu trước và sau | Có bộ Postman 14 request (6 thành công, 1 lỗi xác thực, 5 lỗi nghiệp vụ, 2 lỗi đầu vào) với `pm.test` cho mã và `code`. newman: 14 request, 28 assertion, 0 thất bại. Đã đo sáu phép thử lỗi có số liệu trước, trong và sau: K1 agent dừng (chat vẫn 200), K2 agent treo (cắt ở 120 s), K3 Keycloak dừng, K4 Keycloak treo khi xóa tài khoản (503 sau 10,019 s, gọi lại 204), K5 LLM từ chối, K6 database dừng 50 s. Có pytest: 1073 ca được thu thập (đếm ngày 02/12/2026) | Có | `docs/course/soa/api/wattprint.postman_collection.json`, `docs/course/soa/api/newman-run.txt`, `docs/course/soa/api/fault-results.md`, `tests/test_members.py`, `tests/test_demo_api.py` |

## Điểm cộng

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| B1 | Hàng đợi (RabbitMQ), consumer idempotent, DLQ (+0,5) | Không có broker. Nạp số đo chống trùng bằng bảng tạm và khóa duy nhất, nhưng không có hàng đợi hay DLQ | Chưa | `app/modules/ops/services/ingest.py:47-60` |
| B2 | JWT kiểm ở gateway (+0,25) | Không có gateway. JWT kiểm ở FastAPI | Chưa | `app/modules/auth/dependencies.py:26` |
| B3 | Circuit breaker hoặc bulkhead (+0,25) | Có một cơ chế gần giống breaker cho LLM: provider lỗi cứng nghỉ 60 s, lần gọi sau bỏ qua nó. Trạng thái nằm trong từng tiến trình. Không có bulkhead | Một phần | `app/modules/copilot/services/llm.py:28,92-125`, `app/config.py:80` |
| B4 | CI chạy test tự động hoặc log tập trung (+0,25) | Repo web: CI chạy lint, typecheck, test, build. Repo backend: CI chỉ chạy ruff và kiểm ranh giới module, không chạy pytest. Không có log tập trung | Một phần | `wattprint-nextjs:.github/workflows/ci.yml:25`, `.github/workflows/ci.yml` |

## Quy tắc nghiệp vụ (M1)

| Quy tắc | Mã HTTP và mã lỗi khi từ chối | Nguồn |
|---|---|---|
| Mỗi người có một nhà (ràng buộc `uq_home_member_user_id`); nhập mã mời khi đã có nhà | 409 `already_has_home` | `alembic/versions/public/20261101_7a91e4d2b6c8_initial_home_module.py:159`, `app/modules/home/services/members.py:95` |
| Người xem (viewer) không ghi vào trạng thái chung của nhà | 403 `home_read_only` | `app/modules/home/dependencies.py:27` |
| Thành viên mức `daily` không xem được số liệu mịn hơn ngày | 403 `detail_restricted` | `app/modules/home/dependencies.py:37`, `app/modules/energy/routes/dashboard.py:64` |
| Chỉ chủ nhà sửa nhà, mời, xóa lịch sử; nhà demo không nhận thành viên và không xóa được lịch sử | 403 `home_owner_required`, 403 `demo_home_read_only` | `app/modules/home/services/home.py:41,96-99`, `app/modules/home/services/members.py:43,49` |
| Mã mời sống 7 ngày; thử sai tối đa 10 lần trong 15 phút; khách demo không vào nhà | 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` | `app/modules/home/services/members.py:31-32,60,67,81` |
| Chủ nhà còn thành viên khác thì không xóa được tài khoản | 409 `home_has_members` | `app/modules/auth/services/account.py:34-40` |
| Khách demo sống 24 giờ, tối đa 500 khách cùng lúc, 20 khách mỗi phút, 5 khách mỗi người truy cập | 503 `demo_full`, 429 `demo_rate_limited`, 403 `demo_forbidden` | `app/modules/auth/services/demo.py:44-47,65,233,247` |
| Tài khoản thật đã là thành viên thì không chuyển sang xem nhà demo | 409 `demo_not_for_members` | `app/modules/auth/services/demo.py:128` |
| Phải đồng ý trước khi gửi dữ liệu ra AI (chỉ khi bật `CONSENT_ENFORCED`, mặc định tắt) | 403 `consent_required` | `app/common/outbound.py:37,100-102`, `app/config.py:87`, `app/modules/copilot/routes/copilot.py:54` |

Có thêm 429 `copilot_rate_limited` cho chat (`app/modules/copilot/services/conversations.py:45`).

## Độ tin cậy (M5)

| Lời gọi | Timeout | Thử lại | Khi lỗi | Nguồn |
|---|---|---|---|---|
| LLM (OpenRouter) | 20 s, nối 5 s | Không lặp; chuyển provider kế tiếp nếu chưa trả chữ nào | 503 `copilot_unavailable` nếu chưa có khóa; khi luồng đã mở (K5, khóa sai): 200 và sự kiện `error` `copilot_unavailable` | `app/modules/copilot/services/llm.py:146`, `app/config.py:76` |
| Bộ lọc an toàn (guard) | 10 s, nối 5 s | Không | câu hỏi đi qua, ghi log | `app/modules/copilot/services/guard.py:45` |
| Agent text2sql | 120 s (đo K2: 120,016 s) | Không | kết quả công cụ `text2sql is unreachable` hoặc `text2sql answered N`; câu trả lời chat vẫn là 200 (đo K1, K2). Không map ra 503 hay 504 | `app/modules/copilot/services/tools.py:828,833,850` |
| Thời tiết (OpenWeather) | 5 s | Không | 503 `weather_unavailable` | `app/modules/energy/services/weather.py:25,102` |
| Keycloak (JWKS) | 5 s | Không | 503 `identity_provider_unavailable` | `app/modules/auth/services/token.py:9`, `app/modules/auth/dependencies.py:26` |
| Keycloak (khách demo, xóa tài khoản) | 10 s | Không | 503 `demo_unavailable`, 503 `account_delete_unavailable` | `app/modules/auth/services/demo.py:259`, `app/modules/auth/services/account.py:66-73` |
| Telegram | 5 s | Không | bỏ qua | `app/common/notify.py:30` |
| SMTP | 20 s | Lần chạy kế tiếp gửi lại thư chưa gửi | ghi log | `app/modules/insight/services/mail.py:29,254` |
| Worker nilm, mỗi nhà | n/a | Backoff 1 đến 10 phút | ghi log | `app/modules/nilm/worker.py:17,42` |

Mã lỗi nghiệp vụ và hạ tầng cùng một dạng thân `{"detail", "code"}` khi đi qua `AppError`. Ba lỗi do FastAPI sinh ra không theo dạng đó: 401 thiếu token (`{"detail":"Not authenticated"}`), 404 không có route (`{"detail":"Not Found"}`) và 422 kiểm tra đầu vào (mảng `detail`).

## Chỗ bảng ban đầu lệch với đề

| Ô | Bảng ban đầu | Theo chữ của đề |
|---|---|---|
| M2 | Một phần, "modular monolith cộng worker" | Đề đòi dữ liệu riêng cho từng service; backend dùng chung một DB. Giữ Một phần, nêu rõ giới hạn |
| M3 | Có | Đề đòi tệp OpenAPI cho mỗi service và 4xx có nghĩa; hợp đồng không khai 4xx nghiệp vụ. Đổi thành Một phần |
| M5 | Đường `GET /health` | Đường thật là `/api/v1/health`; chỉ API có |
| M7 | Có | Đề đòi một lệnh; agent chạy ở compose riêng. Đổi thành Một phần |
| B4 | Có (hẹp) | Đề đòi CI chạy test. Backend không chạy test; web có. Đổi thành Một phần |

## Đề xuất kiến trúc mục tiêu

Cột "Đang chạy" lấy từ các bảng trên. Cột "Đề xuất" là kế hoạch ở [chương 8](report/08-kien-truc-muc-tieu.md) (mục 8.9). Chưa bước nào được làm, nên không ô nào ở cột này được tính là đạt.

| # | Đang chạy | Đề xuất (bước, cỡ) |
|---|---|---|
| M2 | Một phần | Bước 10 (chuyển schema, M) và 11 (ba điểm vào, ba Dockerfile, M). Nền: bước 1, 2, 8, 9 |
| M3 | Một phần | Bước 12 (OpenAPI mỗi service khai 4xx, S) |
| M4 | Chưa | Bước 3 (`ext_authz`, M) và 4 (Envoy trước monolith, M) |
| M5 | Một phần | Bước 5 (`app/common/http.py`: timeout, thử lại, 503/504, `/health`, S) |
| M6 | Có | Bước 7 (saga xóa tài khoản có trạng thái chờ và hoàn tác, M) |
| M7 | Một phần | Bước 11 (compose một lệnh, gồm agent bằng `include:`, M) |
| B1 | Chưa | Bước 6 (RabbitMQ, outbox, consumer idempotent, DLQ, L) |
| B2 | Chưa | Bước 3 và 4 (`jwt_authn` ở Envoy) |
| B3 | Một phần | Bước 5 (breaker và bulkhead dùng chung, S) |
| B4 | Một phần | Bước 13 (job pytest với container TimescaleDB, M) |

## Kiểm lại

| Việc | Lệnh |
|---|---|
| Đếm route | `curl -s localhost:11093/openapi.json` (đếm method trong `paths`); agent cổng 11101 |
| Số service compose | `docker compose config --services` |
| Số ca pytest | `docker compose exec -T api pytest --collect-only -q --ignore=tests/test_nilm_heating_context.py --ignore=tests/test_nilm_heating_groups.py \| tail -3` |
