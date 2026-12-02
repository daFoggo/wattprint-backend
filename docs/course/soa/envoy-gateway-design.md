# Thiết kế Envoy gateway cho WattPrint

> **Đã lỗi thời.** Thiết kế gateway hiện hành nằm ở [target.md](../../architecture/target.md) mục 6 (prefix `/api/v1`, `ext_authz` tới account, năm service, không dùng `libs/common`). Doc này chỉ giữ làm lịch sử; tiền tố `/api/core/*` và `local_ratelimit` theo IP không còn đúng.

> **Thiết kế đề xuất, chưa triển khai trong hệ thống hiện tại.** `docker-compose.yml` không có service envoy hay gateway (kiểm ngày 2026-12-02), và thư mục `gateway/` không tồn tại. Container `api` đang publish trực tiếp cổng 11093 (`docker-compose.yml:147`). Mọi nội dung dưới đây lấy từ phương án SOA cũ, không mô tả code đang chạy.

Doc này giữ lại phần Envoy của báo cáo SOA cũ. Phần còn lại của báo cáo được viết lại từ hệ thống thật.

## Sơ đồ

![Client vào Envoy, Envoy lấy JWKS từ Keycloak và định tuyến theo prefix tới năm service](../../diagrams/envoy-gateway.svg)

Nguồn sơ đồ: [envoy-gateway.html](../../diagrams/envoy-gateway.html).

## Gateway làm gì

| Việc | Nội dung đã chọn |
|---|---|
| Vai trò | Điểm vào duy nhất. Chỉ định tuyến và áp chính sách, không chứa luật nghiệp vụ |
| Image | `envoyproxy/envoy:v1.40`, giới hạn 256 MB |
| Cổng | 11093 trên máy lab, 443 (HTTPS) trên server |
| Kiểm JWT | Bộ lọc `jwt_authn`: RS256, `iss`, `aud`. Khóa lấy từ JWKS của Keycloak |
| Rate limit | `local_ratelimit`. Riêng chat copilot: 20 tin mỗi phút |
| Request ID | Gắn `x-request-id` |
| Danh tính xuống service | `claim_to_headers` ghi `X-User-Id`, `X-User-Roles`. Envoy xóa `X-User-Id` do client gửi trước khi gán |
| Timeout, retry | Đặt theo route. Không retry POST |
| Route ingest | Bỏ JWT. Thiết bị xác thực bằng API key, service core kiểm key |

## Bảng định tuyến

Route theo prefix. Envoy chuyển tiếp HTTP thường tới service trong mạng nội bộ.

| Prefix | Service | Ghi chú |
|---|---|---|
| `/api/core/*` | core | Gồm `POST /api/core/ingest/batches` (không JWT, API key thiết bị, `Idempotency-Key` = `batch_id`) |
| `/api/insight/*` | insight | |
| `/api/copilot/*` | copilot | `POST /api/copilot/conversations/{id}/messages` đi qua rate limit 20 tin/phút |
| `/api/nilm/*` | nilm | Chỉ admin |
| `/api/text2sql/*` | text2sql | Chỉ admin. Chỉ có trong sơ đồ Container và Component, kế hoạch Phase 1 chỉ liệt kê bốn prefix đầu |

Các service sau gateway: core, nilm, insight, copilot, và text2sql ở bản sơ đồ sau cùng. Kế hoạch ghi 8 container: `gateway`, `keycloak`, `postgres`, `rabbitmq`, `core`, `nilm`, `insight`, `copilot`.

## Kiểm JWT tại gateway

Gateway kiểm token trước khi chuyển tiếp. Service sau gateway đọc danh tính từ header, không kiểm lại token.

Thứ tự trong sơ đồ ở mục trên:

1. Client gửi `Authorization: Bearer <JWT>`.
2. Envoy lấy khóa từ JWKS của Keycloak (`remote_jwks`, `async_fetch`).
3. Envoy kiểm chữ ký RS256, `iss` và `aud`.
4. Envoy xóa `X-User-Id` do client gửi, rồi gán `X-User-Id`, `X-User-Roles` và `x-request-id` trước khi chuyển tới service.

Cấu hình `jwt_authn` trong kế hoạch (kế hoạch tách microservices, dòng 67; xem git `8aec32d`):

```text
envoy.yaml: listener 11093; route theo prefix /api/{core,insight,copilot,nilm}/;
jwt_authn với issuer, audiences, allowed_algorithms: [RS256],
remote_jwks + async_fetch, claim_to_headers; route ingest bỏ JWT;
local_ratelimit; timeout và retry theo route (không retry POST).
```

Realm Keycloak cần một audience mapper `wattprint-api` và client credentials cho từng service (cùng mục Phase 1).

Tiêu chí review đã đặt cho phần này:

- Token Keycloak hợp lệ đi qua gateway. Token sai chữ ký, sai `iss`, sai `aud` hoặc `alg: none` bị 401.
- Client tự gửi `X-User-Id` không có tác dụng.
- `curl :11093/api/core/health` không token trả 401. Token Keycloak thật trả 200. Token sửa một ký tự trả 401.

## Timeout, retry, health, breaker

| Chủ đề | Ở gateway | Ở service |
|---|---|---|
| Timeout, retry | Theo route, không retry POST. Giá trị cụ thể chưa có | `libs/common`: connect 1 s, read 3 s, LLM 20 s. Retry tối đa 2 lần, chỉ cho request idempotent hoặc có `Idempotency-Key`. Timeout trả 504. Không kết nối được trả 503 kèm `Retry-After`. 4xx của bên kia giữ nguyên |
| Health | Chưa có health check chủ động của Envoy | Mỗi service có `GET /health` và `GET /ready`. Kiểm chứng: `docker compose ps` thấy đủ 8 container healthy |
| Circuit breaker | Chưa có cấu hình ở Envoy | Nằm trong `libs/common` (HTTP client, breaker, bulkhead). LLM: timeout 20 s rồi breaker mở, các request sau trả 503 ngay |
| Bulkhead | Chưa có | `libs/common`. Inference của nilm có giới hạn đồng thời |

Lời gọi core tới nilm trong luồng ingest: timeout 3 s, retry 2 lần, circuit breaker. Nếu nilm lỗi, batch chuyển `PENDING_INFERENCE` và client nhận 202.

## Đối chiếu đề bài

Đề bài (mục 2 yêu cầu 4): "API Gateway: điểm vào duy nhất, chỉ định tuyến và áp chính sách; không chứa luật nghiệp vụ". Điểm cộng: "Xác thực JWT tại API Gateway: +0,25" và "Circuit Breaker hoặc Bulkhead: +0,25".

| Mã | Yêu cầu | Phần Envoy trong thiết kế | Hiện trạng (`requirement-map.md`) |
|---|---|---|---|
| M4 | Gateway là điểm vào duy nhất | Một listener, route theo prefix, không chứa nghiệp vụ | Chưa. Không có gateway |
| B2 | JWT kiểm ở gateway | `jwt_authn` với JWKS Keycloak | Chưa. JWT kiểm ở FastAPI (`app/modules/auth/dependencies.py:26`) |
| B3 | Circuit breaker hoặc bulkhead | Không do Envoy làm. Thiết kế đặt trong `libs/common` | Một phần. Provider LLM lỗi cứng nghỉ 60 s (`app/modules/copilot/services/llm.py`) |

Yêu cầu 5 (timeout và retry mọi lời gọi) liên quan gián tiếp: gateway chỉ lo lời gọi từ ngoài vào, lời gọi giữa service do `libs/common` xử lý.

## Chưa có

Các nguồn không ghi những mục sau. Doc này không bịa giá trị.

- Không có file `envoy.yaml` hay đoạn YAML nào. Chỉ có mô tả một dòng trong kế hoạch.
- Giá trị cụ thể của timeout, retry (số lần, điều kiện), `local_ratelimit` (token bucket) cho từng route.
- Giá trị `issuer`, `audiences`, URL JWKS thật.
- Health check chủ động, outlier detection, hoặc circuit breaker cấp Envoy.
- Cấu hình TLS cho cổng 443 trên server.
- Cách Envoy chặn route chỉ admin (theo role nào).
- Danh sách chính xác route nào được bỏ JWT ngoài ingest.

## Mâu thuẫn trong nguồn

- Kế hoạch Phase 1 có bốn prefix và bốn service. Sơ đồ Container thêm `/api/text2sql/*` thành năm.
- Báo cáo cũ ghi "Envoy và năm API nghiệp vụ" (dòng 109 của nội dung báo cáo cũ). Kế hoạch ghi bốn.
- Kế hoạch đặt gateway ở cổng 11093, nhưng cổng này hiện thuộc container `api`. Triển khai thật cần đổi một bên.

## Nguồn

Các nguồn dưới đây đã gỡ khỏi cây thư mục khi dựng lại tài liệu SOA. Xem lịch sử git tại mốc `8aec32d`.

- Báo cáo SOA cũ, mã nguồn nội dung (dòng 48, 109, 117) và slide (dòng 220, chỉ một dòng đối chiếu)
- Kế hoạch tách microservices ngày 2026-11-10 (dòng 9 đến 150)
- Các sơ đồ Excalidraw `00` đến `07` và script sinh ra chúng
- Còn trong cây: [requirement-map.md](requirement-map.md), [keycloak.md](../../auth/keycloak.md)
