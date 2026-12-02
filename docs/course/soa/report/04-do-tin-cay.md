# Chương 4. Độ tin cậy và xử lý lỗi

Chương này mô tả điều gì xảy ra khi một dịch vụ ngừng hoặc chậm. Mỗi mục nêu cơ chế có trong mã, bằng chứng tệp và dòng, và cơ chế còn thiếu. Sáu kịch bản lỗi đã được đo ngày 02/12/2026 (mục 5.6, số liệu thô ở `docs/course/soa/api/fault-results.md`). Phép đo bác bỏ hai giả thuyết viết theo mã: phản hồi khi LLM từ chối (mục 4.4) và hành vi khi database mất (mục 4.9).

## 4.1 Ba loại lỗi và cách hệ thống phân biệt

| Loại | Nguyên nhân | Phản hồi cho client | Cách cài đặt |
|---|---|---|---|
| Lỗi nghiệp vụ | Người dùng làm điều quy tắc cấm (R1 đến R9) | 4xx kèm `{"detail","code"}` | Lớp con của `AppError` với `status_code` và `code` cố định (`app/common/exceptions.py:7-66`) |
| Lỗi hạ tầng | Dịch vụ phía sau không trả lời, trả lỗi, hoặc hết chỗ | 503 kèm `code` riêng | Lớp con của `ServiceUnavailableError` hoặc `ProviderError`. Lỗi mạng (`httpx.HTTPError`) được bắt tại chỗ gọi và đổi thành 503 |
| Lỗi giữa luồng SSE | Nhà cung cấp lỗi sau khi đã gửi một phần câu trả lời | Mã HTTP vẫn là 200, kết thúc bằng sự kiện `error` {code, message, reply} | `app/modules/copilot/services/chat.py`, mô tả ở mục 3.6 |

Một nguyên tắc dùng thống nhất: lỗi của người dùng không bao giờ thành 5xx, và lỗi hạ tầng không bao giờ thành 4xx. Bộ kiểm thử có các ca cho từng mã nghiệp vụ (`tests/test_members.py`, `tests/test_demo_api.py`, `tests/test_delete_account.py`, `tests/test_permissions.py`) và cho nhánh lỗi của dịch vụ ngoài (`tests/test_copilot_llm.py`, `tests/test_weather_api.py`, `tests/notification/test_sending.py`).

Điểm lệch so với đề bài: đề bài phân biệt 503 và 504. Hệ thống **không bao giờ trả 504**. Một lời gọi hết thời gian (timeout) cũng trả 503. Nguyên nhân là chưa có gateway, và api là bên gọi cuối cùng, nên api tự quyết mã. Việc đổi timeout thành 504 là thay đổi nhỏ ở các điểm bắt lỗi trong mục 4.2, chưa làm.

## 4.2 Timeout của từng lời gọi ra ngoài

![api đặt timeout cho mọi lời gọi ra ngoài: LLM 20 giây, Text2SQL 120 giây, Keycloak 5 hoặc 10 giây, OpenWeather 5 giây, Telegram 5 giây. Text2SQL là lời gọi duy nhất lỗi mà không thành 503](figures/failure-timeouts.svg)

*Hình 4.1. Timeout và kết quả khi lỗi của từng lời gọi ra ngoài.*

| Lời gọi | Timeout | Khi lỗi hoặc quá hạn | Nguồn |
|---|---|---|---|
| LLM (OpenRouter), chat | 20 giây, nối 5 giây | Thử provider kế tiếp nếu chưa trả chữ nào. Hết provider: 503 `copilot_unavailable` nếu chưa có khóa nào; nếu lỗi xảy ra khi đã mở luồng thì mã vẫn 200 và sự kiện cuối là `error` `copilot_unavailable` (đo ở K5, khóa sai: 8 lượt trên 8 đều như vậy) | `app/modules/copilot/services/llm.py:146`, `app/config.py:76` |
| Bộ lọc an toàn (guard) | 10 giây, nối 5 giây | Câu hỏi đi qua, ghi log | `app/modules/copilot/services/guard.py:45` |
| Text2SQL | 120 giây | Kết quả công cụ báo lỗi `text2sql is unreachable` hoặc `text2sql answered N`. Lượt chat vẫn trả 200. Không đổi thành 503 hay 504 | `app/modules/copilot/services/tools.py:828,833,850` |
| OpenWeather | 5 giây | 503 `weather_unavailable` | `app/modules/energy/services/weather.py:25,102` |
| Keycloak, lấy JWKS | 5 giây | 503 `identity_provider_unavailable` | `app/modules/auth/services/token.py:9`, `app/modules/auth/dependencies.py:26` |
| Keycloak quản trị (khách demo, xóa tài khoản) | 10 giây | 503 `demo_unavailable`, 503 `account_delete_unavailable` | `app/modules/auth/services/demo.py:241,259`, `app/modules/auth/services/account.py:66-73` |
| Telegram | 5 giây | Hàng gửi thử lại, không báo lỗi cho người dùng | `app/modules/notification/services/sender.py` |
| SMTP (service notification) | 20 giây | Ghi log. Gửi lại sau 1, 5, 30 phút rồi dừng (DEAD) | `app/modules/notification/services/sender.py` |

Lời gọi từ máy chủ web (Next.js) tới api đi qua hàm `apiFetch` ở `wattprint-nextjs/apps/dashboard/lib/http.ts`. Hàm này không đặt timeout (không có `AbortSignal` hay tham số timeout, kiểm bằng `grep`). Khi api không nối được, hàm ném `ApiError(503, ...)`. Khi api nhận kết nối nhưng không trả lời, yêu cầu treo theo mặc định của runtime. Đây là một lỗ hổng độ tin cậy ở phía client, ghi ở mục 4.9.

## 4.3 Thử lại và cơ chế thay thế

Đề bài yêu cầu "quy tắc thử lại" cho mọi lời gọi. Hệ thống **không có vòng thử lại** (retry loop) ở bất cứ lời gọi nào. Lý do thiết kế: hầu hết lời gọi là một phần của yêu cầu người dùng đang chờ, và các lời gọi có tác dụng phụ (tạo khách, xóa tài khoản) chưa có khóa idempotency để thử lại an toàn. Hệ thống có bốn cơ chế gần với thử lại.

| Cơ chế | Mô tả | Giới hạn | Nguồn |
|---|---|---|---|
| Chuyển provider LLM | Provider lỗi trước chữ đầu tiên thì thử provider kế tiếp theo thứ tự `COPILOT_LLM_ORDER` | Hiện chỉ cấu hình một provider (`openrouter`), nên chưa có nơi để chuyển | `app/modules/copilot/services/llm.py:92-125` |
| Nghỉ 60 giây cho provider lỗi cứng | Mã 401, 402, 403, 404, 408, 429 và 5xx đặt provider vào trạng thái nghỉ `copilot_llm_cooldown_s` = 60 giây. Các câu hỏi sau bỏ qua nó khi còn provider khác. Lỗi mềm (4xx khác) chỉ nghỉ khi provider khác trả lời được cùng yêu cầu | Trạng thái nằm trong từng tiến trình (`_down`). Nếu tất cả đều nghỉ thì vẫn thử lại tất cả. K5 đo đúng trường hợp này với một provider: mỗi lượt sau vẫn gọi OpenRouter và nhận 401, nên trạng thái nghỉ không rút ngắn gì (0,12 đến 0,34 giây là thời gian LLM từ chối) | `llm.py:28,70,102`, `app/config.py:80` |
| Lùi dần ở worker nilm | Nhà lỗi bị bỏ qua 60, 120, 240 giây, tối đa 600 giây. Các nhà khác không bị chậm | Chỉ ở worker, không ở đường yêu cầu | `app/modules/nilm/worker.py:17,42` |
| Thư gửi lại sau lỗi | Service notification thử lại sau 1, 5, 30 phút, tối đa 5 lần | Hàng chuyển DEAD sau lần thứ 5 | `app/modules/notification/services/sender.py` |

Cơ chế nghỉ 60 giây thực chất là một circuit breaker đơn giản (mở khi lỗi cứng, tự đóng sau thời gian nghỉ), nhưng không có trạng thái nửa mở và không dùng chung giữa các tiến trình. Hệ thống không có bulkhead.

## 4.4 Chat Wappi khi LLM hoặc Text2SQL lỗi

Tham khảo Hình 2.5. Trình tự thất bại của một lượt chat như sau.

| Điểm lỗi | Hệ thống làm gì | Người dùng thấy |
|---|---|---|
| Chưa có khóa LLM | Ném `CopilotUnavailableError` trước khi gọi | 503 `copilot_unavailable` |
| LLM từ chối (401, 5xx) hoặc quá 20 giây trước chữ đầu | Thử provider kế. Hết provider thì ném `copilot_unavailable`. Provider vào trạng thái nghỉ 60 giây, nhưng vì chỉ có một provider nên vẫn bị gọi lại ở lượt sau | Đã đo: mã 200, luồng kết thúc bằng sự kiện `error` {code `copilot_unavailable`, message `LLM answered 401`, `reply` rỗng}. Không lượt nào trả 503. 503 chỉ xảy ra khi chưa có khóa nào |
| LLM lỗi giữa chừng khi đã gửi chữ | Không thử lại vì một phần câu trả lời đã ra | Luồng kết thúc bằng sự kiện `error` kèm các widget công cụ đã có |
| Guard (llama-guard) lỗi | Câu hỏi đi qua, ghi log. Công cụ vẫn bị giới hạn theo nhà trong mã | Không thấy gì |
| Text2SQL không nối được | `httpx.HTTPError` bị bắt, công cụ trả `{"error": "text2sql is unreachable"}` | Mô hình nhận kết quả lỗi, giải thích bằng lời. Chat vẫn 200. Đã đo (K1, agent dừng): 5 lượt trên 5 mã 200 và `done`, `query_data` ghi `ok=false` sau 14 đến 19 ms |
| Text2SQL trả khác 200 | Công cụ trả `{"error": "text2sql answered N"}` | Như trên |
| Text2SQL treo | Chờ tối đa 120 giây rồi như "không nối được" | Đã đo (K2): `query_data` ghi 120 016 ms, cả lượt chat 127,1 giây, mã 200. Trong lúc chờ các route khác của api không bị chặn (`energy/overview` 21 mẫu, mọi mã 200, lớn nhất 0,038 giây) |
| Công cụ khác lỗi | Tùy công cụ, đa số trả kết quả lỗi cho mô hình | Mô hình giải thích |

Luồng này chỉ đọc nên không cần hoàn tác. Hai thao tác ghi duy nhất là lưu câu hỏi, câu trả lời (và lần gọi công cụ), và tạo một dòng `tb_scope_token` trước khi gọi Text2SQL. Token được commit **trước** khi gọi vì Text2SQL đọc nó từ kết nối cơ sở dữ liệu riêng (`tools.py:815`). Token hết hạn sau 5 phút và job `upkeep` xóa token hết hạn, nên lỗi giữa chừng không để lại quyền truy cập treo.

## 4.5 Luồng nhiều bước có hoàn tác: tạo khách demo

Luồng B2 đi qua api và Keycloak, gồm nhiều bước có thể hỏng giữa chừng (`app/modules/auth/services/demo.py:228-260`).

| Bước | Việc | Nếu hỏng | Trạng thái để lại |
|---|---|---|---|
| 1 | Kiểm hai bí mật có cấu hình, kiểm `X-Demo-Secret` bằng `hmac.compare_digest`, kiểm khóa nhà demo, kiểm hạn mức | 503 `demo_unavailable`, 403 `demo_forbidden`, 404 `demo_home_not_found`, 429 `demo_rate_limited` | Chưa có gì được tạo |
| 2 | Đăng nhập Keycloak bằng tài khoản dịch vụ, dọn tối đa 50 khách quá 24 giờ, đếm khách đang sống | 503 `demo_unavailable` nếu Keycloak lỗi. 503 `demo_full` nếu đã đủ 500 | Chưa có gì được tạo |
| 3 | Tạo user Keycloak với mật khẩu ngẫu nhiên không lưu | 503 `demo_unavailable` | Chưa có gì được tạo |
| 4 | Đổi mật khẩu lấy token qua client `wattprint-web`, giải mã token, tạo hồ sơ `tb_users`, gắn vai trò `viewer` vào nhà demo | Bất kỳ lỗi nào: **xóa user Keycloak vừa tạo** rồi ném lại lỗi | Không còn tài khoản mồ côi: dòng `kc.delete(sub)` ở `demo.py:255` |
| 5 | Trả token | | Khách sống 24 giờ |

Nguyên tắc hoàn tác: việc cuối cùng tạo ra là việc đầu tiên bị xóa. Khối `try/except BaseException` bao quanh bước 4 và gọi `kc.delete(sub)`, nên một lỗi ở bất kỳ phép tạo hồ sơ hay gắn nhà nào cũng không để lại tài khoản Keycloak không ai đăng nhập được. Nếu chính phép xóa hoàn tác lỗi, kết quả phụ thuộc bước hỏng. Khi hồ sơ `tb_users` đã tạo, hàm `_purge` dọn tài khoản sau 24 giờ, xóa Keycloak trước rồi mới xóa hồ sơ (`demo.py:209-225`). Khi hồ sơ chưa tạo, `_purge` không thấy dòng nào để quét nên tài khoản Keycloak mồ côi ở lại. Đây là kẽ hở nhỏ của luồng, chưa có cách dọn riêng.

## 4.6 Luồng nhiều bước có thứ tự quan trọng: xóa tài khoản

![Web gọi DELETE /users/me. api từ chối 409 nếu chủ nhà còn thành viên khác. Ngược lại api xóa dữ liệu trong database trước rồi xóa user ở Keycloak. Keycloak lỗi thì trả 503 và gọi lại được](figures/account-delete-sequence.svg)

*Hình 4.2. Xóa tài khoản qua hai service.*

Luồng B20 chạm hai kho dữ liệu: TimescaleDB và Keycloak. Không có giao dịch phân tán giữa hai kho này, nên thứ tự là quyết định thiết kế (`app/modules/auth/services/account.py:22-73`).

| Trạng thái | Điều kiện | Kết quả |
|---|---|---|
| S0 | `DEMO_ADMIN_CLIENT_SECRET` chưa đặt | 503 `account_delete_unavailable`, kiểm trước khi xóa bất cứ gì |
| S1 | Chủ nhà còn người khác trong nhà (người xem cũng tính là người khác) | 409 `home_has_members`, chưa xóa gì |
| S2 | Xóa dữ liệu cục bộ xong và commit, Keycloak trả 204 hoặc 404 | 204 |
| S3 | Dữ liệu cục bộ đã xóa, Keycloak lỗi hoặc quá 10 giây | 503 `account_delete_unavailable`. Người dùng vẫn đăng nhập được với một tài khoản trống, và gọi lại cùng yêu cầu |

Lý do chọn thứ tự "dữ liệu trước, Keycloak sau" nằm trong ghi chú của hàm: nếu xóa Keycloak trước và bước sau hỏng, dữ liệu cá nhân còn lại sau một tài khoản không đăng nhập được nữa để yêu cầu xóa lại. Thứ tự đã chọn đặt rủi ro ở phía ít hại hơn: một tài khoản trống còn đăng nhập được. Trạng thái S3 đóng vai trò tương đương trạng thái chờ (PENDING) mà đề bài nhắc tới: kết quả chưa hoàn tất, client biết (503) và gọi lại được. Hệ thống không lưu trạng thái này thành một cột hay một bảng, nó suy ra từ việc dòng `tb_users` đã mất mà Keycloak còn.

Thao tác xóa dữ liệu cục bộ gồm các bước: xóa số đo và aggregate của nhà (`erase_home_readings`), xóa các dòng không có cascade (`ai.dim_device`, `ai.dim_home`, `tb_ingest_batch`), gỡ công tơ khỏi nhà (phần cứng còn sau hộ gia đình), xóa nhà (cascade các bảng có `home_id`), cập nhật lời mời đã dùng, xóa người dùng, commit. Tất cả trong một giao dịch.

## 4.7 Ghi dữ liệu an toàn khi chạy lại

| Điểm | Cơ chế | Bằng chứng |
|---|---|---|
| Nạp số đo | `INSERT ... ON CONFLICT (series_id, ts) DO NOTHING`, ghi `rows_dup`. Nạp lại cùng tệp không đổi dữ liệu | `app/modules/ops/services/ingest.py` |
| Ghi ước lượng NILM | Upsert, lần chạy mới nhất thắng. Ghi dữ liệu và dời điểm kiểm trong cùng một giao dịch | `app/modules/nilm/services/runner.py` |
| Chạy trùng worker insight | `pg_try_advisory_lock` theo tên tác vụ | `app/modules/insight/worker.py:17-18` |
| Chạy trùng nilm cho một nhà | Khóa advisory theo nhà | `app/modules/nilm/services/runner.py:26` |
| Chạy trùng replay | Khóa trong database từ chối bản thứ hai | `docker-compose.yml:161-177` (chú thích) |
| Tạo hóa đơn | Tính lại idempotent theo (nhà, ngày bắt đầu kỳ) | `app/modules/billing/services/bill.py` |
| Chặn hai tab cùng vào nhà | Một câu `INSERT ... ON CONFLICT` duy nhất trên `user_id` | `app/modules/auth/services/demo.py:116-128` |

Đây là lớp bảo vệ tương đương "consumer idempotent" của đề bài, nhưng không có hàng đợi hay hàng đợi lỗi (DLQ). Dòng số đo không hợp lệ chỉ được đếm vào `rows_bad`, không được lưu lại để xử lý sau.

## 4.8 Kiểm sống và khởi động

| Hạng mục | Tình trạng | Bằng chứng |
|---|---|---|
| `GET /api/v1/health` của api | Có. Chạy `SELECT 1` rồi trả `{"status":"ok"}` (200). Không có `/health` ở gốc: `GET /health` trả 404 | `app/routers/health.py:9`, gọi thực tế ngày 02/12/2026 |
| Health của agent | Không có route `/health`. Docker kiểm sống bằng đọc `/openapi.json` với timeout 3 giây | `wattprint-agent/compose.yaml` |
| Healthcheck trong compose của backend | Chỉ `db` (`pg_isready`) và `keycloak-db`. Không có cho api, Keycloak, worker | `docker-compose.yml:39,57` |
| Thứ tự khởi động | api chờ `db` healthy và Keycloak đã bắt đầu. insight và nilm chờ `db` healthy và api bắt đầu (api chạy migration) | `docker-compose.yml:148-152,188-194,214-219` |
| Tự khởi động lại | `restart: unless-stopped` cho `db`, `keycloak-db`, `keycloak`, `mailpit`, `api`, `replay`, `insight`, `nilm` | `docker-compose.yml` |

Hệ quả: nếu api khởi động chưa xong migration, `insight` và `nilm` có thể truy vấn trước khi bảng tồn tại. Compose chỉ đợi api "bắt đầu", không đợi api "sẵn sàng", và vòng lặp worker xử lý lỗi bằng log và thử lại ở lượt sau (`insight/worker.py`, `nilm/worker.py`), nên hệ thống tự hồi phục nhưng ghi lỗi tạm thời vào log lúc khởi động.

## 4.9 Ma trận: một thành phần dừng thì sao

Cột "Dự kiến" là hành vi suy ra từ mã. Cột "Thử" liên kết tới kịch bản ở chương 5. Cột "Đo được" là kết quả ngày 02/12/2026. Các dòng không có kịch bản vẫn là dự kiến, chưa đo.

| Thành phần dừng hoặc chậm | Dự kiến theo mã | Thử | Đo được |
|---|---|---|---|
| Text2SQL dừng | Câu hỏi dữ liệu tự do: công cụ báo lỗi, chat 200. Các công cụ khác của Wappi vẫn chạy. Phần còn lại của hệ thống không ảnh hưởng | K1 | Đúng: chat 200, `query_data` `ok=false`, `energy/overview` 200 (0,019 giây trung vị). Agent thiếu kết nối nên `query_data` đã lỗi ngay từ trước khi dừng |
| Text2SQL treo | Một lượt công cụ chờ tối đa 120 giây | K2 | Đúng: 120,016 giây, chat 127,1 giây, các route khác không bị chặn |
| Keycloak dừng | Token đã có khóa trong bộ nhớ đệm 3600 giây có thể vẫn được kiểm. Yêu cầu cần lấy khóa mới trả 503. Đăng nhập mới, tạo khách, xóa tài khoản không làm được | K3 | Đúng một phần: token đã dùng và token chưa từng gửi tới api đều 200 (khóa cùng `kid` đã ở bộ nhớ đệm), 20 mẫu mỗi loại. Tạo khách 503 `demo_unavailable` sau 3.869 / 3.880 / 4.016 giây. Token giả có `kid` lạ (ép lấy lại khóa) 503 sau 3.913 / 4.001 / 4.019 giây. Hồi phục sau 9,6 giây |
| Keycloak treo khi xóa tài khoản | 503 sau 10 giây, dữ liệu cục bộ đã xóa, gọi lại sau khi Keycloak hồi phục thì 204 | K4 | Đúng: 503 `account_delete_unavailable` sau 10,019 giây, `tb_users` và `tb_home_member` còn 0 dòng, user Keycloak còn, gọi lại 204 (0,073 giây) |
| OpenRouter lỗi hoặc khóa sai | 503 `copilot_unavailable`, các câu sau 60 giây trả 503 ngay | K5 | Sai ở hai điểm: mã là 200 kèm sự kiện `error` chứ không phải 503, và các lượt sau vẫn gọi LLM (không nhanh hơn nhờ trạng thái nghỉ) |
| TimescaleDB dừng | Hầu hết route lỗi. Hành vi chính xác của `/api/v1/health` và của luồng SSE khi database mất chưa biết | K6 | Mọi route 500 với thân `Internal Server Error` (không phải 503, không phải JSON), mất khoảng 3,9 giây mỗi lần. `/health` cũng 500. Luồng SSE đóng im lặng. Api tự hồi phục sau 1,3 giây, ba worker thoát rồi được khởi động lại |
| OpenWeather lỗi | 503 `weather_unavailable` ở `/energy/weather`. Các route khác không ảnh hưởng | Kiểm thử đơn vị | Chưa đo: không có cách làm lỗi OpenWeather mà không đổi khóa của stack đang chạy |
| Telegram lỗi | Bỏ qua, không ảnh hưởng người dùng | Kiểm thử đơn vị (`tests/notification/test_sending.py`) | Chưa đo |
| SMTP lỗi | Thư gửi lại ở lượt chạy sau | Kiểm thử đơn vị | Chưa đo |
| replay dừng | Số đo của nhà demo ngừng. Màn hình hiển thị dữ liệu cũ, `stale_series` nhận ra series ngừng | Không thử trong đề này | Chưa đo |
| insight dừng | Hóa đơn, cảnh báo, thư không cập nhật. Các route đọc vẫn trả dữ liệu cũ | Không thử trong đề này | Chưa đo |
| nilm dừng | Danh sách thiết bị ngừng cập nhật. Job `nilm_lag` báo Telegram khi chậm hơn 20 ngày | Không thử trong đề này | Chưa đo |

## 4.10 Điểm yếu độ tin cậy đã biết

| # | Điểm yếu | Hệ quả | Hướng sửa |
|---|---|---|---|
| 1 | Không có vòng thử lại ở lời gọi nào | Lỗi thoáng qua thành lỗi cho người dùng | Thử lại có giới hạn cho lời gọi đọc (GET JWKS, thời tiết). Thêm khóa idempotency trước khi thử lại lời gọi ghi |
| 2 | Không bao giờ trả 504 | Không phân biệt "dịch vụ từ chối" với "dịch vụ quá chậm" | Bắt `httpx.TimeoutException` riêng và đổi thành 504 |
| 3 | Lỗi Text2SQL không thành 503 | Client không biết dịch vụ phía sau hỏng. Câu trả lời 200 có thể chỉ là lời xin lỗi | Thêm trường trạng thái công cụ vào sự kiện SSE |
| 4 | Web không đặt timeout cho lời gọi api | Yêu cầu treo khi api treo | Thêm `AbortSignal.timeout` ở `apiFetch` |
| 5 | Trạng thái nghỉ 60 giây nằm trong từng tiến trình | Chạy nhiều worker api thì mỗi worker học lại | Lưu trong database hoặc Redis khi chạy nhiều tiến trình |
| 6 | Hạn mức tạo khách tính theo từng tiến trình | N tiến trình cho phép gấp N lần (`demo.py:42-43`, ghi `shortcut:`) | Chuyển vào database |
| 7 | Không có healthcheck cho api và worker | Docker không biết api đã sẵn sàng | Thêm `healthcheck` gọi `/api/v1/health` |
| 8 | Không có hàng đợi lỗi | Dòng số đo hỏng chỉ được đếm | Lưu dòng hỏng vào bảng riêng |
| 9 | Mất database trả 500 thân văn bản, kể cả `/health`, và mỗi lần mất 3,9 giây (K6) | Client không phân biệt được "database mất" với lỗi mã. Không có `code` | Bắt lỗi kết nối database và đổi thành 503 `service_unavailable` có `code`. Rút ngắn thời gian chờ kết nối |
| 10 | Luồng `energy/stream` đóng im lặng khi database mất (K6) | Client không biết nên kết nối lại hay báo lỗi | Gửi sự kiện `error` trước khi đóng |
| 11 | Worker `replay`, `insight`, `nilm` thoát khi mất database (K6) | Phụ thuộc vào `restart: unless-stopped`. Nếu db chậm lâu hơn vòng khởi động lại, worker lặp lại thoát | Bắt lỗi kết nối trong vòng worker rồi thử lại sau một khoảng nghỉ |
| 12 | Trạng thái nghỉ LLM không rút ngắn lượt sau khi chỉ có một provider (K5) | Mỗi câu hỏi vẫn mất một lời gọi tới LLM đang từ chối | Bỏ qua provider đang nghỉ và trả lỗi ngay khi không còn provider khác |
