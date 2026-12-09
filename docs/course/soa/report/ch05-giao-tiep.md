# Chương 5. Giao tiếp giữa các service

Chương này mô tả bốn cách các service nói chuyện với nhau và với người dùng: gọi đồng bộ qua HTTP, sự kiện qua RabbitMQ, saga xóa tài khoản và chat của Wappi gọi công cụ. Quy ước viết tắt đường dẫn: `L` = `libs/wattprint_common/wattprint_common`, `A` = `services/account/account_service`, `C` = `services/copilot/copilot_service`.

## 5.1 Gọi đồng bộ: timeout, thử lại, breaker, bulkhead

Đáp ứng M5 và B3.

Mọi lời gọi HTTP giữa các service đi qua một lớp dùng chung, `ServiceClient` (`L/http.py:30`). Mỗi service được gọi (callee) có một đối tượng riêng, nên một callee chết không kéo callee khác xuống. Lớp này ghép bốn cơ chế.

| Cơ chế | Giá trị | Dòng |
|---|---|---|
| Timeout tổng cho một lời gọi, kể cả các lần thử lại | `asyncio.timeout(total)`; quá hạn thì 504 `<tên>_timeout` | `L/http.py:111,119` |
| Thử lại có giới hạn | tối đa 2 lần (3 lượt), lùi 0,2 s nhân đôi mỗi lần; chỉ `GET` hoặc lời gọi có `Idempotency-Key` | `L/http.py:43-44,103-104` |
| Breaker theo callee | mở sau 5 lỗi liên tiếp, mở 30 s, rồi cho một lượt thử (half-open) | `L/http.py:45-46,61-77` |
| Bulkhead theo callee | tối đa 32 lời gọi đồng thời, dư thì 503 ngay | `L/http.py:47,99` |

*Bảng 5.1. Bốn cơ chế bảo vệ của `ServiceClient`.*

4xx từ callee được chuyển nguyên cho người gọi và không tính là lỗi của callee (`L/http.py:3-4`). Chỉ lỗi kết nối, quá hạn và 5xx được tính vào breaker (`L/http.py:131`). Header `X-Request-Id` luôn được chuyển tiếp (`L/http.py:100`), nên một yêu cầu của người dùng theo được qua nhật ký của mọi service.

![Hình 5.1 Trạng thái breaker khi callee bị treo.](img/h5-1-breaker.png)

*Hình 5.1. Breaker đóng, mở và half-open.*

Thử lại ở hai tầng sẽ nhân số lượt gọi lên, nên chỉ một tầng làm việc đó. Envoy thử lại `GET` một lần cho khách bên ngoài (`envoy/envoy.yaml:206-212`). Các service tự thử lại với nhau trong `ServiceClient`. Hai tầng không cùng bao một lời gọi (chương 4).

### Đo bằng lỗi thật

Phép đo ngày 2026-12-09 dùng `docker pause` trên container callee (energy hoặc text2sql), gọi bằng `ServiceClient` từ container copilot, `breaker_open_s = 10`. Đây là lời gọi trực tiếp, không đi qua Envoy. `pause` làm kết nối treo tới timeout 2 s, khác `docker stop`, nên số giây chỉ đúng với trường hợp treo (`docs/course/soa/api/fault-results.md:178-183`).

| Pha | Kết quả |
|---|---|
| Callee khỏe | 200, 3 đến 19 ms |
| Pause, lời gọi 1 | 504 sau 6,6 s (3 lượt, mỗi lượt 2 s, cộng thời gian lùi) |
| Pause, lời gọi 2 | 504 sau 4,2 s (dừng thử lại khi breaker mở) |
| Pause, lời gọi 3 đến 5 | 503 sau 0 ms |
| Half-open sau 10 s, một lượt thử | 504 sau 2,0 s, rồi mở lại; lời gọi kế tiếp 503 sau 0 ms |
| Bulkhead, 10 lời gọi đồng thời, `max_concurrent = 4` | 4 lần 504 (2,0 s), 6 lần 503 (0 ms) |
| Sau `unpause` | 200, 4 đến 5 ms, breaker đóng ngay |

*Bảng 5.2. Callee bị treo (`docs/course/soa/api/fault-results.md:185-194`, cột "Sau").*

Chạy lại: `bash docs/course/soa/api/fault_breaker.sh energy` (và `text2sql`). Tôi không chạy lại lệnh này khi viết chương vì nó `pause` container của stack dùng chung; số liệu lấy từ lần đo đã ghi. Phần logic của breaker, retry và bulkhead được kiểm bằng test đơn vị. Chạy lại: `docker compose exec -T api pytest -q services/core/tests/test_http_client.py services/core/tests/test_events.py`, kết quả khi viết chương: 23 passed.

Lần đo cũ cho thấy một lỗi đã sửa. Ở image ngày 2026-12-04, lời gọi 2 vẫn thử đủ 3 lượt (6,6 s) dù breaker đã mở, và lượt half-open chờ 6,6 s. Bản sửa `04255f2` dừng thử lại khi breaker mở và cho lượt half-open không thử lại (`fault-results.md:196`).

## 5.2 Sự kiện qua RabbitMQ

Đáp ứng B1.

Khi một việc xảy ra ở service này mà service khác phải biết, service đầu phát một sự kiện. Hai yêu cầu quyết định thiết kế: không mất sự kiện khi RabbitMQ tạm chết, và không làm một việc hai lần khi sự kiện đến hai lần.

![Hình 5.2 Outbox, hàng đợi, inbox và DLQ.](img/h5-2-events.png)

*Hình 5.2. Đường đi của một sự kiện.*

- **Outbox.** `emit` ghi sự kiện vào bảng trong cùng giao dịch với thay đổi nghiệp vụ (`L/events.py:40`). Một vòng nền đọc các dòng chưa gửi bằng `FOR UPDATE SKIP LOCKED`, nên nhiều bản của service không gửi trùng (`L/events.py:91,108`). Việc gửi dùng publisher confirm và tin nhắn bền (`L/events.py:65,77`). Gửi lỗi thì dòng còn trong bảng và vòng sau thử lại.
- **Inbox.** Consumer ghi `(consumer, event_id)` vào `tb_processed_message` trong cùng giao dịch với tác dụng của handler (`L/events.py:5,217`). Sự kiện đến lần hai bị bỏ qua, nên hiệu ứng chỉ xảy ra một lần dù giao tin ít nhất một lần.
- **DLQ.** Mỗi consumer có một quorum queue với `x-delivery-limit` = 5 và một `<queue>.dlq` (`L/events.py:29,179-198`). Handler lỗi thì consumer gọi `reject(requeue=True)`; sau 6 lần giao tin trong tổng số, RabbitMQ chuyển nó sang DLQ (`L/events.py:237-241,261`). Đo trên RabbitMQ 4.4.1 cho thấy `nack(requeue=True)` không được đếm và tin nhắn lặp mãi, còn `reject(requeue=True)` thì được đếm, nên mã dùng `reject`.
- **Một tin một lúc.** `prefetch_count = 1` (`L/events.py:248`). Các consumer chạy trong vòng `_forever` có lùi tối đa 30 s, nên broker khởi động chậm không làm service sập (`C/consumers.py:59`).

Các sự kiện hiện có là `account.guest.expired` (core và copilot xóa dữ liệu của khách hết hạn) và các sự kiện thông báo do core phát cho notification. Danh sách đầy đủ ở chương 2.

Giới hạn, nói rõ:

- Giao tin ít nhất một lần, không đảm bảo thứ tự toàn cục. Handler phải chịu được sự kiện lặp và đến lệch thứ tự.
- Không đặt cờ `mandatory`: sự kiện không có hàng đợi nào gắn vào bị broker bỏ (`L/events.py:80-82`, ghi `shortcut:` trong mã).
- Việc gửi tới broker chưa được kiểm thử trên một broker thật trong phần chạy lại của chương này. Test đơn vị dùng nơi gửi giả. Đo DLQ thật nằm trong bằng chứng BE-4 (`docs/work/2026-12-09-course-docs/evidence.md`); tôi không chạy lại.

## 5.3 Saga xóa tài khoản

Đáp ứng M6.

Xóa một tài khoản chạm bốn nơi: dữ liệu năng lượng, hội thoại của Wappi, thông báo và tài khoản Keycloak. Không có giao dịch nào bao được cả bốn, nên account điều phối một saga.

![Hình 5.3 Các trạng thái của saga xóa tài khoản.](img/h5-3-saga.png)

*Hình 5.3. Saga xóa tài khoản.*

Trạng thái lưu trong `tb_deletion_saga`: `REQUESTED`, `ENERGY_ERASED`, `COPILOT_ERASED`, `NOTIFICATION_ERASED`, `IDENTITY_DELETED`, `DONE`, hoặc `COMPENSATED` (`A/models/model_deletion_saga.py:9-18`). Bảng chuyển bước ở `A/services/account.py:36-37`.

- Mỗi lời gọi sang service khác mang `Idempotency-Key: <saga_id>:<service>` (`A/services/account.py:110`). Bên nhận ghi khóa vào `tb_idempotency`, nên gọi lại không xóa hai lần.
- Energy là bước đầu và là bước duy nhất được từ chối. Nếu energy từ chối bằng một 4xx rõ ràng, chưa mất gì: saga chuyển `COMPENSATED` và tài khoản được mở lại như cũ (`A/services/account.py:121-125,231`). Trường hợp thật là chủ nhà còn thành viên khác (`home_has_members`, 409).
- Từ bước hai trở đi không hoàn lại được, nên saga chỉ tiến. Lỗi tạm thì thử lại sau.
- Trong lúc saga chạy, mọi token cũ của người dùng nhận 409 `account_deleting`.
- Chờ có giới hạn. Yêu cầu `DELETE /users/me` chờ tối đa 8 s; chưa xong thì trả 202 kèm `saga_id`, xong thì 204 (`A/routes/user.py:95-96`, `A/services/account.py:228`). Vòng quét mỗi 60 s chạy tiếp các saga treo quá 120 s (`A/services/account.py:196,214`). Với Keycloak lỗi, các lần thử cách nhau 1, 5, 15 và 60 phút (`A/services/demo.py:55`).

| | Trước khi có saga (K4) | Sau |
|---|---|---|
| `DELETE /users/me` khi Keycloak bị `pause` | 503 sau 10,0 s; dữ liệu đã mất, người dùng phải tự gọi lại | 202 kèm `saga_id` sau 8,0 s |
| Trong lúc Keycloak treo | tài khoản Keycloak còn lại | saga ở `NOTIFICATION_ERASED`; token cũ nhận 409 |
| Sau `unpause` | người dùng gọi lại, nhận 204 | saga tự đến `DONE` trong khoảng 2 phút |

*Bảng 5.3. Xóa tài khoản khi Keycloak treo (`fault-results.md:57-65,163-167`).*

Chạy lại: `bash docs/course/soa/api/fault_m7.sh keycloak` (đã ghi sẵn kịch bản K4; tôi không chạy lại vì nó `pause` Keycloak dùng chung).

## 5.4 Khách demo

Đáp ứng M6.

Người xem demo không cần đăng ký. Account tạo một người dùng Keycloak thật cho khách, tồn tại 24 giờ, nên các bước kiểm tra quyền chạy y hệt người dùng thật. Hạn mức: 500 khách, trong đó 100 khách mobile, 20 lượt tạo mỗi phút và 5 khách mỗi người xem (`A/services/demo.py:49,335,341`); vượt thì 503 `demo_full` hoặc 429 `demo_rate_limited`.

Hai hệ thống phải nhất quán: Keycloak và bảng `tb_guest_provision`. Mã ghi một dòng `PROVISIONING` trước khi gọi Keycloak (`A/models/model_guest_provision.py:8`). Gọi Keycloak lỗi thì hoàn tác. Hoàn tác cũng lỗi thì dòng thành `ORPHAN` và vòng quét xóa tiếp với lùi 1, 5, 15, 60 phút (`A/services/demo.py:236-300`). Khách hết hạn sinh sự kiện `account.guest.expired` để core và copilot dọn dữ liệu của khách (mục 5.2). Khách demo chỉ có vai trò xem trên nhà demo, và không vào được nhà thật (`guest_cannot_join`, bảng 4.2).

## 5.5 Wappi: chat gọi công cụ

Đáp ứng M5 (đường gọi đồng bộ copilot sang energy) và B3.

![Hình 5.4 Một lượt chat của Wappi.](img/h5-4-wappi.png)

*Hình 5.4. Một lượt chat của Wappi, qua SSE.*

Mô hình ngôn ngữ chỉ lập kế hoạch và diễn giải. Mọi con số đến từ công cụ.

1. Copilot chạy bộ lọc an toàn song song với vòng mô hình đầu tiên (`C/services/chat.py:349`). Bộ lọc gồm một regex chống chèn lệnh và một lời gọi LLM kiểm an toàn. Câu hỏi bị chặn thì lượt dừng, không lộ kết quả.
2. Vòng công cụ tối đa 4 lượt; sau đó mô hình phải trả lời (`C/services/chat.py:26,356,363`).
3. 15 công cụ năng lượng chạy ở energy qua `POST /internal/tools/{name}` (`C/services/tool_client.py:1,64`). Công cụ ghi mang `Idempotency-Key` và hạn 130 s vì có công cụ nhờ text2sql trả lời tối đa 120 s; không thử lại, vì thử lại một lời gọi 130 s sẽ vượt giới hạn nhàn rỗi 150 s của Envoy (`C/services/tool_client.py:20,35`).
4. Hai công cụ chạy cục bộ trong copilot: `query_data` (hỏi text2sql) và `search_documents` (tra văn bản pháp luật) (`C/services/tools.py:250,262`).
5. Kết quả công cụ bị cắt còn 6000 ký tự trước khi mô hình đọc (`C/services/chat.py:28`).
6. Một công cụ lỗi trở thành một kết quả lỗi, và chat vẫn trả lời, nói rõ là thiếu dữ liệu. Breaker của mục 5.1 chặn gọi tiếp callee đang chết.

Đo K5 (khóa nhà cung cấp LLM sai) cho thấy cả tám lượt thử trả 200 kèm sự kiện `error` trong 0,12 đến 0,47 s, không treo (`fault-results.md:70-87`). Phát hiện kèm theo: khi mọi provider đang "nghỉ", `llm.stream` vẫn gọi lại chúng, nên thời gian nghỉ 60 s không làm lượt sau nhanh hơn (`fault-results.md:87`). Chưa sửa.

Giới hạn trung thực:

- Công cụ chat không dùng giả lập: các câu trả lời có số đến từ energy thật. Giọng nói chạy qua OpenRouter; khi thiếu khóa hoặc OpenRouter lỗi, ba route giọng nói của copilot trả 503 `voice_unavailable` sau khi qua các kiểm tra (`C/routes/copilot.py`).
- Agent text2sql trên máy đo K1 đến K5 chưa đăng ký kết nối cơ sở dữ liệu, nên `query_data` ở trạng thái "trước" đã lỗi (`fault-results.md:12`). Các phép thử K1 và K2 đo đúng phần dừng và treo, không đo một câu trả lời `query_data` thành công.
- Ứng dụng Expo là một phần của hệ thống. Màn hình thanh toán và thiết bị chỉ đọc API thật; chưa chạy trên điện thoại (quyết định D25).
