# Chương 8. Kiến trúc mục tiêu (đề xuất)

> **Chương cũ, chưa viết lại.** Thiết kế hiện hành: [target.md](../../../architecture/target.md) (mục 6 gateway). Nội dung dưới đây mô tả bản ba service và không còn đúng.


Chương này đề xuất cách tách backend hiện tại thành ba service. **Đây là đề xuất, chưa triển khai.** Chưa có dòng mã, compose, cấu hình Envoy hay broker nào của chương này trong repo. Mọi dẫn chiếu `tệp:dòng` bên dưới trỏ vào mã đang chạy ngày 02/12/2026 để chỉ ra chỗ cần đổi, không chứng minh rằng thiết kế đã chạy. Bản thiết kế đầy đủ: `docs/work/2026-12-02-soa-target/design.md`.

## 8.1 Đang chạy và đề xuất

| Hạng mục | Đang chạy (chương 2 đến 6) | Đề xuất (chương này) |
|---|---|---|
| Service nghiệp vụ | Một backend (api, insight, nilm, replay) cùng ảnh Docker, cộng agent Text2SQL | account, energy, copilot, mỗi service một ảnh Docker |
| Dữ liệu | Một TimescaleDB, một schema chính, một tài khoản kết nối | Một instance, ba schema, ba role, mỗi role chỉ chạm schema của mình |
| Điểm vào | Dashboard gọi thẳng api cổng 11093 | Envoy ở cổng 11093, kiểm JWT, gọi account để lấy quyền |
| Giao tiếp | Gọi hàm trực tiếp giữa mô-đun, một số lời gọi HTTP ra ngoài | HTTP nội bộ có timeout, thử lại, breaker, và sự kiện RabbitMQ |
| Xóa tài khoản | Một giao dịch xóa dữ liệu, rồi Keycloak (`app/modules/auth/services/account.py:22-73`) | Saga có trạng thái và bước hoàn tác (mục 8.7) |

## 8.2 Vì sao chia ba service

![Dashboard vào Envoy; Envoy chuyển yêu cầu tới account, energy, copilot; ba service gọi nhau bằng HTTP nội bộ, trao đổi sự kiện qua RabbitMQ và mỗi service ghi vào schema riêng trong một TimescaleDB](figures/target-architecture.svg)

*Hình 8.1. Kiến trúc mục tiêu, thiết kế đề xuất. Nguồn: [target-architecture.html](figures/target-architecture.html).*

Đường chia lấy theo chỗ mã hiện tại đã tách và theo dữ liệu đi cùng nhau. Bảng 8.2 liệt kê ba service. Bảng 8.3 liệt kê những khối không tách và lý do.

| Service | Sở hữu | Lý do |
|---|---|---|
| account | Đăng nhập, người dùng, đồng ý, thành viên và lời mời của nhà, khách demo, nhật ký gửi dữ liệu ra ngoài | Dữ liệu định danh và quyền riêng tư. Chỉ có hai nơi bên phía năng lượng cần đọc (thư báo cáo, chi tiết thành viên của watch) |
| energy | Hồ sơ nhà, thiết bị, công tơ, số đo, mức kỳ vọng, hóa đơn, NILM, insight, công cụ dữ liệu của Wappi. Bốn tiến trình: api, insight, nilm, replay | Một cụm dày trên hypertable. Tách ra nghĩa là giao dịch phân tán trên dữ liệu chuỗi thời gian |
| copilot | Điều phối chat, LLM, bộ lọc, che dữ liệu cá nhân, hội thoại, giọng nói, tìm tài liệu | Có bảng riêng, chỉ đọc số liệu qua HTTP, và đã là mô-đun duy nhất gọi agent ngoài |

| Phương án bị loại | Lý do |
|---|---|
| billing hoặc insight làm service thứ ba | Tác vụ insight gọi billing, expect, energy trong cùng một giao dịch cho mỗi nhà. Billing đọc continuous aggregate (`app/modules/insight/services/jobs.py:13`) |
| nilm thành service riêng | Đọc `tb_reading` thô và dịch checkpoint trong cùng giao dịch ghi (`.claude/rules/data.md`, `app/modules/nilm/services/runner.py:15-16`) |
| `tb_home` thuộc account (service "home") | Khoảng 15 truy vấn SQL thô phía năng lượng, các view `copilot_ro` và trigger `ai.dim_home` sẽ thành gọi chéo service |
| Công cụ Wappi gọi REST công khai | Công cụ dùng cấu trúc nội bộ (bảng pandas, driver dự báo) mà không endpoint nào trả. Phải viết lại khoảng 15 công cụ. Chuyển nguyên công cụ sang energy là bước vừa phải hơn (bước 9 ở mục 8.9) |

## 8.3 Dữ liệu của từng service

Phương án chọn: một instance, mỗi service một schema và một role. Hai phương án còn lại (mỗi service một Postgres, hoặc dùng chung schema) bị loại: phương án đầu thêm hai container và tách lịch sử alembic làm ba, phương án sau không đạt chữ "dữ liệu riêng" của đề.

| Service | Schema và bảng | Role |
|---|---|---|
| account | `account`: `tb_users`, `tb_user_preference`, `tb_consent`, `tb_outbound_log`, `tb_home_member`, `tb_home_invite`. Thêm mới: `tb_deletion_saga`, `tb_outbox`, `tb_processed_message` | `wattprint_account`, chỉ schema của mình |
| energy | `public` (giữ nguyên): nhà, công tơ, thiết bị, số đo, aggregate, hóa đơn, expect, NILM, insight. Cùng với `ai.dim_*`, view `copilot_ro.*`, `etl.*`. Thêm mới: `public.member_ref`, `public.tb_processed_message` | `wattprint_app` (như nay, bỏ quyền với hai schema kia), `wattprint_copilot_ro` giữ cho view |
| copilot | `copilot`: `ai_conversation`, `ai_message`, `ai_speech`, `ai_tool_call`, `tb_document`, `tb_chunk`. Thêm mới: `tb_processed_message` | `wattprint_copilot`, chỉ schema của mình |

Energy giữ schema `public` nên khoảng 40 câu SQL thô và các view không đổi tên. Chỉ bảng của account và copilot chuyển schema (`ALTER TABLE ... SET SCHEMA`). Quyền được Postgres thực thi, không dựa vào quy ước mã, và kiểm bằng `tests/db/test_roles.py` (tệp đã có, bước 10 thêm ca cho hai role mới).

Mười khóa ngoại vượt ranh giới bị bỏ (giữ cột uuid), và mỗi cái có thay thế.

| Khóa ngoại bị bỏ | Thay bằng |
|---|---|
| `tb_home_member.home_id`, `tb_home_invite.home_id`, `tb_outbound_log.home_id` tới `tb_home` | Saga xóa thành viên sau cùng, thu hồi lời mời, bản ghi nhật ký tự dọn sau 90 ngày |
| Năm bảng của energy có `user_id` tới `tb_users` (`tb_watch`, `tb_savings_plan`, `tb_alert_feedback`, `tb_notification_log`, `tb_suggestion_feedback`) | Sự kiện `account.member.removed` và lệnh xóa của saga |
| `ai_conversation.user_id` tới `tb_users`, `ai_conversation.home_id` tới `tb_home` | Lệnh xóa của saga gửi tới copilot |

Các lần đọc chéo hiện nay đổi như sau.

| Đọc chéo hôm nay | Thay bằng |
|---|---|
| `Membership`, `WritableMembership`, `DetailedMembership` (12 chỗ import) | `app/common/identity.py` dựng cùng tên từ tiêu đề Envoy `X-Account-Id`, `X-Home-Id`, `X-Home-Role`, `X-Home-Detail`, `X-Home-Demo`, `X-User-Roles` |
| Thư báo cáo đọc thành viên và email (`app/modules/insight/services/mail.py:175,313`) | energy gọi account `GET /internal/homes/{id}/recipients`. Email không bao giờ sao chép sang energy |
| `app/modules/insight/services/watches.py:107` đọc chi tiết thành viên | Bảng chiếu `public.member_ref` nuôi bằng sự kiện của account |
| `app/modules/auth/services/account.py:43-58` xóa dữ liệu năng lượng | Consumer của energy chạy cùng câu SQL, sau khi nhận lệnh |
| `app/common/outbound.py:79,91` đọc đồng ý trong `tb_consent` | Tiêu đề `X-Consents` do bước authz trả về |

Lối tắt có chủ đích: một lịch sử alembic cho cả ba schema, do energy giữ. Chỉ tách thành bảng phiên bản riêng khi một service cần triển khai độc lập.

## 8.4 Endpoint REST và lỗi 4xx

Mọi đường dẫn công khai giữ tiền tố `/api/v1` để `API_BASE_URL` của dashboard không đổi. Đường dẫn `/internal/*` không bao giờ được Envoy định tuyến ra ngoài. Bảng gộp theo nhóm. Danh sách đầy đủ có ở `design.md` mục 3.

| Service | Nhóm endpoint | Lỗi 4xx nghiệp vụ |
|---|---|---|
| account | `/users/me` (hồ sơ, tùy chọn, đồng ý, nhật ký gửi ra ngoài, xóa), `GET /users` (quản trị) | 403 `inactive_user`, 403 `admin_required`, 409 `home_has_members`, mới: 409 `account_deleting` |
| account | `/demo/homes` (danh sách, xem, tạo khách) | 404 `demo_home_not_found`, 409 `demo_not_for_members`, 403 `demo_forbidden`, 429 `demo_rate_limited`, 503 `demo_full` |
| account | `/homes/current/invites`, `/homes/invites/accept`, `/homes/current/members`, `/homes/current/membership` | 403 `home_owner_required`, 403 `demo_home_read_only`, 409 `already_has_home`, 403 `guest_cannot_join`, 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `home_read_only`, 404 `member_not_found`, mới: 409 `home_closing` |
| account | `/internal/authz`, `/internal/homes/{id}/recipients`, `/internal/recipients/weekly`, `/health` | 401, 403 `inactive_user`, 503 `identity_provider_unavailable` |
| energy | `/homes/current` (hồ sơ, riêng tư, xóa lịch sử), `/homes/provinces` | 403 `home_owner_required`, 403 `demo_home_read_only`, 422 `unknown_province` |
| energy | `/energy/*` (tổng quan, chuỗi, SSE, thiết bị, hoạt động, thời tiết), `/expected`, `/billing/*` | 403 `detail_restricted`, 404 `device_not_found`, 404 `home_location_unset`, 404 `tariff_not_found`, 404 `forecast_unavailable` |
| energy | `/insights/*` (14 route), `/internal/tools/{name}`, `/internal/homes/{id}`, `/health` | 403 `home_read_only`, 409 `plan_exists`, 404 `home_not_found` |
| copilot | `/copilot/chat` (SSE), `/copilot/conversations`, `/copilot/messages/{id}/feedback`, hai route giọng nói, `/health` | 429 `copilot_rate_limited`, 403 `consent_required`, 503 `copilot_unavailable`, 404 `conversation_not_found`, 404 `message_not_found`, 413 `audio_too_large`, 503 `voice_unavailable` |

Mỗi service xuất tệp `openapi-<service>.json`. Mỗi route ném `AppError` khai thêm `responses={409: {"model": ErrorBody}}`, đóng khoảng cách "hợp đồng chỉ khai 200, 201, 204, 422" ở yêu cầu M3.

## 8.5 Lời gọi đồng bộ

Mọi lời gọi giữa service đi qua một mô-đun `app/common/http.py` (chưa có). Quy tắc chung:

| Quy tắc | Nội dung |
|---|---|
| Thử lại | `GET` được thử lại. `POST`, `PATCH`, `DELETE` không thử lại, trừ khi yêu cầu mang `Idempotency-Key` |
| Lỗi kết nối hoặc bị từ chối | 503 `<service>_unavailable` kèm `Retry-After` |
| Quá thời gian | 504 `<service>_timeout` |
| 4xx của bên kia | Giữ nguyên, không đổi thành 503 |
| Circuit breaker | Mỗi đích có một breaker: 5 lần lỗi liên tiếp thì mở 30 giây, trong thời gian đó trả 503 ngay |
| Bulkhead | Mỗi đích có một `asyncio.Semaphore`. Đầy thì trả 503 ngay |
| Xác thực nội bộ | Tiêu đề `X-Service-Key` (biến môi trường, mỗi bên gọi một khóa) trên `/internal/*`. Địa chỉ từ `ACCOUNT_URL`, `ENERGY_URL`, `COPILOT_URL`, `RABBITMQ_URL` |

| Từ, tới | Lời gọi | Timeout (nối, tổng) | Thử lại | Bulkhead | Khi lỗi |
|---|---|---|---|---|---|
| Envoy, account | `GET /internal/authz` mỗi yêu cầu có token | 0,5 s, 2 s | 0 | `max_requests` 200 | `status_on_error` 503 |
| account, energy | `GET /internal/homes/{id}` (xem nhà demo) | 0,5 s, 2 s | 2 | 10 | 503 hoặc 504; khách demo bị xóa user Keycloak (`app/modules/auth/services/demo.py:254`) |
| energy (insight), account | Hai endpoint recipients | 1 s, 3 s | 2 | 4 | Bỏ qua và ghi log, lần chạy thư sau gửi lại |
| copilot, energy | `GET /internal/homes/{id}` lúc bắt đầu chat | 0,5 s, 2 s | 2 | 20 | 503 `copilot_unavailable` trước khi mở luồng |
| copilot, energy | `POST /internal/tools/{name}` (công cụ đọc) | 1 s, 30 s; `query_data` 125 s | 1, chỉ lỗi kết nối | 10 | Kết quả công cụ `{"error": "energy unavailable"}`, chat vẫn trả lời (như K1 hôm nay) |
| copilot, energy | `create_watch`, `cancel_watch` | 1 s, 10 s | 0 | dùng chung | Như trên |
| account, Keycloak | Xóa user | 10 s | 3, trong vòng lặp saga, có backoff | | Saga ở lại `IDENTITY_DELETING` |

Timeout 125 giây cho `query_data` lớn hơn 120 giây của Text2SQL (`app/modules/copilot/services/tools.py:828`), để lỗi của agent đến trước lỗi của lời gọi.

## 8.6 Sự kiện RabbitMQ

![Account ghi thay đổi và outbox trong một giao dịch rồi phát account.member.removed; energy và copilot nhận, ghi event_id cùng tác dụng trong một giao dịch rồi ack; tin lỗi quá năm lần chuyển sang hàng đợi DLQ](figures/event-flow.svg)

*Hình 8.2. Luồng sự kiện khi một thành viên bị xóa, thiết kế đề xuất. Nguồn: [event-flow.html](figures/event-flow.html).*

| Mục | Giá trị |
|---|---|
| Exchange | `wattprint.events` (topic, bền). Exchange tin chết `wattprint.dlx` |
| Hàng đợi | Quorum, `x-delivery-limit` 5. Sau 5 lần giao thất bại, broker chuyển tin sang `<queue>.dlq` |
| Phong bì | `{event_id, type, occurred_at, producer, data}`. `message_id` AMQP bằng `event_id`, bền, xác nhận của bên phát (publisher confirm) |
| Idempotent | Consumer chèn `(consumer, event_id)` vào `tb_processed_message` của mình cùng giao dịch với tác dụng. Trùng khóa thì ack và bỏ qua |
| Thứ tự sự kiện thành viên | `data.version` (`updated_at` của dòng thành viên). Bảng chiếu bỏ bản cũ hơn |
| Phát từ account | Outbox: `tb_outbox` ghi cùng giao dịch với thay đổi, vòng lặp trong lifespan phát rồi đánh dấu đã gửi |
| Phát từ energy, copilot | Sau khi commit. Mất tin trả lời thì sweeper của saga gửi lại lệnh |
| Thư viện | `aio-pika` (phụ thuộc mới) |

| Routing key | Bên phát | Hàng đợi, consumer | Tác dụng |
|---|---|---|---|
| `account.member.changed` | account | `energy.account-events`, `copilot.account-events` | energy: cập nhật `member_ref`, hạ xuống `daily` thì `forget_fine_watches`. copilot: hạ xuống `daily` thì xóa hội thoại của người đó trong nhà |
| `account.member.removed` | account | cùng hai hàng đợi | energy: `forget_member`, xóa `member_ref`. copilot: xóa hội thoại |
| `account.deletion.erase_energy` (lệnh) | saga | `energy.account-events` | Bước 2 của saga |
| `account.deletion.erase_copilot` (lệnh) | saga | `copilot.account-events` | Bước 3 của saga |
| `energy.deletion.done` hoặc `failed`, `copilot.deletion.done` | energy, copilot | `account.saga-replies` | Chuyển trạng thái saga |
| `privacy.outbound.recorded` | energy, copilot | `account.outbound-log` | Chèn `tb_outbound_log`, cột `event_id` duy nhất. Phát có xác nhận trước lời gọi ra ngoài, broker từ chối thì không gọi (giữ thứ tự đóng cửa như `outbound.record` hôm nay) |

Bằng chứng cho yêu cầu B1 sẽ lấy theo hai phép thử: phát một tin `account.member.removed` sai khuôn dạng từ giao diện RabbitMQ, quan sát 5 lần giao lại rồi tin nằm ở `energy.account-events.dlq`; phát cùng một tin đúng hai lần, quan sát một tác dụng. Chưa chạy phép thử nào.

## 8.7 Saga xóa tài khoản

Account điều phối. Luồng này đi qua cả ba service và Keycloak, có quy tắc nghiệp vụ (409 `home_has_members`), cần trạng thái chờ, và có một bước hoàn tác được. Hôm nay nó chạy trong một giao dịch rồi gọi Keycloak (`app/modules/auth/services/account.py:22-73`).

![Các trạng thái REQUESTED, ENERGY_ERASED, IDENTITY_DELETING, DONE của saga, đường lùi COMPENSATED từ REQUESTED, vòng gửi lại lệnh của sweeper và vòng thử lại Keycloak](figures/deletion-saga.svg)

*Hình 8.3. Máy trạng thái của saga xóa tài khoản, thiết kế đề xuất. Nguồn: [deletion-saga.html](figures/deletion-saga.html).*

| Bước | Bên làm | Việc | Hoàn tác | Cách hoàn tác |
|---|---|---|---|---|
| 0 | account (nhận yêu cầu) | Có khóa Keycloak, không thì 503 `account_delete_unavailable`. Chủ nhà không còn thành viên khác, không thì 409 `home_has_members`. Không có saga mở, không thì 409 `account_deleting` | không áp dụng | không áp dụng |
| 1 | account (một giao dịch) | `is_active=false` (authz trả 403), thu hồi lời mời chưa dùng (nhận mời trả 409 `home_closing`), ghi saga `REQUESTED`, thêm lệnh vào outbox | được | `is_active=true`, mở lại lời mời (`expires_at` giữ nguyên, có thể đã hết hạn) |
| 2 | energy (một giao dịch) | Nếu `erase_home`: xóa số đo, `ai.dim_*`, `tb_ingest_batch`, gỡ công tơ, xóa `tb_home`. Luôn xóa watch, kế hoạch, phản hồi cảnh báo, nhật ký thông báo của người dùng. Trả `done` hoặc `failed` | không (dữ liệu mất) | Không cần: giao dịch hoặc xong hết hoặc không đổi gì, nên lỗi được hoàn tác trọn bằng bước 1 |
| 3 | copilot | Xóa hội thoại của người dùng (tin nhắn, giọng nói, lần gọi công cụ xóa theo dây chuyền trong copilot). Trả `done` | không | Chỉ chạy tiếp tới cùng: giao lại, rồi DLQ và báo người vận hành |
| 4 | account (vòng lặp) | Keycloak `DELETE /users/{sub}`, 204 hoặc 404 đều coi là xong (`app/modules/auth/services/demo.py:185`) | không | Chạy tiếp tới cùng: backoff 1 phút đến 1 giờ, người dùng ở trạng thái không hoạt động, không còn dữ liệu |
| 5 | account (một giao dịch) | Xóa thành viên, bỏ `used_by` của lời mời, xóa đồng ý, tùy chọn, người dùng. Saga `DONE` | không áp dụng | không áp dụng |

Hợp đồng: `DELETE /users/me` chờ saga tối đa 8 giây. `DONE` thì trả 204, dashboard không đổi. Chưa xong thì trả 202 kèm `{saga_id, status}`. Sweeper chạy mỗi 60 giây: gửi lại lệnh của saga đứng yên quá 2 phút (consumer idempotent), hoàn tác saga `REQUESTED` quá 10 phút, thử lại Keycloak. Thứ tự giữ nguyên như chú thích trong mã hôm nay: dữ liệu cục bộ trước, Keycloak sau cùng, gọi lại được. Chưa kiểm dashboard xử lý 202 thế nào (`apiFetch`).

## 8.8 Envoy

Thiết kế gateway nằm ở [target.md](../../../architecture/target.md) và được tóm ở chương 7. Phần giữ nguyên: ảnh `envoyproxy/envoy:v1.40`, cổng 11093, `jwt_authn` (RS256, `iss`, `aud`, `remote_jwks` async), `claim_to_headers`, `x-request-id`, `local_ratelimit`, không thử lại POST. Hai thay đổi so với thiết kế gốc:

| Thay đổi | Nội dung |
|---|---|
| 1. Đường dẫn | Định tuyến theo `/api/v1/*` đang dùng, không dùng `/api/core/*`. Bốn cụm core, nilm, insight, text2sql cũ gộp thành energy |
| 2. `ext_authz` | Thêm bộ lọc HTTP gọi account `/internal/authz`. Account luôn trả đủ `X-Account-Id`, `X-Home-*`, `X-Consents`, `X-User-Roles` (giá trị `none` khi rỗng), nên giá trị client tự gửi không qua được. Không dùng `request_headers_to_remove` của route cho các tiêu đề này, vì bộ định tuyến chạy sau `ext_authz` và sẽ xóa luôn giá trị tin cậy |

| Thứ tự | Khớp | Cụm | JWT | `ext_authz` | Timeout | Thử lại GET |
|---|---|---|---|---|---|---|
| 1 | tiền tố `/internal/` | không | | | | `direct_response` 404 |
| 2 | `/api/v1/health` | energy | không | không | 2 s | 1 |
| 3 | `/api/v1/homes/provinces` | energy | không | không | 5 s | 2 |
| 4 | `GET /api/v1/demo/homes` | account | không | không | 5 s | 2 |
| 5 | `/api/v1/demo/homes/{key}/guest` | account | không | không | 30 s | 0 |
| 6 | `/api/v1/users`, `/api/v1/demo` | account | có | có | 15 s | 2 |
| 7 | `/api/v1/homes/invites/`, `/homes/current/invites`, `/members`, `/membership` | account | có | có | 5 s | 2 |
| 8 | `/api/v1/homes` | energy | có | có | 15 s | 2 |
| 9 | `/api/v1/energy/stream` | energy | có | có | 0 s, `idle_timeout` 300 s | 0 |
| 10 | `/api/v1/energy`, `/expected`, `/billing`, `/insights` | energy | có | có | 15 s (đo p99 sau) | 2 |
| 11 | `/api/v1/copilot/chat` | copilot | có | có | 0 s, `idle_timeout` 150 s | 0 |
| 12 | `/api/v1/copilot` | copilot | có | có | 30 s | 2 |

Hàng 7 phải đứng trước hàng 8. `DELETE /users/me` cần timeout từ 10 giây trở lên vì saga chờ 8 giây. `idle_timeout` của chat lớn hơn 120 giây của Text2SQL. Giới hạn 20 tin mỗi phút mỗi người vẫn do copilot giữ (`app/modules/copilot/services/conversations.py:45`): `local_ratelimit` của Envoy tính theo bản sao, không theo người dùng, nên chỉ làm chốt chặn chung. Một khác biệt hành vi cần đo: hôm nay JWKS mất cho 503 `identity_provider_unavailable` (K3), sau Envoy thì lỗi lấy JWKS khi chưa có cache cho 401 từ `jwt_authn`.

## 8.9 Thứ tự chuyển

Mỗi bước kết thúc ở trạng thái xanh. Mốc xuất phát: pytest 1070 đạt, 4 bỏ qua (02/12/2026), newman 14/14, `module boundaries ok`. Cỡ: S nhỏ, M vừa, L lớn.

| # | Việc | Cỡ | Kiểm | Đáp ứng |
|---|---|---|---|---|
| 1 | Mở rộng `scripts/check_boundaries.py` bằng bản đồ service và số import chéo hiện có (khoảng 20), CI fail nếu tăng | S | in số đếm, CI xanh | nền cho M2 |
| 2 | Chuyển thành viên và lời mời sang `auth` (`HomeMember`, `HomeInvite`, `members.py`, 5 route, các `Membership*`) | M | pytest đủ, newman | nền cho M2 |
| 3 | `app/common/identity.py` dựng `Caller` và `Membership*` từ tiêu đề, sau cờ `TRUST_GATEWAY_HEADERS`. Thêm `GET /internal/authz` | M | pytest cờ tắt, mô-đun mới cờ bật | M4, B2 |
| 4 | Thêm Envoy và RabbitMQ vào compose trước monolith (một cụm). Api thôi mở 11093 | M | không token 401, token thật 200, token sửa 401, `X-Home-Id` giả không tác dụng, newman qua gateway | M4, B2 |
| 5 | `app/common/http.py` (timeout, thử lại, 503/504, breaker, bulkhead) và `/health`, nối vào các lời gọi HTTP ra ngoài hiện có | S | `httpx.MockTransport`: timeout 504, từ chối 503, 409 đi qua, breaker mở sau 5 lần | M5, B3 |
| 6 | Sự kiện trong monolith: outbox, `tb_processed_message`, sự kiện thành viên, bảng chiếu `member_ref`; thay import lười ở `members.py:138-150` bằng phát sự kiện | L | xóa thành viên thì watch và hội thoại biến mất trong 5 giây; phát hai lần một tác dụng; tin độc vào DLQ | B1 |
| 7 | Saga xóa tài khoản thay `delete_account` | M | đường thành công 204; Keycloak dừng thì 202 và sweeper hoàn tất; energy lỗi thì `COMPENSATED` và người dùng còn hoạt động; nhận mời lúc đang xóa trả 409 | M6 |
| 8 | Bỏ các lần đọc chéo còn lại (mục 8.3): recipients, `X-Home-Demo`, `X-Consents`, nhật ký gửi ra ngoài thành sự kiện, tác vụ dọn của copilot | M | số import chéo giảm; pytest | nền cho M2 |
| 9 | Chuyển công cụ dữ liệu của Wappi sang `POST /internal/tools/{name}` của energy; copilot giữ `search_documents` và vòng LLM | L | công cụ đã chuyển qua test; dừng energy mà chat vẫn 200 kèm lỗi công cụ | M2 |
| 10 | Chuyển schema: bảng account và copilot sang schema riêng, bỏ 10 khóa ngoại, tạo hai role mới | M | `pytest -m migrations`, `tests/db/test_roles.py`, role account không `SELECT` được `public.tb_home` | M2 |
| 11 | Ba điểm vào (`main_account.py`, `main_energy.py`, `main_copilot.py`), ba Dockerfile, compose theo mục 8.10, Envoy một cụm mỗi service, số import chéo về 0 | M | `docker compose up` mọi thứ khỏe; newman qua gateway | M2, M7 |
| 12 | OpenAPI mỗi service khai 4xx; tách Postman | S | mỗi `openapi-<svc>.json` có ít nhất 1 lỗi nghiệp vụ | M3 |
| 13 | CI: job pytest với service container TimescaleDB và newman trên `docker compose up` | M | một lượt GitHub Actions xanh | B4 |

Bước 1 đến 5 để lại một monolith chạy sau gateway, đủ cho M4, M5, B2, B3 nếu nhóm dừng ở đó. Bước 6 và 7 mang lại M6 và B1. Bước 10 và 11 mang lại M2. Bước 9 và bước 6 lớn nhất; dừng sau bước 8 vẫn có ba schema và sự kiện, nhưng copilot còn chạy chung tiến trình với energy. Từ bước 4, mỗi service có một người phụ trách; Envoy, broker và CI dùng chung.

## 8.10 Compose mục tiêu

| Container | Ảnh | Cổng ra ngoài |
|---|---|---|
| gateway | envoy | 11093 |
| account | `Dockerfile.account` | không |
| energy-api, insight, nilm, replay | `Dockerfile.energy` (nilm kèm `WITH_NILM=1`) | không |
| copilot | `Dockerfile.copilot` | không |
| rabbitmq | `rabbitmq:4-management` | `127.0.0.1:15672` |
| db, keycloak-db, keycloak, mailpit | giữ nguyên | như nay |
| text2sql | `include:` compose của agent | như nay |

Migration chạy một lần ở service `migrate` mà account, energy-api, copilot chờ (`service_completed_successfully`). Hôm nay api tự chạy migration.

## 8.11 Rủi ro và việc cố ý không làm

| Việc không làm | Lý do |
|---|---|
| Tách billing, insight, expect, nilm, ops khỏi energy | Giao dịch theo từng nhà, nguyên tử của checkpoint NILM, continuous aggregate |
| Postgres riêng cho mỗi service | Schema cộng role sau này có thể tách bằng `pg_dump -n` |
| Route nạp số đo qua HTTP | Chưa thiết bị nào gửi dữ liệu, replay nạp trong tiến trình |
| Đổi tên schema `ai` và `copilot_ro` | Là mô hình đọc mà agent Text2SQL phụ thuộc vào tên |
| Bộ đếm theo từng tiến trình (`members.py:34`, `demo.py:49-50`, hạn mức chat) | Giữ nguyên, đúng khi mỗi service một bản sao (đã có chú thích `shortcut:`) |

| Rủi ro | Giảm thiểu |
|---|---|
| `ext_authz` đặt account lên đường đi của mọi yêu cầu | Tra cứu có chỉ mục, `status_on_error` 503. Cùng miền lỗi với database và Keycloak hôm nay |
| Bảng chiếu `member_ref` đến muộn | Consumer cắt quyền cũng xóa watch mịn trong cùng giao dịch. Quyền lúc yêu cầu dùng tiêu đề authz, không dùng bảng chiếu |
| Xóa dữ liệu không còn là một giao dịch | Saga có trạng thái chờ và hoàn tác cho bước duy nhất làm được. Bước energy vẫn là một giao dịch |
| 1073 ca kiểm thử giả định một tiến trình và một database | Bước 3, 6, 9 nêu rõ fixture cần đổi. Chạy đủ bộ test ở mỗi bước |

Chưa kiểm: toàn bộ service insight và plans, cách `apiFetch` của dashboard xử lý 202, và repo agent Text2SQL. Timeout của billing và insight là điểm xuất phát cho tới khi đo p99.

## 8.12 Đối chiếu yêu cầu

| Mã | Đang chạy (chương 6) | Đề xuất đóng bằng bước |
|---|---|---|
| M2 (ba service, dữ liệu riêng) | Một phần | Bước 10 và 11, nền ở bước 1, 2, 8, 9 |
| M3 (OpenAPI khai 4xx) | Một phần | Bước 12 |
| M4 (API gateway) | Chưa | Bước 3 và 4 |
| M5 (timeout, thử lại, 503/504, `/health`) | Một phần | Bước 5 (và bước 4 cho phía vào) |
| M6 (luồng nhiều service có hoàn tác) | Có, qua khách demo và xóa tài khoản hiện tại | Bước 7 nâng thành saga có trạng thái chờ |
| M7 (một lệnh `compose up`) | Một phần | Bước 11 |
| B1 (hàng đợi, idempotent, DLQ) | Chưa | Bước 6 |
| B2 (JWT ở gateway) | Chưa | Bước 3 và 4 |
| B3 (breaker hoặc bulkhead) | Một phần (nghỉ 60 giây của LLM) | Bước 5 |
| B4 (CI chạy test) | Một phần | Bước 13 |

Cột giữa là trạng thái thật ngày 02/12/2026. Cột phải là kế hoạch: không ô nào trong cột phải được tính là đạt cho tới khi bước tương ứng chạy và có số liệu.
