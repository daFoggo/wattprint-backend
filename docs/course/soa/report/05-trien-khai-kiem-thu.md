# Chương 5. Triển khai và kiểm thử

Chương này mô tả cách đóng gói và chạy hệ thống, bộ kiểm thử tự động đang có, bộ Postman và giao thức cùng kết quả đo sáu kịch bản lỗi. Bộ Postman và sáu phép đo đã chạy ngày 02/12/2026 trên stack đang chạy. Số liệu thô nằm ở `docs/course/soa/api/fault-results.md` và `docs/course/soa/api/newman-run.txt`. Không có con số nào được ước lượng. Thời điểm trong bảng là giờ UTC.

## 5.1 Đóng gói bằng container

![Compose project wattprint chạy api, Keycloak, TimescaleDB và ba worker. Compose project wattprint-agent chạy Text2SQL với Postgres và Qdrant. Dashboard chạy ngoài compose](figures/deployment.svg)

*Hình 5.1. Triển khai: hai compose project và dịch vụ ngoài.*

Backend có một `Dockerfile` và một `docker-compose.yml`. Agent Text2SQL có `compose.yaml` riêng.

| Hạng mục | Nội dung | Nguồn |
|---|---|---|
| Ảnh nền | `python:3.14-slim`, `uv 0.13.7` cài phụ thuộc theo `uv.lock` | `Dockerfile` |
| Ảnh api, replay, insight | Cùng `Dockerfile`, tham số `WITH_NILM=0` (mặc định), không có torch | `Dockerfile` |
| Ảnh nilm | Cùng `Dockerfile`, `WITH_NILM=1` thêm torch CPU từ chỉ mục PyTorch, gắn nhãn `wattprint-nilm` | `docker-compose.yml:203-211` |
| Lệnh khởi động api | `alembic upgrade head && exec uvicorn app.main:app`. Bản compose dùng thêm `--reload` và gắn mã nguồn vào container | `docker-compose.yml:159` |
| Mạng | Mạng mặc định của project, mạng con `10.254.93.0/24` (đặt qua `COMPOSE_SUBNET`) | `docker-compose.yml`, cuối tệp |
| Volume | `wattprint_pg18data`, `wattprint_keycloak_pg18data` | `docker-compose.yml`, cuối tệp |
| Ghi đè cho Windows | `docker-compose.override.yml` bỏ cổng `172.17.0.1` của db vì Docker Desktop không gắn được địa chỉ đó | `docker-compose.override.yml` |

Các service của compose backend (đầu ra của `docker compose config --services`, 8 tên):

| Service | Ảnh | Cổng máy chủ | Phụ thuộc | Healthcheck |
|---|---|---|---|---|
| db | `timescale/timescaledb:2.31.0-pg18` | 127.0.0.1:11096 | | `pg_isready` |
| keycloak-db | `postgres:18-alpine` | không mở | | `pg_isready` |
| keycloak | `quay.io/keycloak/keycloak:26.2` | 127.0.0.1:11095 | keycloak-db (healthy) | không |
| mailpit | `axllent/mailpit:v1.27.4` | 127.0.0.1:11099 | | không |
| api | xây từ `Dockerfile` | 127.0.0.1:11093 | db (healthy), keycloak (started) | không |
| replay | xây từ `Dockerfile` | không mở | db (healthy) | không |
| insight | xây từ `Dockerfile` | không mở | db (healthy), api (started) | không |
| nilm | `wattprint-nilm` | không mở | db (healthy), api (started) | không |

Các service của compose agent (từ `wattprint-agent/compose.yaml` và `docker ps`): `postgres:17-alpine`, `qdrant/qdrant:v1.20.1`, `backend` (cổng 127.0.0.1:11101, cộng một cổng phụ 11104 cho các compose project khác), `frontend` (127.0.0.1:11100), `ingestion-worker`. Hồ sơ `simulation` thêm kho dữ liệu và Airflow mô phỏng, không dùng cho WattPrint.

Thời điểm kiểm: ngày 02/12/2026 cả 13 container (8 của backend, 5 của agent) đang chạy, và các container có healthcheck báo `healthy` (`docker ps`).

## 5.2 Chạy cả hệ thống

Đề bài yêu cầu chạy cả hệ thống bằng một lệnh `docker compose up`. Hệ thống hiện cần **hai** lệnh, vì agent Text2SQL là một compose project riêng ở repo riêng.

| Bước | Lệnh | Kết quả mong đợi |
|---|---|---|
| 1 | Sao chép `.env.example` thành `.env` trong repo backend và điền các biến bắt buộc | Compose không còn báo thiếu biến |
| 2 | `docker compose up -d` trong `wattprint-fastapi` | 8 container chạy. api chạy `alembic upgrade head` rồi mở cổng 11093 |
| 3 | `docker compose up -d` trong `wattprint-agent` | 5 container chạy, backend ở cổng 11101 |
| 4 | Đăng ký kết nối cơ sở dữ liệu WattPrint trong giao diện agent, đặt `TEXT2SQL_CONNECTION_ID` | Công cụ `query_data` của Wappi hoạt động |
| 5 | Chạy `scripts/seed_demo_homes.py` theo `scripts/README.md` | Có ba nhà demo. `GET /api/v1/demo/homes` trả danh sách |
| 6 | Kiểm tra: `curl localhost:11093/api/v1/health` | `{"status":"ok"}` |

Các biến bắt buộc, do compose dùng cú pháp `${VAR:?}` để từ chối khởi động khi thiếu (`docker-compose.yml`): `KEYCLOAK_DB_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD`, `WATTPRINT_ADMIN_PASSWORD`, `WATTPRINT_WEB_CLIENT_SECRET`, `DEMO_ADMIN_CLIENT_SECRET`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`. Ngoài ra cần `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` và `CORS_ORIGINS`. Khóa `OPENROUTER_API_KEY` để trống thì Wappi trả 503 `copilot_unavailable`.

Khoảng cách với yêu cầu: lệnh ở bước 3 và việc đăng ký kết nối ở bước 4 là thủ công. Có thể gộp bằng cách thêm agent vào compose backend qua `include:` hoặc đưa các service agent vào cùng tệp. Tác vụ này chưa làm. Mục 6.2 ghi trạng thái "Một phần".

Dashboard Next.js chạy ngoài compose của backend, từ repo `wattprint-nextjs`. Báo cáo này không kiểm dashboard bằng trình duyệt.

## 5.3 Tích hợp liên tục

| Repo | Pipeline | Chạy gì | Không chạy gì |
|---|---|---|---|
| wattprint-fastapi | `.github/workflows/ci.yml`, khi push lên `main` hoặc mở pull request | `ruff check`, `ruff format --check`, `scripts/check_boundaries.py` | pytest. Ghi chú trong tệp: bộ kiểm thử cần TimescaleDB, pgvector và các role của `tests/conftest.py`, nên chạy trong container api cho tới khi có job service container |
| wattprint-nextjs | `.github/workflows/ci.yml` | lint, kiểm kiểu, test, build (theo audit clients) | |

Bộ kiểm thử pytest của backend là cổng chạy tay trước khi báo xong việc, theo `AGENTS.md`. Đề bài tính điểm cộng cho "CI chạy test tự động". Web đạt, backend chưa: CI backend chỉ chạy kiểm tĩnh.

## 5.4 Kiểm thử tự động đang có

| Repo | Công cụ | Số lượng | Cách đếm |
|---|---|---|---|
| wattprint-fastapi | pytest | 1073 ca được thu thập, 20 ca bị loại (1093 tổng) | `docker exec wattprint-api pytest --collect-only -q --ignore=tests/test_nilm_heating_context.py --ignore=tests/test_nilm_heating_groups.py` ngày 02/12/2026 |
| wattprint-fastapi | Lần chạy đầy đủ gần nhất | 1070 passed, 4 skipped, 20 deselected, 625 giây | Chạy ngày 02/12/2026 và ghi trong `AGENTS.md` |
| wattprint-agent | pytest | 374 ca | Theo audit backend, chưa đếm lại |
| wattprint-nextjs | vitest, Playwright | 56 tệp vitest, 2 spec Playwright | Theo audit clients, chưa đếm lại |

Bộ pytest của backend dùng cơ sở dữ liệu `<db>_test`, không bao giờ dùng dữ liệu phát triển. Hai module kiểm thử bị bỏ qua vì cần `sklearn` mà ảnh api không có.

Các tệp kiểm thử gắn với quy tắc nghiệp vụ và độ tin cậy.

| Chủ đề | Tệp kiểm thử |
|---|---|
| R1, R5 (mã mời, một nhà một người) | `tests/test_members.py` |
| R2, R3 (người xem chỉ đọc, mức chi tiết) | `tests/test_permissions.py`, `tests/test_home_api.py` |
| R4 (nhà demo không xóa lịch sử) | `tests/test_erase_history.py` |
| R6 (xóa tài khoản) | `tests/test_delete_account.py` |
| R7, R8 (khách demo, xem nhà demo) | `tests/test_demo_api.py` |
| R9 (đồng ý, nhật ký gửi ra ngoài) | `tests/test_consent.py`, `tests/test_outbound.py` |
| Lỗi của dịch vụ ngoài | `tests/test_copilot_llm.py`, `tests/test_weather_api.py`, `tests/notification/test_sending.py` |
| Chat Wappi và công cụ | `tests/test_copilot_api.py`, `tests/test_copilot_tools.py`, `tests/test_wappi_scenarios.py` |
| Số đo, ghi trùng, tổng hợp | `tests/db/`, `tests/test_energy_api.py`, `tests/test_replay_refit.py` |
| Hóa đơn, dự báo | `tests/test_billing_api.py`, `tests/test_forecast.py` |

Ý nghĩa: các ca này chạy trên một cơ sở dữ liệu thật với dịch vụ ngoài được thay bằng đối tượng giả (`_transport`, `MockTransport` trong `demo.py` và `notify.py`). Chúng chứng minh nhánh lỗi của mã, không chứng minh hành vi của dịch vụ thật khi bị tắt. Phép thử ở mục 5.6 bổ sung phần đó.

## 5.5 Bộ Postman

Bộ Postman nằm ở `docs/course/soa/api/wattprint.postman_collection.json`, kèm môi trường `wattprint.postman_environment.json`. Đề bài yêu cầu ít nhất 10 request gồm thành công và lỗi nghiệp vụ. Bộ có đúng 14 request dưới đây, dựng từ các endpoint thật ở chương 3. Cột "Kết quả thực" là mã và `code` nhận được khi chạy bằng newman.

| # | Request | Điều kiện | Kết quả thực | Loại |
|---|---|---|---|---|
| 1 | `GET /api/v1/health` | Không token | 200 `{"status":"ok"}` | Thành công |
| 2 | `GET /api/v1/demo/homes` | Không token | 200, 3 nhà | Thành công |
| 3 | `GET /api/v1/homes/provinces` | Không token | 200, danh sách tỉnh | Thành công |
| 4 | `POST /api/v1/demo/homes/2/guest` | `X-Demo-Secret` đúng, `X-Demo-Visitor` | 200 với `access_token` (lưu vào biến `guestToken`) | Thành công |
| 5 | `GET /api/v1/homes/current` | Token của khách ở bước 4 | 200, `role` là `viewer`, tên "REFIT House 2" | Thành công |
| 6 | `GET /api/v1/energy/overview` | Token khách | 200, có `live` và `today` | Thành công |
| 7 | `GET /api/v1/users/me` | Không token | 401 | Lỗi xác thực |
| 8 | `POST /api/v1/demo/homes/2/guest` | `X-Demo-Secret` sai | 403 `demo_forbidden` | Lỗi nghiệp vụ R7 |
| 9 | `PATCH /api/v1/homes/current` | Token khách (vai trò `viewer`) | 403 `home_read_only` (kiểm nhà demo trước kiểm vai trò) | Lỗi nghiệp vụ R2, R4 |
| 10 | `POST /api/v1/homes/invites/accept` | Token khách, mã sai | 403 `guest_cannot_join` (kiểm khách trước kiểm mã) | Lỗi nghiệp vụ R5 |
| 11 | `DELETE /api/v1/homes/current/history` | Token khách trên nhà demo | 403 `home_read_only` (không phải `demo_home_read_only`) | Lỗi nghiệp vụ R4 |
| 12 | `POST /api/v1/demo/homes/999/guest` | `X-Demo-Secret` đúng | 404 `demo_home_not_found` | Lỗi nghiệp vụ |
| 13 | `GET /api/v1/energy/series` | Thiếu `since` (và `until`) | 422, `detail` liệt kê `since` | Lỗi đầu vào |
| 14 | `POST /api/v1/copilot/chat` | Token khách, thân rỗng `{}` | 422, `detail` liệt kê `question` | Lỗi đầu vào |

Cách chạy: `npx --yes newman run wattprint.postman_collection.json -e wattprint.postman_environment.json --env-var demoSecret=<WATTPRINT_WEB_CLIENT_SECRET>`. Bí mật khách demo là `WATTPRINT_WEB_CLIENT_SECRET` (tiêu đề `X-Demo-Secret`, `app/modules/auth/services/demo.py:228-240`). Tệp môi trường để trống giá trị đó. Token lấy bằng chính request 4 (luồng khách demo, một tài khoản Keycloak sống 24 giờ), nên không cần tài khoản thật. Mỗi request có `pm.test` kiểm mã trạng thái và, với lỗi nghiệp vụ, kiểm `code`.

Kết quả lần chạy (`docs/course/soa/api/newman-run.txt`): 14 request, 14 kiểm thử script, 28 assertion, 0 thất bại, thời gian chạy 1530 ms, thời gian phản hồi trung bình 26 ms (nhỏ nhất 3 ms, lớn nhất 196 ms, ở request 4 vì phải tạo tài khoản Keycloak).

Chỗ kết quả thực khác kế hoạch (đã sửa trong bảng trên):

| Dòng | Kế hoạch | Thực tế | Lý do |
|---|---|---|---|
| 9 | `home_read_only` hoặc `home_owner_required` | `home_read_only` | Kiểm nhà demo chỉ đọc đi trước kiểm vai trò chủ nhà |
| 10 | `invite_invalid` (404) hoặc `guest_cannot_join` (403) | 403 `guest_cannot_join` | Kiểm tài khoản khách đi trước kiểm mã mời |
| 11 | 403, mục 3.4 ghi `demo_home_read_only` | 403 `home_read_only` | Cùng thông báo "This demo home is read-only" |
| 13 | 422 thiếu `since` | 422 thiếu cả `since` và `until` | Cả hai tham số đều bắt buộc |

Các dòng 1 đến 8, 12 và 14 khớp kế hoạch. Dòng 8 gọi với khóa nhà `2` và bí mật sai, nhận 403 `demo_forbidden`, vì kiểm bí mật diễn ra trước kiểm khóa nhà.

## 5.6 Thử nghiệm lỗi: giao thức

Đề bài yêu cầu thử và ghi lại ít nhất hai tình huống lỗi (tắt hoặc làm chậm một dịch vụ) kèm số liệu trước và sau xử lý. Phần này đặt giao thức cho sáu kịch bản và ghi kết quả đo. Giao thức được cố định trước khi đo. Cả sáu kịch bản đã chạy ngày 02/12/2026 (K5 trên một api riêng, K6 trên stack đang dùng, ngừng 50 giây).

Quy ước chung:

| Hạng mục | Quy ước |
|---|---|
| Môi trường | Stack đang chạy trên máy nhóm. Kịch bản có ghi dữ liệu (K4) chạy trên tài khoản dùng một lần |
| Công cụ đo | `curl -w '%{http_code} %{time_total}\n'` cho mỗi lần gọi. Kết quả nguyên văn nằm ở `docs/course/soa/api/fault-results.md` |
| Số lần đo | Giao thức: 10 lần mỗi trạng thái, cách nhau 5 giây. Thực tế: 20 mẫu mỗi trạng thái cho route nhẹ (cách nhau 0,5 đến 1 giây), 5 mẫu cho chat (mỗi lượt gọi LLM thật mất 7 đến 13 giây), 2 mẫu mỗi route trong K6 (mỗi lần gọi thất bại sau 3,9 giây). Ghi giá trị nhỏ nhất, trung vị, lớn nhất, và mọi mã trạng thái khác nhau |
| Dừng dịch vụ | `docker stop <tên>` để mô phỏng "dừng hẳn". `docker pause <tên>` để mô phỏng "chậm vô hạn": kết nối được chấp nhận nhưng không có phản hồi |
| Hồi phục | `docker start` hoặc `docker unpause`, rồi đo lại 10 lần. Ghi thời gian từ lúc hồi phục đến lần gọi thành công đầu tiên |
| Ghi nhận thêm | `docker logs --since <thời điểm> <tên>` của api cho mỗi kịch bản, để thấy dòng cảnh báo |

### K1. Tắt agent Text2SQL

| Mục | Nội dung |
|---|---|
| Giả thuyết | Chat Wappi vẫn trả 200. Công cụ `query_data` trả lỗi, các công cụ khác vẫn hoạt động. Phần còn lại của hệ thống không ảnh hưởng |
| Dừng | `docker stop ai-agent-superset-standalone-backend-1` |
| Gọi | `POST /api/v1/copilot/chat` với câu hỏi cần `query_data` (ví dụ "Tuần trước ngày nào dùng nhiều điện nhất?"), token của khách demo. Cùng lúc gọi `GET /api/v1/energy/overview` để đối chứng |
| Ghi | Mã HTTP, tổng thời gian đến sự kiện `done`, nội dung kết quả công cụ (`text2sql is unreachable`), câu trả lời có xin lỗi không, thời gian của `energy/overview` |
| Điều kiện nền | Agent chạy nhưng chưa có kết nối cơ sở dữ liệu nào được đăng ký (`GET /api/v1/database-connections` trả `[]`, `POST .../chat/stream` trả 404 `Không tìm thấy connection.`). Bước 4 của mục 5.2 chưa làm trên máy đo, nên `query_data` đã lỗi (`ok=false`) cả ở trạng thái trước. Phép thử đo đúng phần thay đổi khi agent dừng, không đo một câu trả lời `query_data` thành công |
| Số liệu trước | Chat 5 lượt: mã 200×5, 7.03 / 7.10 / 10.81 giây (min / trung vị / max). `query_data` lỗi sau 28 đến 39 ms. `energy/overview` 20 mẫu: 200×20, 0.015 / 0.019 / 0.802 giây |
| Số liệu trong lỗi | Chat 5 lượt: mã 200×5, 7.55 / 10.29 / 12.80 giây, mọi lượt kết thúc bằng `done`. `query_data` `ok=false` sau 14 đến 19 ms. Mô hình giải thích, ví dụ: "Hiện chưa truy vấn được dữ liệu vì dịch vụ SQL không phản hồi. Bạn có thể thử lại sau hoặc xem mục sử dụng theo giờ trong ứng dụng.". `energy/overview` 20 mẫu: 200×20, 0.019 / 0.021 / 0.049 giây. Log api không có cảnh báo. Nội dung `text2sql is unreachable` không đọc được từ ngoài vì kết quả công cụ không lưu trong database. Giả thuyết đúng về mã 200 và cách ly lỗi; chuỗi kết quả công cụ chưa xác nhận |
| Số liệu sau | Dừng 20:57:11 đến 20:58:28 UTC (77 giây). Từ `docker start` đến `healthy`: 11.6 giây. Chat 5 lượt: mã 200×5, 6.95 / 8.06 / 10.04 giây, `query_data` lại `ok=false` sau 31 đến 282 ms (lỗi 404 nền). `energy/overview`: 200×20, 0.017 / 0.019 / 0.036 giây |

### K2. Làm treo agent Text2SQL

| Mục | Nội dung |
|---|---|
| Giả thuyết | Một lượt công cụ chờ khoảng 120 giây rồi trả lỗi `text2sql is unreachable`. Các request khác của api không bị chặn |
| Làm chậm | `docker pause ai-agent-superset-standalone-backend-1` |
| Gọi | Như K1. Trong lúc chờ, gọi `GET /api/v1/energy/overview` mỗi 5 giây |
| Ghi | Thời gian đến sự kiện `done` hoặc `error`, độ trễ của `energy/overview` trong lúc chờ, số kết nối còn mở |
| Số liệu | Lượt chat 200, tổng 127.1 giây đến `done`. `query_data` ghi `ok=false`, `duration_ms` 120016, tức timeout 120 giây hoạt động đúng, cộng khoảng 7 giây của hai lượt LLM. `energy/overview` trong lúc chờ: 21 mẫu mỗi 5 giây, mã 200×21, 0.016 / 0.019 / 0.038 giây, không bị chặn. Mô hình trả: "Hiện tôi chưa truy vấn được dữ liệu vì công cụ SQL đang lỗi. Bạn có thể thử lại sau trong ứng dụng.". Sau `unpause`, agent trả 200 ở `/openapi.json`; Docker báo `unhealthy` ngay lúc đó (healthcheck lỡ trong lúc pause) và `healthy` ít giây sau. Số kết nối còn mở chưa đo |

### K3. Tắt Keycloak

| Mục | Nội dung |
|---|---|
| Giả thuyết | Token đã kiểm gần đây vẫn được chấp nhận nếu khóa còn trong bộ nhớ đệm. Tạo khách demo trả 503 `demo_unavailable` |
| Dừng | `docker stop wattprint-keycloak` |
| Gọi | (a) `GET /api/v1/users/me` với token còn hạn đã dùng trước đó. (b) `GET /api/v1/users/me` với token còn hạn chưa từng dùng trên tiến trình api này (khóa chưa có trong đệm). (c) `POST /api/v1/demo/homes/2/guest` |
| Ghi | Mã và thời gian của (a), (b), (c). Dòng log `demo guest: Keycloak failed` |
| Số liệu | (a) token đã dùng: 200×20, 0.005 / 0.006 / 0.030 giây (trước: 200×20, 0.005 / 0.006 / 0.006). (b) token chưa từng gửi tới api: 200×20, 0.006 / 0.006 / 0.024 giây: được chấp nhận vì khóa ký cùng `kid` đã nằm trong bộ nhớ đệm. (c) tạo khách: 503×5 `demo_unavailable`, 3.869 / 3.880 / 4.016 giây (trước: 200×5, 0.142 / 0.149 / 0.202). (d) thêm: token giả `kid` lạ, ép lấy lại bộ khóa: 503×5, 3.913 / 4.001 / 4.019 giây (trước: 401×5, 0.003 / 0.003 / 0.018). Log: `demo guest: Keycloak failed: [Errno -2] Name or service not known`. Keycloak ngừng 123 giây, trả 200 sau `docker start` 9.6 giây. Sau hồi phục mọi mã trở lại như trước |

### K4. Keycloak treo khi xóa tài khoản

| Mục | Nội dung |
|---|---|
| Giả thuyết | `DELETE /api/v1/users/me` trả 503 `account_delete_unavailable` sau khoảng 10 giây. Dữ liệu cục bộ của tài khoản đã mất. Gọi lại sau khi Keycloak hồi phục trả 204 |
| Chuẩn bị | Dùng một khách demo làm tài khoản dùng một lần: nó là user Keycloak thật, vai trò `viewer`, nên xóa nó không xóa nhà demo (`account.py:34-37` chỉ xóa nhà khi người gọi là chủ). Đã thay phương án "tài khoản thật chủ một nhà" |
| Làm chậm | `docker pause wattprint-keycloak` ngay trước lệnh gọi |
| Gọi | `DELETE /api/v1/users/me` với token của tài khoản đó. Sau đó `docker unpause` và gọi lại |
| Ghi | Mã và thời gian của lần gọi đầu và lần gọi lại. Truy vấn `select count(*) from tb_users where id = ...` và `tb_home` ngay sau lần gọi đầu, để thấy dữ liệu cục bộ đã mất. Kiểm user còn trong Keycloak |
| Số liệu | Tài khoản dùng một lần là một khách demo (user Keycloak thật, vai trò `viewer`, nên không xóa nhà demo). Đối chứng khi Keycloak khỏe: 204 sau 0.165 giây. Lần đầu khi Keycloak bị `pause`: 503 `account_delete_unavailable` sau 10.018641 giây. Ngay sau đó `tb_users` và `tb_home_member` của tài khoản còn 0 dòng (trước: 1 và 1), và user vẫn còn trong Keycloak. Gọi lại sau `unpause` với cùng token: 204 sau 0.073267 giây, user Keycloak đã mất. Giả thuyết đúng hoàn toàn |

### K5. Nhà cung cấp LLM lỗi

| Mục | Nội dung |
|---|---|
| Giả thuyết | Lần đầu trả 503 `copilot_unavailable` sau khi LLM từ chối. Các lần trong 60 giây tiếp theo trả 503 ngay lập tức, nhanh hơn rõ rệt. **Bị bác bỏ một phần**: xem số liệu |
| Chuẩn bị | Một api riêng (`docker run` từ ảnh `wattprint-api` trên cùng mạng, cổng 11199, mã nguồn gắn chỉ đọc) đặt `OPENROUTER_API_KEY` sai để LLM trả 401. Không thay khóa của stack đang chạy. Container tạm đã xóa sau phép đo |
| Gọi | `POST /api/v1/copilot/chat` 5 lần liên tiếp rồi chờ 65 giây và gọi lại |
| Ghi | Thời gian và mã mỗi lần. So lần 1 với lần 2 đến 5, và lần sau 65 giây |
| Số liệu | Mọi lượt trả mã 200 với sự kiện cuối `error` (`{"code":"copilot_unavailable","message":"LLM answered 401"}`, `reply` rỗng), không lượt nào trả 503. Lần 1: 0.474 giây. Lần 2 đến 5: 0.140, 0.127, 0.129, 0.136 giây. Sau 65 giây: 0.339, 0.119 giây. Đối chứng api chính (khóa đúng): 12.9, 12.1 giây, `done`. Log của api K5 có một dòng `chat provider openrouter unavailable: LLM answered 401` cho **mỗi** lượt, nên trạng thái nghỉ 60 giây không bỏ qua lời gọi: khi mọi provider đều đang nghỉ, `llm.stream` vẫn thử lại chúng (`app/modules/copilot/services/llm.py:98-100`). Lần 1 chậm hơn vì chưa có kết nối tới OpenRouter. Nhanh là do LLM từ chối ngay (401), không do cơ chế nghỉ |

### K6. Tắt TimescaleDB

| Mục | Nội dung |
|---|---|
| Giả thuyết | Chưa biết. Dự kiến hầu hết route lỗi, nhưng mã chính xác (500 hay 503) và hành vi của luồng SSE chưa được kiểm. Kết quả: mọi route 500, SSE đóng im lặng, tự hồi phục |
| Chuẩn bị | Không có bản sao của dữ liệu để dùng, nên chạy trên stack đang dùng, dừng 50 giây (dưới 60), không xóa volume |
| Dừng | `docker stop` container `db` của bản sao |
| Gọi | `GET /api/v1/health`, `GET /api/v1/demo/homes`, `GET /api/v1/homes/provinces` (route công khai cần database hay không), `GET /api/v1/energy/overview` với token |
| Ghi | Mã, thời gian và nội dung thân của từng lần gọi. Thời gian api tự lấy lại kết nối sau khi db khởi động lại |
| Số liệu | Trong lỗi (2 mẫu mỗi route): `health` 500×2, 3.867 / 3.932 / 3.997 giây; `demo/homes` 500×2, 3.863 / 3.864 / 3.865; `homes/provinces` 500×2, 3.823 / 3.906 / 3.989; `energy/overview` 500×2, 3.869 / 3.937 / 4.005; `users/me` 500×1, 3.869 / 3.869 / 3.869. Thân luôn là văn bản `Internal Server Error`, không phải JSON `{detail, code}`, không phải 503. Luồng `energy/stream` mở trước đó nhận 200, rồi kết nối đóng im lặng đúng lúc db dừng, không có sự kiện lỗi. Hồi phục: `/health` 200 sau 1.3 giây và `energy/overview` 200 sau 2.8 giây kể từ `docker start`; api không khởi động lại. Ba worker `replay`, `insight`, `nilm` thoát khi mất db và được khởi động lại tự động ngay sau khi db chạy |

Hai kịch bản tối thiểu cho đề bài là K1 và K4. K1 chứng minh cách ly lỗi của dịch vụ phụ. K4 chứng minh xử lý lỗi giữa chừng của luồng hai bước. K2, K3 và K5 bổ sung bằng chứng về timeout và trạng thái nghỉ. K6 đo một chỗ hệ thống chưa chắc.

## 5.7 Bảng ghi kết quả

Tóm tắt theo mẫu "trước, trong lỗi, sau hồi phục". Mã HTTP và thời gian (nhỏ nhất / trung vị / lớn nhất, giây) của route đối chứng hoặc route bị ảnh hưởng. Chi tiết từng lượt ở `docs/course/soa/api/fault-results.md`.

| Kịch bản, route đo | Trước lỗi | Trong lỗi | Sau hồi phục | Thời gian hồi phục (giây) |
|---|---|---|---|---|
| K1, chat (5 lượt) | 200×5, 7.03 / 7.10 / 10.81 | 200×5, 7.55 / 10.29 / 12.80 | 200×5, 6.95 / 8.06 / 10.04 | 11.6 (đến `healthy`) |
| K1, `energy/overview` (20 mẫu) | 200×20, 0.015 / 0.019 / 0.802 | 200×20, 0.019 / 0.021 / 0.049 | 200×20, 0.017 / 0.019 / 0.036 | |
| K2, chat (1 lượt) | không đo (đã có ở K1) | 200, 127.1 (timeout công cụ 120) | `/openapi.json` 200 | không áp dụng |
| K2, `energy/overview` | không đo | 200×21, 0.016 / 0.019 / 0.038 | không đo | |
| K3 (a), `users/me` token đã dùng | 200×20, 0.005 / 0.006 / 0.006 | 200×20, 0.005 / 0.006 / 0.030 | 200×20, 0.005 / 0.006 / 0.010 | 9.6 |
| K3 (b), token chưa dùng | 200×20, 0.005 / 0.006 / 0.009 | 200×20, 0.006 / 0.006 / 0.024 | 200×20, 0.006 / 0.006 / 0.030 | |
| K3 (c), tạo khách | 200×5, 0.142 / 0.149 / 0.202 | 503×5, 3.869 / 3.880 / 4.016 | 200×5, 0.153 / 0.167 / 0.188 | |
| K3 (d), token `kid` lạ | 401×5, 0.003 / 0.003 / 0.018 | 503×5, 3.913 / 4.001 / 4.019 | 401×5, 0.003 / 0.003 / 0.041 | |
| K4, `DELETE /users/me` | 204, 0.165 (đối chứng) | 503, 10.018641 | 204, 0.073267 (gọi lại) | 1.2 |
| K5, chat, khóa LLM sai | 200, 12.9 và 12.1 (khóa đúng) | 200 với sự kiện `error`, 0.474 rồi 0.127 / 0.132 / 0.140 | 200 với sự kiện `error` sau 65 giây, 0.119 / 0.229 / 0.339 | không áp dụng |
| K6, `health` | 200×20, 0.004 / 0.005 / 0.006 | 500×2, 3.867 / 3.932 / 3.997 | 200×20, 0.005 / 0.005 / 0.009 | 1.3 |
| K6, `energy/overview` | 200×20, 0.018 / 0.019 / 0.042 | 500×2, 3.869 / 3.937 / 4.005 | 200×20, 0.014 / 0.018 / 0.565 | 2.8 |

Hạn chế của phép đo: số mẫu nhỏ hơn giao thức (xem bảng "Quy ước chung"), khoảng cách giữa mẫu ngắn hơn 5 giây, và K1 đo trên agent chưa đăng ký kết nối cơ sở dữ liệu nên không có câu trả lời `query_data` thành công để so sánh.
