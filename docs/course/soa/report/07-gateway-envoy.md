# Chương 7. API Gateway Envoy

Envoy 1.34 là điểm vào duy nhất của bốn service backend, ở cổng 21093 (Hình 2.1). Cấu hình: `envoy/envoy.yaml`; compose điền khóa và địa chỉ Keycloak vào bằng `sed` lúc khởi động. Gateway không chứa luật nghiệp vụ.

## 7.1 Chuỗi xử lý

| Thứ tự | Bộ lọc | Việc làm |
|---|---|---|
| 1 | `local_ratelimit` | Trần 2000 yêu cầu mỗi giây cho cả gateway. Giới hạn theo người dùng do service giữ |
| 2 | `jwt_authn` | Kiểm chữ ký bằng JWKS của Keycloak (nhớ 1 giờ), `iss`, `aud`; chỉ nhận token ở `Authorization` |
| 3 | `ext_authz` | Gọi `account /api/v1/internal/authz` (2 s, không cho qua khi lỗi). Account trả `X-Account-Id`, `X-Home-*`, `X-Consents`, `X-User-Roles` |
| 4 | `router` | Chọn service, gắn `x-gateway-key`, đặt timeout |

Service chỉ tin các tiêu đề danh tính khi yêu cầu mang đúng `x-gateway-key` (`libs/wattprint_common/wattprint_common/identity.py:37-40`). `x-request-id` do Envoy sinh và có trong log truy cập.

## 7.2 Định tuyến

| Đường dẫn | Đích | Timeout |
|---|---|---|
| `/api/v1/users/me/preferences`, `/api/v1/notifications`, `/api/v1/notifications/test` | notification | 5 s |
| `/api/v1/users`, `/demo`, `/homes/invites`, `/homes/current/{invites,members,membership}` | account | 15 s |
| `/api/v1/energy/stream` | energy | không giới hạn tổng, idle 300 s |
| `/api/v1/copilot/chat` | copilot | không giới hạn tổng, idle 150 s |
| `/api/v1/copilot/*` | copilot | 30 s |
| Còn lại | energy (container `api`) | 15 s |
| `/api/v1/internal/*` | trả 404 | |

Route công khai (không JWT, không `ext_authz`, xóa tiêu đề danh tính do client gửi): `/api/v1/health`, `GET /api/v1/homes/provinces`, `GET /api/v1/demo/homes`, `POST /api/v1/demo/homes/{key}/guest` (20 s), `/openapi.json`, `/docs`, `/redoc`, mọi `OPTIONS`. `/openapi.json` và `/docs` chỉ là của energy.

## 7.3 Chịu lỗi

| Chủ đề | Cách làm |
|---|---|
| Thử lại | Một lần khi lỗi kết nối, chỉ trên các route GET tới account, notification và route mặc định. Không thử lại POST |
| Bulkhead | Mỗi cluster tối đa 256 yêu cầu đang chạy, 128 chờ |
| Breaker theo lỗi | Không dùng `outlier_detection` (mỗi cluster một host); breaker nằm ở `ServiceClient` phía service |
| Lỗi do gateway sinh | 401 `invalid_credentials`, 429 `gateway_busy`, 503 `gateway_unavailable`, thân `{code, message}` (khác thân `{detail, code}` của service) |

## 7.4 Đo được

| Kịch bản | Kết quả qua gateway |
|---|---|
| Tắt account | Mọi route đăng nhập 503 ngay; route công khai của energy vẫn 200 |
| Tắt api (energy) | Route energy 503; `/users/me`, `/notifications` vẫn 200 |
| Tắt database của energy | `/health` 504, route energy 503/504; account, notification vẫn 200 |

Số đầy đủ: [fault-results.md](../api/fault-results.md).

## 7.5 Giới hạn

| Giới hạn | Hệ quả |
|---|---|
| Account là điểm hỏng chung | Chết thì không ai đăng nhập dùng được |
| Một bản Envoy, HTTP thuần | TLS kết thúc ở nginx của máy chủ (`deploy/nginx`) |
| Địa chỉ upstream viết cứng trong cấu hình | Đổi tên service phải sửa `envoy.yaml` |
