# Chương 3. Thiết kế API

Chương này trình bày quy ước REST chung, số thao tác và mã lỗi của từng service, dạng thân lỗi, cách chọn mã HTTP, khóa chống gửi trùng và các route Envoy cho qua không cần token.

## 3.1. Quy ước REST

Năm service theo cùng một quy ước:

- Mọi đường dẫn bắt đầu bằng `/api/v1`. Phần sau là danh từ chỉ tài nguyên, ví dụ `/homes/current/members` hay `/insights/watches/{watch_id}`.
- Phương thức HTTP chỉ hành động. `GET` đọc, `POST` tạo hoặc khởi động một việc, `PUT` thay thế, `PATCH` sửa một phần, `DELETE` xóa.
- Thân yêu cầu và thân phản hồi là JSON. Ba luồng dùng SSE là `/energy/stream` (bảng điều khiển trực tiếp), `/copilot/chat` (câu trả lời của Wappi) và `/copilot/actions/{action_id}/events` (kết quả hành động chạy lâu).
- Mã thành công theo ngữ nghĩa HTTP [5]. 201 khi tạo tài nguyên mới, 202 khi việc được nhận nhưng chưa xong, 204 khi thành công mà không có thân.

Mỗi service sinh tệp OpenAPI 3.1 từ chính mã FastAPI của nó. Script `export_openapi.py` ghi năm tệp này vào thư mục `docs/course/soa/api`. Bài test `test_openapi_contract.py` so tệp đã lưu với mã đang chạy, nên CI báo lỗi khi ai đó đổi route mà quên xuất lại tệp.

## 3.2. Số thao tác và mã lỗi đã khai

Bảng 3.1 đếm từ năm tệp OpenAPI, không tính `/health`. Một thao tác là một cặp phương thức và đường dẫn.

| Service | Thao tác | Thao tác có khai 4xx | Mã 4xx đã khai (số thao tác) |
|---|---|---|---|
| `account` | 31 | 30 | 400 (4), 401 (25), 403 (26), 404 (10), 409 (7), 422 (19), 429 (6) |
| `energy` | 31 | 30 | 401 (30), 403 (9), 404 (30), 409 (2), 422 (15) |
| `copilot` | 15 | 15 | 401 (15), 403 (9), 404 (15), 409 (4), 413 (1), 422 (13), 429 (5) |
| `notification` | 8 | 8 | 401 (8), 404 (1), 409 (1), 422 (5) |
| `text2sql` | 63 | 63 | 400 (28), 401 (63), 404 (61), 409 (47), 422 (63) |

Bảng 3.1. Số thao tác và mã 4xx trong OpenAPI của từng service.

Hai thao tác không khai 4xx là `GET /demo/homes` của `account` và `GET /homes/provinces` của `energy`. Cả hai là route công khai, chỉ đọc, không nhận tham số, nên không có gì để từ chối. `text2sql` có nhiều thao tác vì nó chứa cả phần quản trị agent, gồm kết nối cơ sở dữ liệu, từ điển dữ liệu và chỉ số. Mã 401 của `text2sql` nghĩa là khóa dịch vụ sai, không phải token người dùng sai.

## 3.3. Thao tác tiêu biểu của từng service

Bảng 3.2 chọn bốn đến năm thao tác của mỗi service đứng sau Envoy, kèm mã thành công và mã lỗi nghiệp vụ. Danh sách đủ nằm trong tệp OpenAPI.

| Service | Thao tác | Thành công | Lỗi nghiệp vụ |
|---|---|---|---|
| `account` | `GET /users/me` | 200 | 403 `inactive_user` |
| `account` | `POST /homes/current/invites` | 201 | 403 `home_owner_required`, `demo_home_read_only` |
| `account` | `POST /homes/invites/accept` | 200 | 404 `invite_invalid`, 409 `already_has_home`, `home_closing`, 429 `invite_rate_limited` |
| `account` | `DELETE /homes/current/members/{user_id}` | 204 | 403 `home_owner_required`, 404 `member_not_found` |
| `account` | `DELETE /users/me` | 204 hoặc 202 | 403 `step_up_required`, `guest_account`, 409 `home_has_members` |
| `energy` | `GET /energy/overview` | 200 | 404 `home_not_found` |
| `energy` | `GET /energy/activity` | 200 | 403 `detail_restricted` |
| `energy` | `PATCH /homes/current` | 200 | 403 `home_owner_required`, `home_read_only` |
| `energy` | `POST /insights/watches` | 201 | 409 `too_many`, `duplicate_watch`, `already_crossed` |
| `energy` | `POST /insights/plans` | 201 | 409 `plan_exists`, 404 `tariff_not_found` |
| `copilot` | `POST /copilot/chat` | 200 (SSE) | 403 `consent_required`, 404 `conversation_not_found`, 429 `copilot_rate_limited` |
| `copilot` | `GET /copilot/conversations` | 200 | 404 `home_not_found` |
| `copilot` | `POST /copilot/actions/{action_id}/confirm` | 200 | 404 `action_not_found`, 409 `action_running`, `action_conflict` |
| `copilot` | `POST /copilot/voice/transcribe` | 200 | 413 `audio_too_large`, 422 `audio_type_unsupported` |
| `notification` | `GET /users/me/preferences` | 200 | Không |
| `notification` | `PATCH /users/me/preferences` | 200 | 422 khi giá trị sai |
| `notification` | `GET /notifications` | 200 | Không |
| `notification` | `POST /notifications/{notification_id}/read` | 204 | 404 `notification_not_found` |
| `notification` | `POST /notifications/test` | 202 | 409 `no_email_consent`, 422 khi thiếu `Idempotency-Key` |

Bảng 3.2. Thao tác tiêu biểu và mã phản hồi.

## 3.4. Thân lỗi thống nhất

Mọi lỗi do service trả về có cùng dạng JSON:

```json
{"code": "home_has_members", "detail": "Other people belong to this home; their data is not yours to erase"}
```

Trường `code` ổn định để ứng dụng khách rẽ nhánh. Trường `detail` là câu giải thích cho người lập trình. Lớp `AppError` trong `libs/wattprint_common` mang mã HTTP, `code` và câu giải thích. Mỗi quy tắc nghiệp vụ có một lớp con riêng, ví dụ `HomeHasMembersError` có mã 409 và `code` là `home_has_members`. Bộ xử lý lỗi chung ghi lớp đó ra JSON.

Hàm `errors()` dựng phần `responses` của route từ các cặp mã HTTP và `code`. Nhờ đó tệp OpenAPI liệt kê đúng chuỗi `code` mà client có thể nhận, không chỉ con số 4xx. Route chat của `copilot` khai ba lỗi theo cách này là `403 consent_required`, `404 conversation_not_found` và `429 copilot_rate_limited`.

Envoy giữ cùng dạng thân lỗi cho các lỗi do chính nó sinh ra. Cấu hình `local_reply_config` đổi thân của 401 thành `invalid_credentials`, 503 thành `gateway_unavailable`, 504 thành `gateway_timeout` và 429 thành `gateway_busy`. Ứng dụng khách chỉ phải xử lý một dạng lỗi, dù lỗi sinh ở cổng hay ở service.

## 3.5. Chọn mã HTTP

Nhóm chọn mã theo một quy tắc chung cho cả năm service:

| Mã | Nghĩa trong WattPrint | Ví dụ |
|---|---|---|
| 400 | Dữ liệu hợp lệ về dạng nhưng sai về giá trị một lần dùng | `code_invalid`, `invalid_grant` |
| 401 | Không xác định được người gọi | Token thiếu, hết hạn hoặc sai chữ ký |
| 403 | Biết người gọi nhưng họ không có quyền | `home_owner_required`, `detail_restricted`, `consent_required` |
| 404 | Tài nguyên không có hoặc không được để lộ | `invite_invalid`, `plan_not_found` |
| 409 | Trạng thái hiện tại không cho phép thao tác | `already_has_home`, `home_has_members`, `plan_exists` |
| 413 | Tệp gửi lên quá lớn | `audio_too_large` |
| 422 | Dữ liệu gửi lên sai dạng | Thiếu trường, sai kiểu, khoảng thời gian ngược |
| 429 | Gọi quá nhanh, kèm header `Retry-After` | `invite_rate_limited`, `copilot_rate_limited` |
| 503 | Phụ thuộc không trả lời được, nên gọi lại sau | `account_unavailable`, `database_unavailable`, `demo_full` |
| 504 | Phụ thuộc trả lời quá hạn | `energy_timeout`, `account_timeout` |

Bảng 3.3. Quy tắc chọn mã HTTP.

Mã mời sai trả 404 chứ không trả 403. Người thử mã vì vậy không phân biệt được mã đã hết hạn với mã chưa từng tồn tại.

4xx và 5xx mang ý nghĩa khác nhau với bên gọi. 4xx là quyết định nghiệp vụ, gọi lại y hệt vẫn nhận kết quả đó. 503 và 504 là lỗi hạ tầng tạm thời, gọi lại sau có thể thành công. Khi service A gọi service B, `ServiceClient` chuyển nguyên 4xx của B về cho A và không thử lại. Khi B dừng, từ chối kết nối hoặc trả 5xx, `ServiceClient` trả `503 <tên>_unavailable`. Khi B quá hạn, nó trả `504 <tên>_timeout`. Route nào gọi service khác khai thêm hai mã này bằng hàm `upstream()`, ví dụ `POST /notifications/test` khai `503 account_unavailable` và `504 account_timeout`.

Khi mất kết nối tới cơ sở dữ liệu của chính mình, service trả `503 database_unavailable` kèm `Retry-After: 5`. Bộ xử lý chỉ bắt lỗi mất kết nối, không bắt lỗi câu SQL sai. Một câu SQL sai vẫn là lỗi 500 để lộ ra trong nhật ký.

## 3.6. Idempotency-Key

Thao tác ghi có thể bị gửi lại khi mạng chập chờn hoặc khi bên gọi thử lại. Các thao tác sau nhận header `Idempotency-Key` [6] và lưu khóa vào bảng `tb_idempotency` của service nhận:

- `POST /notifications/test` bắt buộc có khóa. Gửi lại cùng khóa không xếp thêm thư thứ hai.
- Các route xóa dữ liệu nội bộ mà saga xóa tài khoản gọi tới `energy`, `copilot` và `notification`. Khóa có dạng `<saga_id>:<service>`.
- Các công cụ ghi mà `copilot` gọi ở `energy`, như tạo ngưỡng theo dõi hay bắt đầu kế hoạch tiết kiệm.

`ServiceClient` chỉ tự thử lại một lời gọi khi đó là `GET` hoặc khi lời gọi mang `Idempotency-Key`. Thao tác ghi không có khóa không bao giờ bị thử lại tự động.

## 3.7. Route công khai và route bị chặn ở cổng

Các route sau tắt cả `jwt_authn` lẫn `ext_authz`:

| Route | Lý do |
|---|---|
| `GET /api/v1/health` | Kiểm tra sống |
| `GET /api/v1/homes/provinces` | Danh sách tỉnh cho biểu mẫu tạo nhà |
| `GET /api/v1/demo/homes` | Danh sách nhà mẫu trước khi đăng nhập |
| `POST /api/v1/demo/homes/{key}/guest` và `/guest/mobile` | Tạo tài khoản khách, lúc này chưa có token |
| `POST /api/v1/demo/guest/refresh` và `/logout` | Khách đổi hoặc kết thúc phiên, `account` tự kiểm refresh token |
| `POST /api/v1/users/password-reset` | Quên mật khẩu, lúc này chưa đăng nhập |
| `OPTIONS` mọi đường dẫn | Yêu cầu preflight CORS không mang token |

Bảng 3.4. Route không cần token.

Bảng 3.5 ghi phản hồi thật của Envoy trên bộ container demo tại `http://localhost:21093`, kiểm ngày 18/12/2026.

| Yêu cầu | Phản hồi |
|---|---|
| `GET /api/v1/health` | 200 `{"status":"ok"}` |
| `GET /docs`, `GET //docs`, `GET /openapi.json` | 404 |
| `GET /api/v1/internal/authz/x` | 404 |
| `GET /api/v1/users/me` không có token | 401 `{"code":"invalid_credentials", ...}` |
| `GET /api/v1/users/me` với token giả `abc.def.ghi` | 401, cùng thân |
| `GET /api/v1/users/me` với header giả `x-account-id` và `x-gateway-key` | 401, cùng thân |

Bảng 3.5. Kiểm tra tại cổng không cần tài khoản.
