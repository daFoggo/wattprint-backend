# Kịch bản demo và bảo vệ SOA

Mục tiêu: chạy demo trong 10 phút, có sẵn lệnh, kết quả mong đợi và câu trả lời cho hội đồng. Số trong bảng lấy từ tệp thô đã lưu; mục "Chưa đo" nói rõ phần chưa chạy lại.

## 1. Một lệnh dựng cả hệ thống

```bash
docker compose up -d --wait        # năm service + gateway + database + RabbitMQ + Keycloak; không cần .env
bash scripts/smoke_up.sh           # 5 service healthy, khách demo đăng nhập, Overview trả 200
```

- Compose mang sẵn giá trị demo, nên máy sạch không cần tạo `.env` (`README.md:14-15`).
- `smoke_up.sh` tự kiểm: `healthy` từng service, cổng gateway, đăng nhập khách demo, `GET /energy/overview` 200 (`scripts/smoke_up.sh:2-3`).
- Mở: gateway http://localhost:21093/api/v1/health, Keycloak http://localhost:21095. `/docs` bị Envoy trả 404 (`envoy/envoy.yaml:152`), xem OpenAPI trong `docs/course/soa/api/openapi-*.json`.
- Nếu `docker compose up --build` dừng với `additional privileges requested` (bake), build từng image bằng `docker build -f services/<tên>/Dockerfile -t wattprint-<tên> .` (`api/fault-results.md:172`).

## 2. Trình tự trình bày (10 phút)

| Phút | Việc | Lệnh hoặc màn hình | Kết quả mong đợi |
|---|---|---|---|
| 0-1 | Sơ đồ năm service sau gateway | `docs/system/architecture/README.md` | Envoy chia route, `ext_authz` hỏi account |
| 1-3 | Đăng nhập khách demo, xem Overview | trình duyệt dashboard, hoặc `bash scripts/smoke_up.sh` | 200, trung vị dưới 0,06 s |
| 3-5 | Tắt một service | mục 3 | Chỉ phần phụ thuộc lỗi, phần còn lại 200 |
| 5-7 | Breaker và bulkhead | mục 4 | 504, rồi 503 tức thì, hồi phục sau `unpause` |
| 7-9 | Hàng đợi chết (DLQ) | mục 5 | Tin hỏng vào `<queue>.dlq` sau 6 lần giao |
| 9-10 | Bộ Postman | `api/newman-run.txt` | 88 assertion, 0 lỗi (đo 03/12) |

## 3. Tắt một service (an toàn, tự bật lại)

```bash
bash docs/course/soa/api/fault_m7.sh account       # hoặc: copilotdb | db | rabbitmq | notification | smtp | energy | text2sql | keycloak
```

Script dừng đúng một container, đo 10 mẫu mỗi route, rồi bật lại (`fault_m7.sh:10,13-23`, bẫy `EXIT` luôn bật lại). Tệp này chạy cần stack compose project `btl-wattprint` đang chạy. Kết quả đã đo ngày 03/12 (`api/fault-results.md:127-139`, trung vị giây):

| Tắt | `/energy/overview` | `/users/me` | `/copilot/conversations` | Lời giải thích |
|---|---|---|---|---|
| account | 503, 0,003 | 503, 0,003 | 503, 0,003 | `ext_authz` fail-closed: không hỏi được account thì chặn |
| copilot-db | 200, 0,027 | 200, 0,013 | 503, 3,883 | Chỉ copilot lỗi |
| db của energy | 503, 3,874 | 200, 0,012 | 200 phần lớn | account và notification không đổi |
| api (energy) | 503, 0,009 | 200, 0,012 | 200 phần lớn | route công khai của energy cũng 503 |

Khi nói với hội đồng: ngày 02/12 (một API) mọi route 500 văn bản thuần khi db dừng; sau tách service lỗi bị khoanh vùng (`fault-results.md:138`).

## 4. Breaker, bulkhead, hồi phục

Chạy trên container pause (không dừng):

```bash
bash docs/course/soa/api/fault_breaker.sh energy      # hoặc text2sql
```

Script `pause` container api, gọi `ServiceClient` từ copilot, rồi `unpause` (`fault_breaker.sh:15-19`). Đầu ra mẫu (sau bản sửa half-open) đã lưu ở `docs/work/2026-12-09-course-docs/fault-energy-after-raw.txt`; text2sql giống hệt, lệch dưới 1 ms (`fault-text2sql-after-raw.txt`). Bảng trước và sau bản sửa: `api/fault-results.md:185-196`.

| Giai đoạn | Mã | Thời gian | Dòng thô |
|---|---|---|---|
| Trước | 200 | 3-19 ms | `:3-7` |
| Pause, breaker bật, lời gọi 1 | 504 `energy_timeout` | 6,6 s | `:9` |
| Pause, lời gọi 2 | 504 `energy_timeout` | 4,2 s (dừng thử lại khi breaker mở; trước bản sửa 6,6 s) | `:10` |
| Pause, lời gọi 3-5 | 503 `energy_unavailable` | 0 ms (breaker mở) | `:11-13` |
| Half-open: một lần thử | 504, rồi mở lại: 503 | 2,0 s, 0 ms (trước bản sửa 6,6 s) | `:15-16` |
| Bulkhead: 10 lời gọi, `max_concurrent=4` | 4 lần 504 (2,0 s), 6 lần 503 tức thì | | `:21-30` |
| Sau `unpause` | 200 | 4-5 ms, breaker đóng sau 0,0 s | `:32-36` |

Giải thích: breaker đếm lần thử hỏng, không phải lời gọi; mở sau 5 lần thử hỏng liên tiếp, 30 s (`libs/wattprint_common/wattprint_common/http.py:45-46,73-77`). Khi breaker đã mở giữa chừng, lời gọi dừng thử lại, và lần thử half-open chỉ gửi một request (`http.py:110,117`). Script đo đặt `breaker_open_s = 10` (`api/fault_breaker.py:17,39`) nên tệp thô chờ 10 s, không phải 30 s mặc định.

## 5. Hàng đợi chết

```bash
docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'
docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup'
```

Script in từng bước: độ sâu queue, phát một tin không phải JSON, consumer lỗi, broker giao lại 6 lần (`x-delivery-limit` 5), tin vào `<queue>.dlq`, `replay_dlq` đưa về queue (`services/core/scripts/demo_dlq.py:1-9`). Luôn chạy `--cleanup` sau khi trình bày.

## 6. Thời gian

| Việc | Giá trị | Nguồn |
|---|---|---|
| Hồi phục của container sau `docker start` | 9,6 đến 11,6 s tới khi healthy | `fault-results.md:27,55` |
| Breaker đóng lại sau `unpause` | 0,0 s (lần gọi kế tiếp) | `fault-energy-after-raw.txt:33` |
| Saga xóa tài khoản sau khi Keycloak treo rồi `unpause` | khoảng 2 phút | `fault-results.md:167` |
| Dựng cả stack trên máy sạch | **chưa đo** | |
| Phát lại DLQ từ đầu đến cuối | **chưa đo** | |

## 7. Chưa đo, chưa chạy lại

- Các lệnh ở mục 1, 3, 4, 5 lấy kết quả từ tệp thô đã lưu; lần soạn tài liệu này không dừng hay pause container nào.
- Lần soạn tài liệu này không khởi động `docker-compose.prod.yml`, chỉ kiểm bằng `docker compose config` và `tests/contract/test_prod_compose.py`; máy chủ thật đã chạy tệp này từ ngày 09/12/2026 (`docs/system/deploy.md:3,66`).
- Bộ Postman chạy lại cùng `CONSENT_ENFORCED=true` thuộc BE-5.

## 8. Câu hỏi bảo vệ và người trả lời

Người trả lời theo service phụ trách trong [phan-cong.md](../phan-cong.md): Giang giữ `energy`, `copilot`, `text2sql`; Hà giữ `account` (gateway, xác thực, saga); Trang giữ `notification` và phần độ tin cậy, đánh giá. `phan-cong.md` không gán `libs/wattprint_common` (`http.py`, `events.py`): runbook giao cho Giang vì ba service của Giang dùng nhiều nhất. Tên sau dấu chấm phẩy bổ sung khi câu hỏi chạm service hoặc tài liệu của người đó.

| Câu hỏi | Trả lời | Trả lời ngắn | Chứng cứ |
|---|---|---|---|
| `http.py` làm gì, breaker mở khi nào? | Giang; Trang bổ sung số đo lỗi | `ServiceClient` bọc mọi lời gọi giữa service: timeout, retry GET hoặc có `Idempotency-Key`, breaker mở sau 5 lần thử hỏng, 30 s, một lần thử half-open, bulkhead giới hạn đồng thời | `libs/wattprint_common/wattprint_common/http.py:30-133` |
| Tại sao breaker đếm lần thử, không đếm lời gọi? | Giang | Một lời gọi retry hai lần là ba lần thử; đếm lần thử mở breaker sớm hơn khi callee chết | `http.py:73-77,110,117`, `fault-energy-after-raw.txt:9-13` |
| `ext_authz` chết thì sao? | Hà | Fail-closed: `failure_mode_allow: false`, trả 503; đổi lại không route nào lọt không kiểm | `envoy/envoy.yaml:78-84`, `fault-results.md:136` |
| Có bao nhiêu khóa và tại sao? | Hà; Giang bổ sung khóa text2sql | Bốn khóa theo vai trò: gateway, nội bộ, text2sql, xuất dữ liệu; lộ một khóa không mở hết | `docs/system/architecture/target.md` §8 |
| Tin hỏng đi đâu? | Giang; Trang bổ sung phía consumer | Quorum queue giao tối đa 6 lần rồi vào `<queue>.dlq`; `replay_dlq` đưa về | `libs/wattprint_common/wattprint_common/events.py:29,40`, `demo_dlq.py:1-9` |
| Mất RabbitMQ thì sự kiện có mất không? | Giang | Không: sự kiện nằm ở `tb_outbox` đến khi phát được; đo: outbox 1 dòng khi tắt, 0 sau khi bật, đúng 1 dòng notification | `fault-results.md:145` |
| Sự kiện có thể trùng, xử lý ra sao? | Trang | Notification đặt `ref` = nhà + `dedup_key` + ngày, cột có ràng buộc duy nhất nên tin giao lại không tạo dòng thứ hai; đo không trùng | `notification_service/services/consumers.py:38`, `models/model_notification.py:34-42`, `fault-results.md:145-146` |
| Xóa tài khoản khi Keycloak treo? | Hà | Saga: 202 kèm `saga_id`, tự đến `DONE` sau khoảng 2 phút | `fault-results.md:161-167` |
| Text2sql tới energy chết thì sao? | Giang | Agent trả lời bằng bản đọc riêng; đo vẫn `answered` | `fault-results.md:151-159` |
| Mỗi service có database riêng? | Mỗi người cho service của mình (Giang energy, copilot, text2sql; Hà account; Trang notification) | Có: account, copilot, notification, text2sql riêng; energy giữ `db`; Alembic chạy khi container khởi động | `docs/system/architecture/target.md` §9 |
| Điểm yếu còn lại? | Trang (đánh giá và hạn chế); cả ba bổ sung | Giới hạn tần suất đếm theo process; consumer xử lý từng tin; chưa đo dựng máy sạch | `docs/debt.md` mục "Giới hạn SOA còn trong code" |
