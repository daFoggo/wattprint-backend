# Chương 4. Thiết kế API và gateway

Chương này trả lời hai câu hỏi. Mỗi service công bố giao diện gì và từ chối yêu cầu sai theo nghiệp vụ như thế nào. Gateway Envoy chặn gì trước khi yêu cầu tới service. Quy ước viết tắt đường dẫn: `A` = `services/account/account_service`, `C` = `services/copilot/copilot_service`, `E` = `services/core/app`, `L` = `libs/wattprint_common/wattprint_common`, `T` = `services/text2sql/text2sql_service`.

## 4.1 Mô hình REST và tệp OpenAPI của từng service

Đáp ứng M3.

Năm service đều theo cùng một quy ước. Đường dẫn bắt đầu bằng `/api/v1`, danh từ chỉ tài nguyên (`/homes/current/members`, `/users/me/consents/{purpose}`), động từ HTTP chỉ hành động: `GET` đọc, `POST` tạo hoặc khởi động, `PUT` thay thế, `PATCH` sửa một phần, `DELETE` xóa. Thân yêu cầu và thân trả lời là JSON, trừ hai luồng SSE (`/energy/stream`, `/copilot/chat`). Mỗi service tự sinh tệp OpenAPI 3.1 từ FastAPI. Script `services/core/scripts/export_openapi.py` ghi cả năm tệp vào `docs/course/soa/api/openapi-*.json`.

Bảng 4.1 đếm lại từ chính năm tệp đó, không tính `/health`.

| Service | Operation | Operation có khai 4xx | Mã 4xx đã khai (số operation) |
|---|---|---|---|
| account | 18 | 17 | 400 (2), 401 (13), 403 (14), 404 (9), 409 (3), 422 (8), 429 (3) |
| energy (`services/core`) | 30 | 29 | 401 (29), 403 (9), 404 (29), 409 (2), 422 (14) |
| copilot | 10 | 10 | 401 (10), 403 (4), 404 (10), 413 (1), 422 (8), 429 (4) |
| notification | 4 | 4 | 401 (4), 409 (1), 422 (2) |
| text2sql | 63 | 63 | 400 (28), 401 (63), 404 (61), 409 (47), 422 (63) |

*Bảng 4.1. Số operation và mã 4xx trong OpenAPI của từng service (đếm ngày 2026-12-09).*

Chạy lại: `uv run python docs/course/soa/api/count_openapi.py` (script đếm viết cho báo cáo này, đã chạy, ra đúng các dòng trên).

Ba điểm cần đọc kèm bảng.

- Hai operation không khai 4xx là hai route công khai chỉ đọc: `GET /api/v1/demo/homes` (account) và `GET /api/v1/homes/provinces` (energy). Chúng không có thân yêu cầu và không cần danh tính, nên không có gì để từ chối.
- text2sql có 63 operation vì nó chứa cả cấu hình agent (kết nối CSDL, từ điển dữ liệu, metric). Service này không có route nào trong Envoy; chỉ copilot và energy gọi nó bằng khóa dịch vụ (`T/main.py:42-45`). Vì vậy 401 của text2sql là "khóa dịch vụ sai", khác nghĩa với 401 của bốn service còn lại ("token sai").
- Giọng nói của copilot chạy qua OpenRouter (STT `microsoft/mai-transcribe-2.5`, TTS `microsoft/mai-voice-2.1-flash`, kèm `provider: {zdr: true, data_collection: "deny"}`). Ba route `/copilot/voice/transcribe`, `/copilot/voice/speak` và `/copilot/messages/{id}/speech` dùng chung đồng ý `wappi` với chat và chung hạn mức 60 lượt mỗi phút mỗi người; khi thiếu khóa OpenRouter hoặc OpenRouter lỗi, route trả 503 `voice_unavailable` sau các kiểm tra (đăng nhập, đồng ý, hạn mức, kiểu và cỡ tệp). `transcribe` nhận `audio/wav`, `audio/ogg`, `audio/mp4`, `audio/mpeg` và trả 422 `audio_type_unsupported` cho webm (`services/copilot/copilot_service/routes/copilot.py`, `services/voice.py`). Cả ba nằm trong 10 operation.

Mọi lỗi của service có cùng một thân `{"detail": ..., "code": ...}`. Lớp `AppError` mang `status_code`, `code`, `message` (`L/exceptions.py:14-31`), bộ xử lý ghi ra JSON (`L/exceptions.py:114-117`), và mô hình `ErrorBody` (`L/exceptions.py:76-78`) là thứ OpenAPI dùng để mô tả thân lỗi. Hàm `errors(...)` nhận các cặp `{mã HTTP: "mã lỗi, mã lỗi"}` và dựng `responses=` của route (`L/exceptions.py:106-111`). Nhờ đó tệp OpenAPI liệt kê chính xác chuỗi `code` mà client có thể nhận, không chỉ số 4xx. Ví dụ route chat của copilot khai `403 consent_required`, `404 conversation_not_found`, `429 copilot_rate_limited` (`C/routes/copilot.py:54`).

## 4.2 Lỗi 4xx theo nghiệp vụ

Đáp ứng M3 (≥1 endpoint trả 4xx theo nghiệp vụ) và chuẩn bị cho M1 ở chương 2.

Service không dùng 4xx chung chung. Mỗi quy tắc nghiệp vụ có một lớp ngoại lệ, một mã HTTP và một `code` riêng. Bảng 4.2 liệt kê mười một lỗi, mỗi dòng trỏ tới nơi nó được ném và nơi nó được khai tên.

| Quy tắc bị vi phạm | HTTP, `code` | Nơi ném | Nơi khai lớp lỗi |
|---|---|---|---|
| Một người chỉ vào một nhà | 409 `already_has_home` | `A/services/members.py:112` | `A/utils/exceptions.py:131` |
| Mã mời hết hạn hoặc sai | 404 `invite_invalid` | `A/services/members.py:98` | `A/utils/exceptions.py:126` |
| Thử mã mời quá nhiều | 429 `invite_rate_limited` | `A/services/members.py:67` | `A/utils/exceptions.py:141` |
| Khách demo không vào nhà | 403 `guest_cannot_join` | `A/services/members.py:60` | `A/utils/exceptions.py:121` |
| Không phải chủ nhà mà mời hoặc sửa | 403 `home_owner_required` | `A/services/members.py:43`, `E/modules/home/services/home.py:41,88` | `A/utils/exceptions.py:106` |
| Nhà demo không nhận thành viên | 403 `demo_home_read_only` | `A/services/members.py:49`, `E/modules/home/services/home.py:90` | `A/utils/exceptions.py:111` |
| Người xem ghi vào nhà | 403 `home_read_only` | `E/modules/home/dependencies.py:50` | `E/modules/home/utils/exceptions.py:32` |
| Thành viên mức `daily` xem số mịn hơn ngày | 403 `detail_restricted` | `E/modules/home/dependencies.py:60` | `E/modules/home/utils/exceptions.py:37` |
| Chủ nhà còn người khác mà xóa tài khoản | 409 `home_has_members` | `A/services/account.py:76` | `A/utils/exceptions.py:40` |
| Quá 500 khách demo, hoặc 100 khách mobile | 503 `demo_full` | `A/services/demo.py:335,341` | `A/utils/exceptions.py:90` |
| Chưa đồng ý gửi dữ liệu ra AI | 403 `consent_required` | `L/outbound.py:86` | `L/outbound.py:35-37` |

*Bảng 4.2. Lỗi 4xx theo quy tắc nghiệp vụ (trích; đủ chín quy tắc ở chương 2).*

Cách chọn mã HTTP theo một nguyên tắc: 401 là không biết bạn là ai, 403 là biết bạn nhưng bạn không được phép, 404 là tài nguyên không có hoặc không được tiết lộ, 409 là trạng thái hiện tại không cho phép thao tác, 422 là dữ liệu gửi lên sai dạng, 429 là gọi quá nhanh (kèm `Retry-After`, ví dụ `A/services/members.py:67`, `A/services/demo.py:72`). Hai mã `invite_invalid` dùng 404 chứ không dùng 403 để người thử mã không biết một mã sai là do hết hạn hay chưa từng tồn tại.

Có hai nhóm mã 5xx khác 4xx. Khi service A gọi service B mà B chết hoặc chậm, A trả 503 `<tên>_unavailable` hoặc 504 `<tên>_timeout` (`L/http.py:22-27`, `L/http.py:118-124`). Route nào gọi service khác thì khai thêm hai mã đó bằng `upstream(...)` (`L/exceptions.py:97-103`). Khi database mất, mọi route trả 503 `database_unavailable` kèm `Retry-After` (`L/exceptions.py:137,144`). Chương 5 mô tả cơ chế phía sau.

## 4.3 Envoy: cổng duy nhất, chỉ định tuyến và áp chính sách

Đáp ứng M4 và B2.

### Vì sao là cổng duy nhất

Trong `docker-compose.yml`, bốn service HTTP chỉ `expose` cổng 11093 trong mạng nội bộ của compose (`docker-compose.yml:296,349,388,433`). Chỉ service `envoy` publish cổng ra máy chủ (`docker-compose.yml:506-512`). Envoy có bốn cluster nghiệp vụ là `api` (energy), `account`, `notification`, `copilot` và một cluster tới Keycloak để lấy JWKS (`envoy/envoy.yaml:216-257`). Không có cluster nào tới text2sql, nên từ bên ngoài không thể gọi nó. Địa chỉ upstream của Envoy viết cứng trong tệp cấu hình, không đọc từ biến môi trường. Đó là một giới hạn đã biết (mục 4.4).

### Thứ tự các lớp kiểm tra

Một yêu cầu đi qua bốn bộ lọc theo đúng thứ tự khai báo:

1. `local_ratelimit`: một thùng token cho cả gateway, 2000 yêu cầu mỗi giây (`envoy/envoy.yaml:50-56`). Đây là mức trần cho cả hệ thống, không phải giới hạn theo người dùng, vì BFF của web che địa chỉ IP thật (ghi chú ở `envoy/envoy.yaml:49`).
2. `jwt_authn`: kiểm chữ ký bằng JWKS của Keycloak, kiểm `iss` và `aud`, chỉ chấp nhận token ở header `Authorization: Bearer` (không nhận `?access_token=`). JWKS được nhớ 3600 giây (`envoy/envoy.yaml:57-77`). Payload đã xác minh được chuyển tiếp trong header `x-jwt-payload` (`envoy/envoy.yaml:65-68`).
3. `ext_authz`: gọi `GET/POST ... /api/v1/internal/authz/<đường dẫn gốc>` của account, tối đa 2 giây, kèm `x-service-key` (`envoy/envoy.yaml:78-89`). Account đọc `x-jwt-payload`, kiểm `typ=Bearer` và `azp`, tạo hồ sơ người dùng nếu lần đầu, rồi trả 200 cùng các header danh tính: `x-account-id`, `x-home-id`, `x-home-role`, `x-home-detail`, `x-home-demo`, `x-home-owner`, `x-consents`, `x-user-roles` (`A/routes/internal.py:34-49,70-98`).
4. `router`: chọn cluster và áp timeout, thử lại theo từng route (`envoy/envoy.yaml:106,121-214`).

Việc chia đôi `jwt_authn` và `ext_authz` có lý do. Envoy làm tốt phần mật mã (chữ ký, hạn, người cấp) và không cần gọi mạng cho mỗi yêu cầu. Phần cần đọc database (người dùng có bị khóa không, thuộc nhà nào, đã đồng ý gì) thuộc về account, nơi giữ dữ liệu đó. `ext_authz` đọc đúng payload mà `jwt_authn` đã xác minh, không tự phân tích lại chữ ký (`A/routes/internal.py:34-38`).

![Hình 4.1 Đường đi của một request có token qua Envoy. Hai nhánh lỗi nằm trong khung ALT.](img/h4-1-request-path.png)

*Hình 4.1. Đường đi của một request có token qua Envoy.*

### Service chỉ tin danh tính do gateway ghi

Service đích không tự đọc token. Nó đọc các header `x-account-id`, `x-home-*` chỉ khi cấu hình `trust_gateway_headers` bật và yêu cầu mang đúng `x-gateway-key` (`L/identity.py:35-40`). Envoy ghi đè `x-gateway-key` lên mọi yêu cầu đi vào upstream (`envoy/envoy.yaml:115-117`). Ở các route công khai, Envoy xóa các header danh tính mà client có thể giả (`envoy/envoy.yaml:132`). Cũng vì vậy một lời gọi thẳng vào service, không qua Envoy, không mang được danh tính giả.

### Fail-closed

`ext_authz` đặt `failure_mode_allow: false` và `status_on_error: ServiceUnavailable` (`envoy/envoy.yaml:82,84`). Nếu account chết hoặc không trả lời trong 2 giây thì yêu cầu bị từ chối với 503, không bao giờ được thả qua. Phép đo ngày 2026-12-03 sau khi tách service, dừng container account: `GET /energy/overview`, `/users/me`, `/notifications`, `/copilot/conversations` đều trả 503 trong khoảng 0,003 giây, còn `GET /health` và `GET /homes/provinces` (route công khai) vẫn trả 200 (`docs/course/soa/api/fault-results.md:127-136`).

Chạy lại: `bash docs/course/soa/api/fault_m7.sh account`. Tôi không chạy lại lệnh này khi viết chương, vì nó dừng container account của stack dev đang dùng chung; số liệu lấy từ lần đo đã ghi trong `fault-results.md`.

Hệ quả có chủ ý: account là điểm chết duy nhất của mọi route cần đăng nhập. Đổi lại, không có trường hợp một người đã bị khóa hoặc đang bị xóa tài khoản còn gọi được API vì gateway không hỏi được account. Kịch bản demo tắt service vì thế chọn energy hoặc text2sql, không chọn account.

### Route công khai và route bị chặn

Sáu mục route tắt cả `jwt_authn` lẫn `ext_authz` (`typed_per_filter_config: *public`):

| Route | Lý do công khai | Dòng |
|---|---|---|
| `GET /api/v1/health` | kiểm sống | `envoy/envoy.yaml:123-132` |
| `GET /api/v1/homes/provinces` | danh sách tỉnh cho form đăng ký | `envoy/envoy.yaml:133-136` |
| `GET /api/v1/demo/homes` | danh sách nhà demo cho khách | `envoy/envoy.yaml:137-140` |
| `POST /api/v1/demo/homes/{key}/guest`, `.../guest/mobile` | tạo khách demo (chưa có token) | `envoy/envoy.yaml:141-144` |
| `POST /api/v1/demo/guest/refresh`, `.../logout` | khách đổi hoặc hủy phiên; account tự kiểm refresh token | `envoy/envoy.yaml:145-149` |
| `OPTIONS` mọi đường dẫn | preflight CORS không mang token | `envoy/envoy.yaml:154-158` |

*Bảng 4.3. Các route không cần token.*

Hai nhóm đường dẫn không bao giờ ra khỏi hệ thống. `/docs`, `/redoc`, `/openapi.json` trả 404 từ Envoy (`envoy/envoy.yaml:150-153`), và mọi đường dẫn dưới `/api/v1/internal` trả 404 (`envoy/envoy.yaml:159-162`). Router nội bộ của các service cũng đặt `include_in_schema=False` nên không có trong OpenAPI (`A/routes/internal.py:27`). Envoy chuẩn hóa đường dẫn trước khi khớp route (`normalize_path`, `merge_slashes`, `UNESCAPE_AND_FORWARD`), để `//docs` hay `%2F` không né được quy tắc (`envoy/envoy.yaml:37-40`).

### Gateway không chứa quy tắc nghiệp vụ

Tôi đọc toàn bộ `envoy/envoy.yaml` (257 dòng) và chỉ thấy bốn loại chính sách: xác thực (JWT, `ext_authz`), định tuyến theo đường dẫn và phương thức, giới hạn tải (token bucket toàn cục, `circuit_breakers` mỗi cluster ở `envoy/envoy.yaml:222-224`), và timeout hoặc thử lại. Không có điều kiện nào dựa trên nội dung nghiệp vụ như vai trò trong nhà, mức chi tiết hay đồng ý dữ liệu. Những kiểm tra đó nằm trong service: ví dụ `home_read_only` và `detail_restricted` ở `E/modules/home/dependencies.py:50,60`, `consent_required` ở `L/outbound.py:86`. Account chỉ *cung cấp* thông tin cho gateway (vai trò, mức chi tiết, đồng ý) qua header; việc quyết định từ chối vẫn thuộc service sở hữu quy tắc.

### Timeout và thử lại theo route

| Nhóm route | Cluster | Timeout | Thử lại | Dòng |
|---|---|---|---|---|
| Mặc định, `GET` | `api` | 15 s | 1 lần: `connect-failure,refused-stream,reset` | `envoy/envoy.yaml:206-212` |
| Mặc định, ghi | `api` | 15 s | không | `envoy/envoy.yaml:213-214` |
| `DELETE /homes/current/history` | `api` | 120 s | không | `envoy/envoy.yaml:203-205` |
| `/users`, `/demo`, mời và thành viên | `account` | 15 s | `GET` 1 lần | `envoy/envoy.yaml:182-190` |
| `/notifications`, `/users/me/preferences` | `notification` | 5 s | `GET` 1 lần | `envoy/envoy.yaml:163-181` |
| `/copilot/chat` | `copilot` | không giới hạn tổng, nhàn rỗi 150 s | không | `envoy/envoy.yaml:194-195` |
| `/energy/stream` | `api` | không giới hạn tổng, nhàn rỗi 300 s | không | `envoy/envoy.yaml:192-193` |

*Bảng 4.4. Timeout và thử lại tại gateway (trích).*

Gateway chỉ thử lại `GET` và chỉ một lần. Service gọi nhau tự thử lại ở tầng của chúng; ghi chú trong cấu hình nói rõ "không thử lại ở cả hai tầng" (`envoy/envoy.yaml:206`).

### Kiểm chứng trên stack đang chạy

Tôi gọi vào Envoy của stack dev (`localhost:21093`, `docker-compose.yml:512`) ngày 2026-12-09:

| Yêu cầu | Kết quả |
|---|---|
| `GET /api/v1/health` | 200 `{"status":"ok"}` |
| `GET /docs`, `GET /openapi.json` | 404 |
| `GET /api/v1/internal/authz/x` | 404 |
| `GET /api/v1/users/me` không token | 401 `{"code":"invalid_credentials","detail":"Could not validate credentials"}` |
| `GET /api/v1/energy/overview` không token | 401, cùng thân |
| `GET /api/v1/users/me` với `Authorization: Bearer abc.def.ghi` | 401, cùng thân |
| `GET /api/v1/users/me` với header giả `x-account-id: 1`, không token | 401, cùng thân |

*Bảng 4.5. Kiểm tay ở gateway (không cần tài khoản).*

Chạy lại: `curl -s -w " [%{http_code}]" http://localhost:21093/api/v1/users/me` và các đường dẫn khác trong bảng, khi stack dev đang chạy (`docker compose up -d`).

Thân 401 do gateway sinh có cùng dạng `{code, detail}` với lỗi của service (`envoy/envoy.yaml:18-32`), nên client chỉ phải xử lý một dạng lỗi. Bản `requirement-map.md` hiện ghi dạng `{code, message}` cho lỗi của gateway; thực tế Envoy trả `detail`, như bảng trên.

## 4.4 Giới hạn của phần gateway

- Account là điểm chết duy nhất của mọi route cần đăng nhập (mục 4.3). Chưa có bộ nhớ đệm quyết định `ext_authz` ở Envoy.
- Địa chỉ upstream viết cứng trong `envoy/envoy.yaml:216-257`. Đổi tên service hoặc cổng thì phải sửa tệp này. Compose chỉ điền được các giá trị `__KEYCLOAK_ISSUER__`, `__GATEWAY_KEY__`... bằng `sed` (`envoy/envoy.yaml:1-2`).
- Envoy không dùng `outlier_detection` vì mỗi cluster chỉ có một host: ở chế độ panic Envoy vẫn gửi tới host bị loại, và loại host đó sẽ cắt cả API 30 giây (`envoy/envoy.yaml:225-227`). Breaker theo từng đích nằm trong thư viện dùng chung (chương 5).
- Tôi chưa đo hành vi của `jwt_authn` khi Keycloak dừng và JWKS hết hạn nhớ (3600 s); phép đo K3 trong `fault-results.md` thuộc bản cũ chưa có Envoy.
- Ba route giọng nói của copilot trả 503 `voice_unavailable` khi thiếu khóa OpenRouter hoặc OpenRouter lỗi (mục 4.1).

