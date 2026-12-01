# Chương 3. Thiết kế API

Chương này mô tả giao diện REST của api, quy ước lỗi, hai luồng SSE, API của agent Text2SQL và tình trạng tệp OpenAPI. Số route đếm từ `/openapi.json` của api đang chạy tại cổng 11093 ngày 02/12/2026. Bảng đầy đủ nằm ở phụ lục.

## 3.1 Quy ước chung

| Hạng mục | Quy ước | Bằng chứng |
|---|---|---|
| Tiền tố | Mọi route nằm dưới `/api/v1` | `app/main.py:36-47` |
| Định dạng | JSON, mã hóa UTF-8. Khóa chính là UUID. Thời gian ISO 8601 UTC | `docs/database/design.md` |
| Xác thực | Tiêu đề `Authorization: Bearer <JWT>`. Chỉ bốn route không cần token: `GET /health`, `GET /homes/provinces`, `GET /demo/homes`, `POST /demo/homes/{key}/guest` (dùng tiêu đề bí mật) | `tests/test_api.py` kiểm danh sách này |
| Phạm vi dữ liệu | Mọi route cần token đều gắn với nhà của người gọi qua `tb_home_member`. Không có route nào nhận mã nhà từ client | `app/modules/home/dependencies.py:13-41` |
| Dạng lỗi | `{"detail": "...", "code": "..."}` cùng mã HTTP đúng loại lỗi | `app/common/exceptions.py:69-72` |
| Chế độ phát | Luồng SSE (`text/event-stream`) cho hai việc: số đo trực tiếp và chat Wappi | `energy/routes/dashboard.py`, `copilot/routes/copilot.py` |
| Phân trang, giới hạn | Số điểm chuỗi thời gian có `max_points` (mặc định 600). Danh sách hội thoại tối đa 100 | `app/modules/copilot/services/conversations.py` |

## 3.2 Các nhóm route

api có 57 route trong chín nhóm. Cột "Công khai" đếm route không cần token.

| Nhóm | Số route | Công khai | Nội dung |
|---|---|---|---|
| `health` | 1 | 1 | Kiểm sống và kiểm database |
| `users` | 8 | 0 | Hồ sơ, tùy chọn, đồng ý, nhật ký gửi ra ngoài, xóa tài khoản, liệt kê người dùng (admin) |
| `demo` | 3 | 2 | Danh sách nhà demo, xem nhà demo từ tài khoản thật, tạo khách demo |
| `homes` | 11 | 1 | Nhà, quyền riêng tư, lịch sử, mã mời, thành viên, danh sách tỉnh |
| `energy` | 7 | 0 | Tổng quan, chuỗi công suất, luồng SSE, thiết bị, hoạt động, thời tiết |
| `expected` | 1 | 0 | Mức dùng kỳ vọng theo giờ |
| `billing` | 4 | 0 | Hóa đơn hiện tại, lịch sử, dự báo, dự báo từng thiết bị |
| `insights` | 13 | 0 | Cảnh báo, phản hồi, so sánh nhóm, kế hoạch tiết kiệm, theo dõi |
| `copilot` | 9 | 0 | Chat (SSE), hội thoại, chấm điểm, hai route giọng nói đang tạm dừng |
| Tổng | 57 | 4 | |

Số route công khai là 4 theo `/openapi.json`: `GET /health`, `GET /demo/homes`, `POST /demo/homes/{key}/guest`, `GET /homes/provinces`. Route `POST .../guest` không cần token nhưng cần tiêu đề `X-Demo-Secret`.

## 3.3 Đúng quy ước REST

Bảng dưới lấy mẫu các route điển hình để chỉ ra cách dùng phương thức và mã trạng thái.

| Phương thức, đường dẫn | Ý nghĩa | Trạng thái thành công | Trạng thái lỗi đã khai |
|---|---|---|---|
| `GET /users/me` | Đọc hồ sơ | 200 | |
| `PATCH /users/me/preferences` | Sửa một phần tùy chọn | 200 | 422 |
| `PUT /users/me/consents/{purpose}` | Đặt đồng ý theo mục đích, mỗi lần đặt thêm một dòng mới | 200 | 422 |
| `DELETE /users/me` | Xóa tài khoản | 204 | |
| `POST /homes/current/invites` | Tạo mã mời | 201 | |
| `POST /homes/invites/accept` | Vào nhà bằng mã | 200 | 422 |
| `PATCH /homes/current/members/{user_id}` | Đổi mức chi tiết của thành viên | 204 | 422 |
| `DELETE /homes/current/members/{user_id}` | Mời thành viên ra | 204 | 422 |
| `GET /energy/series` | Chuỗi công suất công tơ tổng, tham số `since`, `until`, `max_points` | 200 | 422 |
| `POST /insights/plans` | Bắt đầu kế hoạch tiết kiệm | 201 | 422 |
| `DELETE /insights/plans/current` | Dừng kế hoạch đang chạy | 204 | |
| `POST /copilot/chat` | Hỏi Wappi, trả luồng SSE | 200 | 422 |
| `PUT /copilot/messages/{id}/feedback` | Chấm điểm câu trả lời (`null` xóa điểm) | 204 | 422 |

Điểm mạnh: tạo mới trả 201, xóa và sửa không có thân trả 204, lỗi kiểm tra đầu vào trả 422 do FastAPI sinh. Các endpoint ghi dùng `PATCH` cho sửa một phần và `PUT` cho đặt giá trị.

Hạn chế cần nói: `POST /demo/homes/{key}/view` là một hành động chứ không tạo tài nguyên. Một thiết kế thuần REST hơn là đặt trạng thái "nhà đang xem" bằng `PUT`.

## 3.4 Endpoint thể hiện quy tắc nghiệp vụ

Đề bài yêu cầu ít nhất một endpoint trả 4xx có ý nghĩa. Hệ thống có nhiều hơn. Các endpoint dưới đây đã được thử trực tiếp trên hệ thống đang chạy ngày 02/12/2026 chỉ với nhánh không cần dữ liệu thật.

| Endpoint | Điều kiện | Phản hồi | Quy tắc |
|---|---|---|---|
| `GET /users/me` không có token | Thiếu tiêu đề Authorization | 401 `{"detail":"Not authenticated"}` (do FastAPI, không có `code`) | Xác thực |
| `GET /users/me` với token sai | Token không hợp lệ | 401 `{"detail":"Could not validate credentials","code":"invalid_credentials"}` | Xác thực |
| `POST /demo/homes/none/guest` với `X-Demo-Secret: x` | Bí mật sai | 403 `{"detail":"Demo guests are made through the dashboard","code":"demo_forbidden"}` | R7 |
| `POST /homes/invites/accept` khi đã có nhà | Người gọi là thành viên | 409 `already_has_home` | R1 |
| `POST /homes/invites/accept` với mã sai | Mã không tồn tại hoặc hết hạn. Khách demo nhận 403 `guest_cannot_join` trước (đã đo) | 404 `invite_invalid` | R5 |
| `POST /homes/invites/accept` quá 10 lần | Vượt 10 lần thử trong 15 phút | 429 `invite_rate_limited` | R5 |
| `PATCH /homes/current` bởi người xem | Vai trò `viewer` (đã đo với khách demo) | 403 `home_read_only` | R2 |
| `GET /energy/series` với mức `daily` | Thành viên bị giới hạn mức chi tiết | 403 `detail_restricted` | R3 |
| `DELETE /homes/current/history` trên nhà demo | Nhà demo | 403 `home_read_only` (đã đo; mã `demo_home_read_only` chưa gặp) | R4 |
| `DELETE /users/me` khi còn thành viên | Chủ nhà còn người khác | 409 `home_has_members` | R6 |
| `POST /demo/homes/{key}/view` bởi thành viên thật | Đã thuộc nhà thật | 409 `demo_not_for_members` | R8 |
| `POST /copilot/chat` khi chưa đồng ý | Bật `CONSENT_ENFORCED` | 403 `consent_required` | R9 |
| `POST /copilot/chat` quá 20 câu mỗi phút | Giới hạn tốc độ | 429 `copilot_rate_limited` với `Retry-After: 60` | Chống lạm dụng |

Ba dòng đầu và dòng `GET /demo/homes` (200, ba nhà demo) đã gọi trực tiếp ngày 02/12/2026. Các dòng còn lại cần tài khoản có dữ liệu thích hợp. Trạng thái và mã lỗi của chúng lấy từ mã nguồn và từ bảng `AppError` của ứng dụng đang chạy, và được kiểm lại bằng bộ kiểm thử pytest (`tests/test_members.py`, `tests/test_demo_api.py`, `tests/test_delete_account.py`, `tests/test_permissions.py`). Bộ Postman ở chương 5 đã chạy lại các dòng R2, R4, R5, R7 với số liệu thật. Hai chỗ khác bảng này: `PATCH /homes/current` và `DELETE /homes/current/history` của khách demo đều trả `home_read_only` (kiểm nhà demo chỉ đọc đi trước kiểm vai trò), và `POST /homes/invites/accept` của khách trả `guest_cannot_join` trước khi kiểm mã.

## 3.5 Danh mục mã lỗi

Ứng dụng đang chạy có 43 mã lỗi khác nhau, đếm bằng cách duyệt mọi lớp con của `AppError`. Chúng chia theo bốn họ.

| Họ | Mã HTTP | Mã lỗi | Ý nghĩa |
|---|---|---|---|
| Đầu vào sai | 400, 422 | `bad_request`, `unprocessable`, `unknown_province` | Yêu cầu không hợp lệ về cú pháp hoặc giá trị |
| Danh tính, quyền | 401, 403 | `invalid_credentials`, `unauthorized`, `inactive_user`, `admin_required`, `demo_forbidden`, `home_owner_required`, `home_read_only`, `demo_home_read_only`, `detail_restricted`, `guest_cannot_join`, `consent_required`, `forbidden` | Chưa đăng nhập, không đủ quyền, vi phạm quy tắc nghiệp vụ |
| Không có, xung đột | 404, 409, 413 | `home_not_found`, `invite_invalid`, `member_not_found`, `device_not_found`, `demo_home_not_found`, `home_location_unset`, `conversation_not_found`, `message_not_found`, `meter_not_found`, `not_found`, `already_has_home`, `email_taken`, `home_has_members`, `demo_not_for_members`, `conflict`, `audio_too_large` | Tài nguyên không tồn tại hoặc trạng thái không cho phép |
| Giới hạn tốc độ | 429 | `invite_rate_limited`, `demo_rate_limited`, `copilot_rate_limited` | Vượt hạn mức |
| Hạ tầng | 503 | `identity_provider_unavailable`, `copilot_unavailable`, `voice_unavailable`, `weather_unavailable`, `demo_unavailable`, `demo_full`, `account_delete_unavailable`, `service_unavailable` | Một thành phần phía sau không trả lời hoặc hết chỗ |

Hệ thống không bao giờ trả 504. Mọi lỗi hạ tầng ra ngoài là 503. Ghi chú này quan trọng cho yêu cầu số 5 và được nhắc lại ở chương 4.

Ba lỗi do FastAPI sinh không theo dạng `{detail, code}`: 401 thiếu token (`{"detail":"Not authenticated"}`), 404 không có route (`{"detail":"Not Found"}`) và 422 kiểm tra đầu vào (`detail` là một mảng). Ví dụ `GET /health` không có tiền tố trả 404, đường đúng là `/api/v1/health`.

## 3.6 Hai luồng SSE

| Luồng | Route | Sự kiện | Ghi chú |
|---|---|---|---|
| Số đo trực tiếp | `GET /energy/stream` | `reading` cho mỗi mẫu công tơ chính (5 phút gần nhất gửi trước), `nilm.updated` khi ước lượng thiết bị dịch tiến (`data: analyzed_until`) | Đọc `tb_reading` mỗi 3 giây, giữ kết nối bằng keep-alive 15 giây, tối đa 10 phút mỗi kết nối. Kết thúc nếu thành viên bị hạ về mức `daily` |
| Chat Wappi | `POST /copilot/chat` | `meta` {conversation_id, message_id}, `step` {label, detail} cho mỗi công cụ, `token` {text}, kết thúc bằng `done` {message_id, reply} hoặc `error` {code, message, reply} | Thân yêu cầu `ChatIn`: `question` (1 đến 2000 ký tự), `conversation_id` (tùy chọn), `lang` (`vi` hoặc `en`) |

Hệ quả cho xử lý lỗi: một luồng chat đã trả 200 vẫn có thể kết thúc bằng sự kiện `error`. Lỗi xảy ra sau khi đã gửi một phần câu trả lời nên không đổi được mã HTTP. Client phải đọc sự kiện cuối. Điều này khác với lỗi trước khi bắt đầu stream, ví dụ 429 hoặc 503 `copilot_unavailable` khi chưa có nhà cung cấp.

## 3.7 API giữa các service

Bảng dưới là các hợp đồng mà api gọi ra. Đây là phần của "thiết kế API" cho giao tiếp giữa các service.

| Bên gọi | Bên được gọi | Route | Thân yêu cầu | Phản hồi |
|---|---|---|---|---|
| api | Text2SQL | `POST /api/v1/text2sql/chat/stream` | `connection_id`, `question` (cắt còn 2000 ký tự), `scope_token` | SSE: `tool_started`, `tool`, `done` {status, answer} |
| api (watch tùy chỉnh) | Text2SQL | `POST /api/v1/text2sql/chat` | Như trên, câu hỏi thêm yêu cầu "một con số duy nhất, một dòng" | JSON `ChatOut`, api lấy câu SQL cuối chạy không lỗi (`tools.py:971-999`) |
| api | Keycloak | `POST .../protocol/openid-connect/token` | `grant_type=client_credentials` hoặc `password` | JSON token |
| api | Keycloak quản trị | `POST` và `DELETE .../users` | JSON người dùng | `201` kèm `Location`, `204` |
| api | OpenRouter | `POST /chat/completions` | Tin nhắn, công cụ, tùy chọn riêng tư `zdr` và `data_collection: deny` | SSE theo chuẩn OpenAI |
| api | OpenWeather | `GET /weather` và `GET /forecast` gọi song song (`weather.py:104`) | Tham số tỉnh | JSON |

Tiêu đề `X-Service-Key` gửi cho Text2SQL chỉ khi `TEXT2SQL_SERVICE_KEY` khác rỗng (trên máy đo, api có đặt khóa, và một lời gọi không kèm khóa tới `/chat/stream` vẫn đi qua tới bước tra connection, trả 404 chứ không 401). Agent bỏ kiểm tra khi khóa rỗng, và khóa rỗng là mặc định ở cả hai phía (`app/config.py:90`, `docker-compose.yml`, `wattprint-agent/backend/modules/text2sql/routes/router_chat.py:20-28`). Chương 6 nêu đây là một hạn chế bảo mật.

## 3.8 API của agent Text2SQL

Agent có 97 route, tức 97 thao tác trên 71 đường dẫn (đếm từ `/openapi.json` cổng 11101), tiêu đề tài liệu "AI Agent Superset Standalone API". WattPrint chỉ dùng hai route: `POST /api/v1/text2sql/chat` và `POST /api/v1/text2sql/chat/stream`. Phần còn lại phục vụ giao diện quản trị của agent: kết nối cơ sở dữ liệu, từ điển dữ liệu, thuật ngữ, quy tắc chuyên gia, chỉ số, kiến thức riêng, lập chỉ mục.

| Đặc điểm | Giá trị | Bằng chứng |
|---|---|---|
| Số route | 97 | `/openapi.json` ngày 02/12/2026 |
| Route có xác thực | Chat Text2SQL (khóa tùy chọn `X-Service-Key`) và kiến thức riêng (`X-Own-Knowledge-Key`) | audit backend, mục 1.5 |
| Route `/health` | Không có. Docker kiểm sống bằng cách đọc `/openapi.json` | `wattprint-agent/compose.yaml` (healthcheck của backend), `GET /health` trả 404 |
| Tài liệu | Có `/openapi.json`. Tệp xuất ở `docs/course/soa/api/openapi-wattprint-agent.json` (xem mục 3.9) | `docs/course/soa/api/` |

## 3.9 Tệp OpenAPI

| Việc | Tình trạng |
|---|---|
| FastAPI sinh OpenAPI tự động | Có. `GET /openapi.json` của api (57 thao tác trên 48 đường dẫn, 72 schema) và của agent (97 thao tác trên 71 đường dẫn, 118 schema) đang phục vụ |
| Tệp OpenAPI cho từng service | Có, xuất ngày 02/12/2026, định dạng đẹp, khóa sắp theo thứ tự chữ cái: `docs/course/soa/api/openapi-wattprint-api.json` và `docs/course/soa/api/openapi-wattprint-agent.json`. Bộ Postman cùng thư mục. |
| Hợp đồng khai báo lỗi nghiệp vụ | Chưa. Các route chỉ khai `200`, `201`, `204`, `422`. Các 4xx của quy tắc nghiệp vụ (mục 3.4) nằm trong mã và bộ kiểm thử, chưa nằm trong tài liệu hợp đồng |
| Kế hoạch còn lại | Bổ sung `responses` cho các lớp `AppError`. Chưa làm |

Lệnh sinh tệp, để làm lại bất cứ lúc nào:

```text
curl -s localhost:11093/openapi.json > api.openapi.json
curl -s localhost:11101/openapi.json > agent.openapi.json
```

Đề bài yêu cầu mỗi service có tệp OpenAPI và mỗi service có ít nhất 4 endpoint. Về số endpoint, api có 57 và agent có 97, đạt. Về tệp, đã có hai tệp xuất, nhưng chưa khai các 4xx nghiệp vụ. Mục 6.2 ghi trạng thái "Một phần".
