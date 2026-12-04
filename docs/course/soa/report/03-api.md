# Chương 3. Thiết kế API

Chương này mô tả API công khai của bốn service backend (đi qua Envoy), API nội bộ giữa các service, API của text2sql và các tệp OpenAPI. Số route đếm từ `docs/course/soa/api/openapi-*.json`, xuất từ mã bằng `services/core/scripts/export_openapi.py`. Danh mục route đầy đủ ở phụ lục B.

## 3.1 Quy ước chung

| Quy ước | Nội dung |
|---|---|
| Địa chỉ | Mọi route công khai dưới `/api/v1`, vào qua Envoy cổng 21093 |
| Xác thực | `Authorization: Bearer <JWT>` do Keycloak cấp. Envoy kiểm; service đọc danh tính từ tiêu đề gateway |
| Thân lỗi của service | `{"detail": "...", "code": "..."}`, `code` là mã máy đọc được. Lỗi 429 và 503 kèm `Retry-After` khi biết |
| Lỗi do gateway sinh | 401 `invalid_credentials`, 429 `gateway_busy`, 503 `gateway_unavailable`, thân `{"code", "message"}` |
| Lỗi xác thực dữ liệu | 422 với thân `ValidationBody` |
| Thời gian | `timestamptz` UTC; ngày cắt theo `Asia/Ho_Chi_Minh` |
| Khai báo lỗi | Mỗi route khai các mã 4xx trong OpenAPI với thân `ErrorBody` (`libs/wattprint_common/wattprint_common/exceptions.py`) |
| Sức khỏe | Mỗi service có `GET /api/v1/health` kèm `SELECT 1`; chỉ health của energy đi ra qua gateway |

## 3.2 Số route theo service

Không kể `/health`.

| Service | Route | Nhóm |
|---|---|---|
| account | 15 | `/users` (me, consents, outbound, danh sách cho admin), `/demo`, `/homes/current/{invites,members,membership}`, `/homes/invites/accept` |
| energy | 30 | `/homes`, `/energy`, `/expected`, `/billing`, `/insights` |
| copilot | 9 | `/copilot/chat`, `/copilot/conversations*`, `/copilot/messages/{id}/feedback`; hai route giọng nói đang trả 503 |
| notification | 4 | `/users/me/preferences` (GET, PATCH), `/notifications`, `/notifications/test` |

Đề bài yêu cầu mỗi service ít nhất 4 endpoint REST. Cả bốn service đạt.

## 3.3 Đúng quy ước REST

| Quy ước | Ví dụ |
|---|---|
| Danh từ số nhiều, động từ HTTP chọn hành vi | `GET /copilot/conversations`, `DELETE /copilot/conversations/{id}`, `PATCH /homes/current/members/{user_id}` |
| `POST` tạo tài nguyên con | `POST /homes/current/invites`, `POST /insights/watches`, `POST /insights/plans` |
| `PUT` đặt giá trị theo khóa | `PUT /users/me/consents/{purpose}`, `PUT /copilot/messages/{id}/feedback` |
| `PATCH` sửa một phần | `PATCH /homes/current`, `PATCH /users/me/preferences`, `PATCH /insights/alerts/{id}` |
| `DELETE` xóa | `DELETE /insights/watches/{id}`; `DELETE /users/me` bắt đầu saga và trả 204 hoặc 202 |
| Tài nguyên của người gọi là `me`, `current` | Không đưa mã nhà vào đường dẫn: nhà lấy từ danh tính gateway, nên người dùng không đoán được mã nhà khác |

## 3.4 Endpoint thể hiện quy tắc nghiệp vụ

| Endpoint | Quy tắc | Lỗi |
|---|---|---|
| `POST /homes/invites/accept` | R1, R5 | 409 `already_has_home`, 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` |
| `POST /homes/current/invites` | R4 | 403 `home_owner_required`, 403 `demo_home_read_only` |
| `DELETE /users/me` | R6 | 409 `home_has_members` |
| `POST /demo/homes/{key}/guest` | R7 | 403 `demo_forbidden`, 429 `demo_rate_limited`, 503 `demo_full` |
| `POST /demo/homes/{key}/view` | R8 | 409 `demo_not_for_members` |
| `PATCH /homes/current` | R4 | 403 `home_owner_required` |
| `GET /energy/stream`, `/energy/activity`, `/expected` | R3 | 403 `detail_restricted` |
| `PATCH /insights/alerts/{id}`, `POST /insights/watches` | R2 | 403 `home_read_only` |
| `POST /copilot/chat` | R9, giới hạn 20 câu mỗi phút | 403 `consent_required`, 429 `copilot_rate_limited` |
| `POST /notifications/test` | Cần đồng ý nhận thư | 409 `no_email_consent` |

## 3.5 Mã lỗi theo nhóm

| Nhóm | Mã (HTTP) |
|---|---|
| Danh tính | `invalid_credentials` (401), `inactive_user` (403), `account_deleting` (409), `admin_required` (403), `email_taken` (409), `identity_provider_unavailable` (503) |
| Nhà, thành viên | `home_not_found` (404), `home_owner_required`, `home_read_only`, `detail_restricted`, `demo_home_read_only` (403), `member_not_found` (404), `home_has_members`, `already_has_home` (409) |
| Mời, demo | `invite_invalid` (404), `invite_rate_limited` (429), `guest_cannot_join`, `demo_forbidden` (403), `demo_rate_limited` (429), `demo_full`, `demo_unavailable` (503) |
| Xóa tài khoản | `account_delete_unavailable` (503), `home_closing` (409) |
| Wappi | `consent_required` (403), `copilot_rate_limited` (429), `copilot_unavailable`, `voice_unavailable` (503), `audio_too_large` (413), `conversation_not_found`, `message_not_found` (404) |
| Hạ tầng | `database_unavailable` (503, có `Retry-After`), `<service>_unavailable` (503), `<service>_timeout` (504) |

Nguồn: `services/*/.../utils/exceptions.py`, `libs/wattprint_common/wattprint_common/exceptions.py`, `http.py`.

## 3.6 Hai luồng SSE

| Luồng | Sự kiện | Giới hạn |
|---|---|---|
| `GET /energy/stream` (energy) | `reading` cho mỗi mẫu công tơ chính (5 phút gần nhất gửi ngay khi mở), `nilm.updated`, dòng `: ping` mỗi 15 giây | Hỏi database mỗi 3 giây; sống tối đa 10 phút, client tự nối lại; kết thúc nếu thành viên bị hạ về `daily` |
| `POST /copilot/chat` (copilot) | `meta`, `step`, `token`, `done`, `error` | Tối đa 4 lượt công cụ rồi phải trả lời. Lỗi sau khi luồng đã mở là sự kiện `error` kèm `code`, mã HTTP vẫn 200 |

Envoy không đặt timeout tổng cho hai route này, chỉ timeout nhàn rỗi 300 giây (stream) và 150 giây (chat).

## 3.7 API nội bộ giữa các service

Các route này nằm dưới `/api/v1/internal`, không có trong OpenAPI công khai (`include_in_schema=False`), mang `X-Service-Key`. Envoy chặn chúng với 404.

| Service | Route | Người gọi | Việc |
|---|---|---|---|
| account | `GET /authz/{path}` | Envoy | Quyền theo nhà (mục 2.5) |
| account | `GET /homes/{id}/recipients`, `/users/{id}/recipient`, `/users/{id}/membership` | notification, energy | Người nhận thư, mức chi tiết |
| energy | `POST /tools/{name}` | copilot | Một trong 15 công cụ dữ liệu |
| energy | `GET /homes/{id}` | account | Hồ sơ nhà demo, mức chi tiết AI |
| energy | `GET /homes/{id}/weekly-summary`, `/alerts/{id}/status` | notification | Nội dung thư tuần; cảnh báo còn mở không |
| energy | `POST /energy/users/{id}/erase`, `GET /outbound` | account | Xóa dữ liệu (202 khi còn chạy), nhật ký gửi ra ngoài |
| energy | `GET /export/{dataset}`, `/export/erased` | text2sql | Bản đọc; khóa `TEXT2SQL_EXPORT_KEY` riêng |
| copilot, notification | `POST /users/{id}/erase`, `GET /outbound` | account | Như trên |

Sáu route xóa và nhật ký dùng `Idempotency-Key = <saga_id>:<service>` nên gọi lại không xóa hai lần.

## 3.8 API của text2sql

Text2sql (`services/text2sql`) có 64 route (kể cả `/health`) trong `docs/course/soa/api/openapi-text2sql.json`, phần lớn là quản trị: kết nối nguồn, từ điển dữ liệu, mô hình nghiệp vụ, thuật ngữ, quy tắc chuyên gia, metric. WattPrint chỉ gọi `POST /api/v1/text2sql/chat/stream` và `/chat` kèm `X-Service-Key` và `claim` (mục 2.5). Khi có `claim`, service bỏ `user_id` trong thân; nó không lưu hội thoại, lịch sử đi trong `chat_history` của yêu cầu. Tệp OpenAPI của text2sql chỉ khai 200, 201, 202, 204 và 422, chưa khai 4xx nghiệp vụ: đây là chỗ yêu cầu M3 đạt một phần.

## 3.9 Tệp OpenAPI

| Tệp | Nội dung |
|---|---|
| `api/openapi-account.json`, `-energy`, `-copilot`, `-notification` | Xuất từ mã, mỗi route khai 4xx với `ErrorBody` |
| `api/openapi-text2sql.json` | Của text2sql |
| `api/postman/*.postman_collection.json` | Bốn bộ Postman, mỗi service một bộ (mục 5.5) |

Xuất lại: `uv run python services/core/scripts/export_openapi.py`. Trong repo, `/openapi.json` và `/docs` qua gateway chỉ là của energy.
