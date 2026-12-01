# Chương 7. API Gateway Envoy (phương án đề xuất)

Chương này tóm tắt thiết kế gateway trong tệp [envoy-gateway-design.md](../envoy-gateway-design.md). Tệp đó là phần duy nhất của phương án SOA ban đầu mà nhóm giữ lại. Mọi nội dung trong chương là thiết kế, chưa triển khai.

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

## 7.9 Cách áp vào hệ thống hiện tại (đề xuất bổ sung của báo cáo)

Mục này không nằm trong tệp thiết kế gốc. Nó là đề xuất của nhóm để thiết kế đóng khoảng cách ở yêu cầu #4 với ít thay đổi mã nhất.

| Hạng mục | Đề xuất | Lý do |
|---|---|---|
| Định tuyến | Một route `/api/v1/*` tới `api` cổng nội bộ 11093. Không mở route tới Text2SQL ra ngoài | Hệ thống có một tiền tố công khai, và agent chỉ do api gọi |
| Cổng | Gateway giữ 11093 ra máy chủ. Container `api` bỏ phần mở cổng, chỉ nghe trong mạng compose | Khớp với thiết kế gốc và tránh trùng cổng |
| JWT | `jwt_authn` ở Envoy. FastAPI vẫn kiểm token (giữ nguyên), vì api cần các claim để tạo hồ sơ người dùng | Hai lớp kiểm. Gỡ lớp của api là việc sau |
| Route công khai | Cho qua không JWT: `/api/v1/health`, `/api/v1/homes/provinces`, `/api/v1/demo/homes`, `/api/v1/demo/homes/{key}/guest` | Đúng danh sách route công khai ở mục 3.2 |
| Giới hạn tốc độ | `local_ratelimit` cho `POST /api/v1/copilot/chat` ở mức 20 mỗi phút, ngang giới hạn của mã | Chuyển hạn mức từ tiến trình api ra gateway, bỏ vấn đề hạn mức tính theo từng tiến trình |
| SSE | Tắt đệm phản hồi cho `/energy/stream` và `/copilot/chat`, đặt timeout luồng không ngắn hơn 10 phút | Hai luồng SSE sống lâu |
| Phép nghiệm thu | Chạy lại ba phép thử ở mục 7.5 với đường dẫn `/api/v1/health` đổi sang một route có token, ví dụ `/api/v1/users/me` | `/api/v1/health` công khai nên không chứng minh được 401 |

Chưa có giá trị cụ thể nào được đo hay thử cho đề xuất này.
