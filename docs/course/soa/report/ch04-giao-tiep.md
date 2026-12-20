# Chương 4. Giao tiếp giữa các service

Chương này mô tả hai kiểu giao tiếp giữa service, lớp `ServiceClient`, sự kiện qua RabbitMQ, saga xóa tài khoản, luồng tạo tài khoản khách và một lượt chat với Wappi.

## 4.1. Hai kiểu giao tiếp

Các service trao đổi với nhau theo hai kiểu, chọn theo việc bên gọi có cần câu trả lời ngay hay không.

| Kiểu | Khi nào dùng | Ví dụ trong WattPrint |
|---|---|---|
| HTTP đồng bộ qua `ServiceClient` | Bên gọi cần kết quả trước khi trả lời người dùng | `copilot` gọi công cụ ở `energy`, `notification` hỏi `account` địa chỉ email, `account` gọi `energy` khi khách mở nhà mẫu |
| Sự kiện RabbitMQ | Bên phát chỉ báo một việc đã xảy ra, bên nhận làm việc của mình sau | Thành viên rời nhà, cảnh báo mới, khách hết hạn, đề xuất của Wappi |

Bảng 4.1. Hai kiểu giao tiếp giữa service.

Lời gọi HTTP nội bộ đi thẳng giữa các container trong mạng Docker, không qua Envoy. Địa chỉ đích đọc từ biến môi trường như `ACCOUNT_URL`, `ENERGY_URL`, `NOTIFICATION_URL`, `TEXT2SQL_URL`. Bên nhận kiểm header `X-Service-Key` bằng phép so sánh thời gian hằng `hmac.compare_digest`. Route nội bộ nằm dưới `/api/v1/internal`, và Envoy trả 404 cho mọi đường dẫn này nên client bên ngoài không gọi được.

## 4.2. ServiceClient

`ServiceClient` trong `libs/wattprint_common/wattprint_common/http.py` bọc `httpx.AsyncClient`. Mọi lời gọi HTTP giữa service dùng lớp này, trừ luồng SSE từ `copilot` tới `text2sql` (mục 7.4). Nhờ vậy timeout, thử lại và cách đổi lỗi giống nhau ở mọi nơi.

| Thông số | Giá trị mặc định | Ý nghĩa |
|---|---|---|
| Timeout kết nối | 0,5 s | Đích không mở cổng thì bỏ nhanh |
| Timeout tổng | 2 s | Thời gian tối đa cho một lần thử |
| Số lần thử lại | 2 | Chỉ cho `GET` hoặc lời gọi có `Idempotency-Key` |
| Thời gian chờ giữa hai lần thử | 0,2 s × 2ⁿ | 0,2 s rồi 0,4 s |
| Circuit breaker | Mở sau 5 lần thử hỏng liên tiếp, tính cả lượt thử lại, giữ 30 s | Lúc mở trả 503 ngay, không gọi đích |
| Bulkhead | Tối đa 32 lời gọi cùng lúc tới một đích | Lời gọi thứ 33 nhận 503 ngay |

Bảng 4.2. Thông số mặc định của `ServiceClient`.

Mỗi đường gọi đặt lại thông số theo việc nó làm. Ví dụ `copilot` gọi công cụ ở `energy` với timeout tổng 30 giây và không thử lại, vì một công cụ có thể quét nhiều tháng số đo. `energy` gọi `text2sql` với timeout 120 giây vì câu hỏi dữ liệu cần mô hình ngôn ngữ sinh SQL. Bảng 5.1 liệt kê các đường gọi chính.

`ServiceClient` xử lý kết quả theo ba nhánh:

- Đích trả 2xx hoặc 4xx. Kết quả về nguyên vẹn cho bên gọi và breaker đếm lại từ 0. Một 4xx là câu trả lời nghiệp vụ hợp lệ, không phải dấu hiệu đích hỏng.
- Đích quá hạn. Sau khi hết lượt thử lại, bên gọi nhận `GatewayTimeoutError` với mã `<tên>_timeout`, ví dụ `account_timeout`. Route trả 504.
- Đích từ chối kết nối, trả 5xx hoặc breaker đang mở. Bên gọi nhận `ServiceUnavailableError` với mã `<tên>_unavailable` và header `Retry-After`. Route trả 503.

`ServiceClient` cũng chuyển tiếp header `X-Request-Id` mà Envoy gắn vào yêu cầu gốc, nên nhật ký của nhiều service cho cùng một yêu cầu có chung một mã để dò.

## 4.3. Sự kiện qua RabbitMQ

### Exchange, queue và DLQ

Bên phát gửi sự kiện vào exchange `wattprint.events` kiểu `topic`. Khóa định tuyến có dạng `<service>.<đối tượng>.<việc>`, ví dụ `account.member.removed`. Mỗi bên nhận khai queue của mình và gắn với các khóa nó cần.

| Khóa định tuyến | Bên phát | Queue nhận | Bên nhận làm gì |
|---|---|---|---|
| `account.member.changed`, `account.member.removed` | `account` | `core.energy.member`, `core.copilot.member` | `energy` xóa ngưỡng theo dõi và kế hoạch tiết kiệm của người rời nhà, hoặc chỉ các ngưỡng chi tiết khi họ bị hạ quyền xem. `copilot` xóa hội thoại của họ về nhà đó |
| `account.guest.expired` | `account` | `core.energy.guest`, `core.copilot.guest`, `notification.guest` | Ba service xóa dữ liệu của khách hết hạn |
| `energy.alert.opened` | `energy` | `copilot.proactive`, `notification.alerts` | `copilot` soạn lời nhắc chủ động, `notification` xếp email và thông báo đẩy |
| `energy.plan.checkin` | `energy` | `notification.plans` | Nhắc người dùng xem tiến độ kế hoạch tiết kiệm |
| `energy.nilm.lagging`, `copilot.feedback.negative` | `energy`, `copilot` | `notification.ops` | Báo nhóm vận hành qua Telegram |
| `copilot.proposal.ready` | `copilot` | `notification.wappi` | Thông báo đẩy khi Wappi có đề xuất mới |

Bảng 4.3. Sự kiện, bên phát và bên nhận.

Mười queue đều là quorum queue [7]. Mỗi queue có một queue lỗi tên `<queue>.dlq`, gắn qua exchange `wattprint.dlx` kiểu `direct` [8]. Một tin bị trả về quá 5 lần sẽ được RabbitMQ chuyển sang DLQ, nên một tin lỗi không chặn các tin sau nó mãi mãi. Bên nhận đặt `prefetch_count` là 1 và trả tin về bằng `reject(requeue=True)`. Nhóm đo trên RabbitMQ 4 và thấy chỉ cách trả này được tính vào số lần giao, `nack` thì không.

### Outbox

Nếu một service ghi cơ sở dữ liệu xong rồi mới gửi sự kiện, tiến trình có thể chết giữa hai bước đó và sự kiện mất. Nếu gửi trước rồi mới ghi, bên nhận có thể xử lý một việc chưa từng xảy ra. `account`, `energy` và `copilot` tránh cả hai trường hợp bằng mẫu outbox [9]:

1. Hàm `emit()` ghi sự kiện vào bảng `tb_outbox` trong cùng giao dịch với thay đổi nghiệp vụ. Hai việc cùng được lưu hoặc cùng bị hủy.
2. Một vòng chạy nền đọc các dòng chưa gửi, đẩy lên RabbitMQ với publisher confirm [10], rồi đánh dấu đã gửi.
3. Khi RabbitMQ dừng, dòng đó ở lại bảng. Vòng chạy thử lại tới khi RabbitMQ trả lời.

### Inbox

Outbox bảo đảm sự kiện được gửi ít nhất một lần, nên bên nhận có thể nhận trùng. `energy`, `copilot` và `notification` ghi mã sự kiện vào bảng `tb_processed_message` trong cùng giao dịch với việc xử lý. Sự kiện nào đã có mã trong bảng thì bỏ qua. Nhờ đó, xóa dữ liệu của khách hai lần hay xếp hai email cho cùng một cảnh báo không xảy ra.

Hình 4.1 cho thấy đường đi của một sự kiện từ bảng outbox của bên phát tới bảng inbox của bên nhận.

![Hình 4.1. Sự kiện đi từ outbox qua RabbitMQ tới inbox](img/h5-2-events.png)

## 4.4. Saga xóa tài khoản

Người dùng xóa tài khoản thì dữ liệu của họ nằm ở bốn nơi: `energy`, `copilot`, `notification` và Keycloak. Không có giao dịch nào trải qua cả bốn. `account` điều phối việc xóa bằng một saga [11] lưu trong bảng `tb_deletion_saga`.

Hình 4.2 cho thấy các trạng thái của saga và nhánh `COMPENSATED` khi `energy` từ chối.

![Hình 4.2. Các trạng thái của saga xóa tài khoản](img/h5-3-saga.png)

Saga đi qua các trạng thái `REQUESTED`, `ENERGY_ERASED`, `COPILOT_ERASED`, `NOTIFICATION_ERASED`, `IDENTITY_DELETED` rồi `DONE`. Mỗi bước gọi route xóa nội bộ của một service, kèm `Idempotency-Key` dạng `<saga_id>:<service>`. Gọi lại một bước đã xong không xóa thêm gì, nên saga có thể chạy lại bất cứ bước nào một cách an toàn.

Cùng giao dịch tạo saga, `account` tắt tài khoản. Từ lúc đó `ext_authz` từ chối mọi token cũ của người này với `409 account_deleting`. Một chỉ mục duy nhất trên bảng saga chặn hai yêu cầu xóa chạy cùng lúc. Quyền truy cập bị cắt ngay trong yêu cầu xóa, chỉ phần dọn dữ liệu chạy sau.

Yêu cầu `DELETE /users/me` chờ saga tối đa 8 giây. Xong trong thời gian đó thì trả 204. Chưa xong thì trả 202 kèm `saga_id`, và một vòng quét chạy mỗi 60 giây sẽ tiếp tục những saga đứng yên quá 120 giây. Một bước gặp lỗi mạng, timeout hay 5xx thì saga giữ nguyên trạng thái và hỏi lại ở lượt sau. Chỉ khi `energy`, bước đầu tiên, từ chối rõ ràng bằng một mã 4xx thì saga chuyển sang `COMPENSATED`. Lúc đó chưa có dữ liệu nào bị xóa, nên `account` chỉ cần bật lại tài khoản. Người dùng nhận 503 `account_delete_unavailable` và có thể thử lại sau.

Xóa tài khoản và nhận mã mời cùng lấy khóa `pg_advisory_xact_lock` theo nhà. Nhờ vậy một người không vào được nhà đúng lúc chủ nhà đang xóa nó. Họ nhận `409 home_closing`.

## 4.5. Tạo tài khoản khách

Người xem thử chọn một nhà mẫu và nhận tài khoản khách 24 giờ mà không phải đăng ký. Việc này chạm hai hệ thống là Keycloak và `account-db`, nên `account` cũng dùng các bước có hoàn tác:

1. Ghi dòng `tb_guest_provision` ở trạng thái `PROVISIONING` rồi commit, trước khi gọi Keycloak. Nếu câu trả lời của Keycloak bị mất, dòng này vẫn còn để tìm lại.
2. Tạo người dùng trong Keycloak, lấy token, tạo hồ sơ và gắn quyền xem nhà mẫu.
3. Chuyển dòng sang `ACTIVE` với hạn 24 giờ.

Bước 2 lỗi ở bất kỳ đâu thì hàm `_undo()` hủy giao dịch và xóa người dùng trong Keycloak. Không xóa được Keycloak thì dòng chuyển sang `ORPHAN`. Vòng quét định kỳ dọn các dòng `ORPHAN` và các khách quá hạn. Khi một khách hết hạn, `account` phát `account.guest.expired` trong cùng giao dịch, và ba service còn lại xóa dữ liệu của khách đó qua sự kiện.

## 4.6. Một lượt chat với Wappi

Một câu hỏi gửi Wappi đi qua nhiều service nhất trong hệ thống.

Hình 4.3 cho thấy các service mà một lượt chat đi qua.

![Hình 4.3. Một lượt chat của Wappi](img/h5-4-wappi.png)

1. Ứng dụng gọi `POST /copilot/chat` qua Envoy. `copilot` kiểm người dùng đã đồng ý cho Wappi dùng dữ liệu, rồi mở luồng SSE.
2. `copilot` gửi câu hỏi và danh sách công cụ tới mô hình ngôn ngữ. Wappi có 19 công cụ ở `energy`, trong đó 5 công cụ ghi là `create_watch`, `cancel_watch`, `start_plan`, `stop_plan` và `alert_feedback`, còn lại chỉ đọc. Ngoài ra có công cụ `query_data` hỏi `text2sql`, công cụ `search_documents` tra văn bản pháp luật trong `copilot-db`, và 4 công cụ hành động là `navigate`, `set_language`, `set_notification_preference`, `set_theme`.
3. Mô hình chọn công cụ. `copilot` gọi route nội bộ `/internal/tools/{name}` của `energy` qua `ServiceClient`, gửi kèm nhà, mức chi tiết và quyền chỉ đọc của người hỏi. Với `query_data`, `copilot` gửi tới `text2sql` một claim có chữ ký, hạn 5 phút, ghi nhà và mức chi tiết. `text2sql` lọc dữ liệu theo claim đó. Một lượt tối đa 4 vòng gọi công cụ.
4. Công cụ ghi dữ liệu trên server không chạy ngay. `copilot` tạo một thẻ đề xuất trong bảng `ai_action`, người dùng bấm xác nhận thì mới chạy. Thẻ có thể hủy. Tạo ngưỡng theo dõi và đổi tùy chọn thông báo hoàn tác được trong 24 giờ, bắt đầu kế hoạch tiết kiệm trong 10 phút. Đổi giao diện và ngôn ngữ chạy ngay trên ứng dụng, không cần xác nhận, và hoàn tác được trên ứng dụng. Lời gọi ghi mang `Idempotency-Key`, nên bấm xác nhận hai lần không tạo hai ngưỡng theo dõi.
5. Câu trả lời trả về dần qua SSE. Kết quả của hành động chạy lâu được gửi qua luồng `/copilot/actions/{action_id}/events`.

Hình 4.4 là một lượt chat trên web. Wappi gọi một công cụ đọc của `energy`, trả lời kèm nguồn số liệu và vẽ biểu đồ điện theo thiết bị từ kết quả của công cụ.

![Hình 4.4. Wappi trả lời câu hỏi về thiết bị tốn điện trên web](img/web-wappi.png)

Khi `text2sql` dừng, công cụ `query_data` báo lỗi cho mô hình và Wappi trả lời bằng các công cụ còn lại. Khi `energy` dừng, Wappi vẫn mở được danh sách hội thoại (chương 5).
