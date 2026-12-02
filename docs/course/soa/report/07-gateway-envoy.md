# Chương 7. API Gateway Envoy (phương án đề xuất)

> **Chương cũ, chưa viết lại.** Thiết kế hiện hành: [target.md](../../architecture/target.md) (mục 6 gateway). Nội dung dưới đây mô tả bản ba service và không còn đúng.


Chương này tóm tắt thiết kế gateway trong tệp [target.md](../../architecture/target.md). Tệp đó là phần duy nhất của phương án SOA ban đầu mà nhóm giữ lại. Mọi nội dung trong chương là thiết kế, chưa triển khai. Chương 8 đặt Envoy vào kiến trúc ba service.

## 7.1 Trạng thái

| Kiểm tra | Kết quả | Cách kiểm |
|---|---|---|
| Có service gateway trong compose | Không | `docker compose config --services` in 8 tên: db, keycloak-db, keycloak, api, nilm, replay, insight, mailpit |
| Có cấu hình Envoy trong repo | Không. Không có thư mục `gateway/` và không có tệp `envoy.yaml` | `ls gateway`, `grep envoy docker-compose.yml` không có kết quả |
| Cổng 11093 | Thuộc container `api`, mở trực tiếp ra máy chủ | `docker-compose.yml:147` |

Vì vậy yêu cầu #4 (API gateway) và điểm cộng B2 (JWT kiểm ở gateway) ở trạng thái **Chưa** (mục 6.2 và 6.3).

## 7.2 Sơ đồ

![Client vào Envoy. Envoy lấy khóa JWKS từ Keycloak rồi định tuyến theo tiền tố tới các service](figures/envoy-gateway.svg)

*Hình 7.1. Envoy làm điểm vào duy nhất. Nguồn: [envoy-gateway.html](figures/envoy-gateway.html).*

## 7.3 Gateway làm gì

| Việc | Nội dung đã chọn |
|---|---|
| Vai trò | Điểm vào duy nhất. Chỉ định tuyến và áp chính sách, không chứa luật nghiệp vụ |
| Ảnh | `envoyproxy/envoy:v1.40`, giới hạn bộ nhớ 256 MB |
| Cổng | 11093 trên máy lab, 443 (HTTPS) trên máy chủ |
| Kiểm JWT | Bộ lọc `jwt_authn`: RS256, `iss`, `aud`. Khóa lấy từ JWKS của Keycloak |
| Giới hạn tốc độ | `local_ratelimit`. Riêng chat Wappi: 20 tin mỗi phút |
| Mã yêu cầu | Gắn `x-request-id` |
| Danh tính xuống service | `claim_to_headers` ghi `X-User-Id` và `X-User-Roles`. Envoy xóa `X-User-Id` do client gửi trước khi gán |
| Timeout, thử lại | Đặt theo route. Không thử lại POST |
| Route nạp số đo | Bỏ JWT. Thiết bị xác thực bằng khóa API, service lõi kiểm khóa |

## 7.4 Bảng định tuyến trong thiết kế

Gateway định tuyến theo tiền tố tới các service trong mạng nội bộ.

| Tiền tố | Service | Ghi chú |
|---|---|---|
| `/api/core/*` | core | Gồm route nạp số đo (không JWT, khóa API thiết bị, `Idempotency-Key` bằng `batch_id`) |
| `/api/insight/*` | insight | |
| `/api/copilot/*` | copilot | Gửi tin nhắn đi qua giới hạn 20 tin mỗi phút |
| `/api/nilm/*` | nilm | Chỉ quản trị |
| `/api/text2sql/*` | text2sql | Chỉ quản trị. Chỉ có trong sơ đồ, kế hoạch giai đoạn 1 liệt kê bốn tiền tố đầu |

Điều cần nói thẳng: bảng này mô tả một hệ thống đã tách thành các service core, insight, copilot, nilm, mỗi service một tiền tố `/api/<tên>/`. Hệ thống đang chạy không như vậy. api là một ứng dụng với một tiền tố `/api/v1` cho mọi nhóm route, và không có route nạp số đo (mục 1.4). Bảng định tuyến này không áp dụng nguyên văn được cho mã hiện tại.

## 7.5 Kiểm JWT tại gateway

Gateway kiểm token trước khi chuyển tiếp. Service sau gateway đọc danh tính từ tiêu đề, không kiểm lại token.

| Bước | Việc |
|---|---|
| 1 | Client gửi `Authorization: Bearer <JWT>` tới Envoy |
| 2 | Envoy lấy JWKS của Keycloak (`remote_jwks` với `async_fetch`) |
| 3 | Envoy kiểm RS256, `iss`, `aud` |
| 4 | Envoy chuyển yêu cầu kèm `X-User-Id`, `X-User-Roles`, `x-request-id` |

Realm Keycloak cần thêm một audience mapper `wattprint-api` và thông tin client credentials cho từng service. Tiêu chí nghiệm thu đã đặt trong thiết kế:

| Phép thử | Kết quả mong đợi |
|---|---|
| Token Keycloak hợp lệ | Qua gateway |
| Token sai chữ ký, sai `iss`, sai `aud` hoặc `alg: none` | 401 |
| Client tự gửi `X-User-Id` | Không có tác dụng |
| `curl :11093/api/core/health` không token | 401 |
| Cùng lệnh với token Keycloak thật | 200 |
| Cùng lệnh với token sửa một ký tự | 401 |

Hệ thống hiện chưa có hai thứ mà phép thử này cần: gateway, và route `/api/core/health`. Route sức khỏe thật là `/api/v1/health` và nó công khai, không cần token.

## 7.6 Timeout, thử lại, kiểm sống, breaker

| Chủ đề | Ở gateway | Ở service |
|---|---|---|
| Timeout, thử lại | Theo route, không thử lại POST. Giá trị cụ thể chưa có | Thư viện chung: nối 1 giây, đọc 3 giây, LLM 20 giây. Thử lại tối đa 2 lần, chỉ cho yêu cầu idempotent hoặc có `Idempotency-Key`. Timeout trả 504. Không nối được trả 503 kèm `Retry-After`. 4xx của bên kia giữ nguyên |
| Kiểm sống | Chưa có kiểm sống chủ động của Envoy | Mỗi service có `GET /health` và `GET /ready` |
| Circuit breaker | Chưa có cấu hình ở Envoy | Nằm trong thư viện chung. LLM: timeout 20 giây rồi breaker mở, các yêu cầu sau trả 503 ngay |
| Bulkhead | Chưa có | Thư viện chung. Suy luận của nilm có giới hạn đồng thời |

Cột "Ở service" là thiết kế cho phương án tách service. Hệ thống đang chạy đã có một phần của nó: timeout 20 giây cho LLM và trạng thái nghỉ 60 giây (mục 4.3). Hệ thống chưa có thư viện chung, chưa có thử lại, chưa trả 504, chưa có `GET /ready`.

Luồng nạp số đo trong thiết kế: lời gọi từ core tới nilm có timeout 3 giây, thử lại 2 lần, circuit breaker. Nếu nilm lỗi, batch chuyển trạng thái `PENDING_INFERENCE` và client nhận 202. Đây là trạng thái PENDING mà đề bài nhắc tới. Hệ thống đang chạy không có luồng này.

## 7.7 Đối chiếu đề bài

| Mã | Yêu cầu | Phần Envoy trong thiết kế | Hiện trạng |
|---|---|---|---|
| #4 | Gateway là điểm vào duy nhất | Một listener, định tuyến theo tiền tố, không chứa nghiệp vụ | Chưa. Không có gateway |
| B2 | JWT kiểm ở gateway | `jwt_authn` với JWKS Keycloak | Chưa. JWT kiểm ở FastAPI (`app/modules/auth/dependencies.py:26`) |
| B3 | Circuit breaker hoặc bulkhead | Không do Envoy làm. Thiết kế đặt trong thư viện chung | Một phần. Provider LLM lỗi cứng nghỉ 60 giây (`llm.py`) |

Yêu cầu #5 liên quan gián tiếp: gateway chỉ lo lời gọi từ ngoài vào. Lời gọi giữa service do thư viện chung xử lý.

## 7.8 Điều thiết kế chưa có và chỗ nguồn mâu thuẫn

| Chưa có | Mâu thuẫn trong nguồn |
|---|---|
| Tệp `envoy.yaml` hoặc đoạn cấu hình nào | Kế hoạch giai đoạn 1 có bốn tiền tố và bốn service. Sơ đồ thêm `/api/text2sql/*` thành năm |
| Giá trị cụ thể của timeout, thử lại, `local_ratelimit` cho từng route | Kế hoạch đặt gateway ở cổng 11093, nhưng cổng này hiện thuộc container `api`. Triển khai thật phải đổi một bên |
| Giá trị `issuer`, `audiences`, địa chỉ JWKS thật | |
| Kiểm sống chủ động, phát hiện bất thường, circuit breaker cấp Envoy | |
| Cấu hình TLS cho cổng 443 | |
| Cách chặn route chỉ quản trị (theo vai trò nào) | |
| Danh sách chính xác route nào được bỏ JWT ngoài route nạp số đo | |

Nhóm không điền các giá trị này, vì nguồn không có.

## 7.9 Cách áp vào hệ thống hiện tại (đề xuất, chưa triển khai)

Mục này không nằm trong tệp thiết kế gốc. Nó khớp với bảng định tuyến ở mục 8.8 và thay cho bản nháp trước. Thiết kế giữ Envoy như mô tả ở trên, cộng hai thay đổi: dùng đường dẫn `/api/v1/*` đang chạy thay cho `/api/core/*`, và thêm bộ lọc `ext_authz` gọi account để lấy quyền theo nhà.

| Hạng mục | Đề xuất | Lý do |
|---|---|---|
| Định tuyến | Theo tiền tố `/api/v1/*` tới ba cụm: account (`/users`, `/demo`, các route mời và thành viên của `/homes`), energy (`/homes`, `/energy`, `/expected`, `/billing`, `/insights`), copilot (`/copilot`). Tiền tố `/internal/` trả 404 tại gateway. Không mở route tới Text2SQL | Hệ thống có một tiền tố công khai, agent chỉ do energy gọi |
| Cổng | Gateway giữ 11093 ra máy chủ. Các service chỉ nghe trong mạng compose | Khớp thiết kế gốc, tránh trùng cổng |
| JWT | `jwt_authn` ở Envoy kiểm chữ ký, `iss`, `aud`. `ext_authz` gọi account `/internal/authz` rồi gắn `X-Account-Id`, `X-Home-*`, `X-Consents`, `X-User-Roles` | Service sau gateway đọc quyền từ tiêu đề, không tra database. Account luôn trả đủ các tiêu đề này (giá trị `none` khi rỗng) nên giá trị client tự gửi bị ghi đè |
| Route công khai (không JWT, không `ext_authz`) | `/api/v1/health`, `/api/v1/homes/provinces`, `GET /api/v1/demo/homes`, `/api/v1/demo/homes/{key}/guest` | Đúng danh sách route công khai ở mục 3.2 |
| Giới hạn tốc độ | `local_ratelimit` chỉ làm chốt chặn chung cho `POST /api/v1/copilot/chat`. Giới hạn 20 tin mỗi phút mỗi người vẫn do copilot giữ | `local_ratelimit` tính theo bản sao Envoy, không theo người dùng |
| SSE | `/api/v1/energy/stream`: timeout route 0, `idle_timeout` 300 s. `/api/v1/copilot/chat`: timeout 0, `idle_timeout` 150 s (lớn hơn 120 s của Text2SQL) | Hai luồng SSE sống lâu |
| Phép nghiệm thu | Không token: 401. Token thật: 200. Token sửa một ký tự: 401. `X-Home-Id` giả: không tác dụng. Dùng một route có token như `/api/v1/users/me`, vì `/api/v1/health` công khai nên không chứng minh được 401 | Bước 4 ở mục 8.9 |

Một khác biệt hành vi cần đo: hôm nay JWKS mất cho 503 `identity_provider_unavailable` (K3), sau Envoy thì lỗi lấy JWKS khi chưa có cache cho 401 từ `jwt_authn`. Timeout và số lần thử lại từng route: xem bảng ở mục 8.8. Chưa có giá trị nào được đo hay thử.
