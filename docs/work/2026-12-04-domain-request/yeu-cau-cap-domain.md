# Yêu cầu cấp và cấu hình domain cho dự án WattPrint (backend)

Gửi: người quản lý hạ tầng và DNS của `ript.vn`.
Ngày: 2026-12-04.

Frontend WattPrint chạy trên Vercel (`https://wattprint-web.vercel.app`). Phần backend chạy trên máy `ubuntu` của nhóm,
cần 2 tên miền con để FE gọi API và đăng nhập.

## 1. Domain cần cấp

| Tên | Dùng cho | Chuyển tiếp tới (trên máy `ubuntu`) |
|---|---|---|
| `api-wattprint.ript.vn` | API của hệ thống (qua gateway Envoy) | `127.0.0.1:21093` |
| `auth-wattprint.ript.vn` | Đăng nhập (Keycloak) | `127.0.0.1:21095` |

Cả hai là tên một cấp dưới `ript.vn` (giống `d2ai.ript.vn`), nên chứng chỉ wildcard `*.ript.vn` có sẵn phủ được,
không cần xin chứng chỉ mới.

## 2. DNS

Trỏ về **222.252.29.85** (IP public của máy `ubuntu`; địa chỉ LAN là 192.168.30.28):

| Loại | Tên | Giá trị |
|---|---|---|
| A | `api-wattprint.ript.vn` | `222.252.29.85` |
| A | `auth-wattprint.ript.vn` | `222.252.29.85` |


## 3. Chứng chỉ TLS

- Dùng chứng chỉ wildcard `*.ript.vn` hiện có cho `api-wattprint.ript.vn` và `auth-wattprint.ript.vn`.
- Nếu bên bạn terminate TLS ở một proxy chung, chỉ cần proxy đó chuyển hai host này về máy.
- Nếu chứng chỉ wildcard chỉ nằm trên proxy chung và không đưa xuống máy `ubuntu` được, thì mọi traffic HTTPS phải đi
  qua proxy đó rồi mới tới máy (có thể chuyển tiếp HTTP nội bộ).

## 4. Cổng và mạng

- Xác nhận cổng **80 và 443** từ Internet vào được máy `ubuntu` (NAT, firewall).
- Cổng 443 trên máy hiện do một container Caddy của stack khác (`labface-https`) giữ, không gắn tên miền cụ thể.
  Xin cho biết ai đang terminate TLS cho `ript.vn` và hai host mới nên đi theo đường nào:
  - qua proxy chung hiện có, hoặc
  - nginx riêng của WattPrint (cần một cổng 443 khác hoặc nhường host-based routing cho Caddy hiện tại).

## 5. Yêu cầu cấu hình proxy cho từng host

Chung cho cả hai host:

- Gửi kèm các header `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host` (Keycloak dựa vào các header này).
- Hỗ trợ HTTP/1.1 và giữ kết nối streaming (chat trả lời theo luồng).

`api-wattprint.ript.vn`:

- Chỉ cho đường dẫn `/api/`; trả 404 cho `/docs`, `/redoc`, `/openapi.json` và mọi đường dẫn khác.
- Cho phép body tới 25 MB (upload ghi âm giọng nói) và timeout đọc 300 giây.
- Không chặn hay ghi đè header CORS: backend đã cho phép origin `https://wattprint-web.vercel.app`, kể cả
  yêu cầu preflight `OPTIONS`.

`auth-wattprint.ript.vn`:

- Trả 404 cho `/admin` và `/realms/master` ra Internet (console quản trị chỉ truy cập từ máy).
- Tăng bộ đệm header (khoảng 128 KB) vì cookie/token của Keycloak lớn; mặc định có thể gây lỗi 502.

Cấu hình nginx mẫu đã có sẵn trong repo, thư mục `deploy/nginx/` (file `api-wattprint.ript.vn` và
`auth-wattprint.ript.vn`), có thể dùng nguyên hoặc chuyển sang proxy của bên bạn.

## 6. Phía nhóm tự xử lý

- Redirect URI cho đăng nhập Google:
  `https://auth-wattprint.ript.vn/realms/wattprint/broker/google/endpoint`.
- Biến môi trường backend và cấu hình Keycloak đã trỏ sẵn về hai tên trên.
- Biến môi trường của frontend trên Vercel.
