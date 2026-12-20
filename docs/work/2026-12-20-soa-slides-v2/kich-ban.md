# Kịch bản slide bảo vệ SOA (bản 2)

## Vì sao làm lại

Bản 1 xếp slide theo bảng yêu cầu của đề: tiêu đề nhỏ ghi "Yêu cầu N", mỗi slide nhồi sơ đồ, bảng, thẻ và chú thích. Người nghe không biết nhìn vào đâu, người nói không có mạch để nối các slide.

Bản 2 kể theo một mạch: bài toán, rồi đi theo một request từ ngoài vào trong, rồi đến lúc có sự cố, rồi đến bằng chứng.

## Nguyên tắc

- Mỗi slide một ý, nói được bằng một câu (cột "Ý chính" bên dưới). Mỗi slide chỉ có một hình chính, tối đa thêm một thẻ kết luận.
- Tiêu đề nhỏ ghi phần của câu chuyện (Bài toán, Kiến trúc, Giao tiếp, Kiểm chứng), không ghi số yêu cầu. Việc đối chiếu với đề nằm trong ghi chú của người nói.
- Câu cuối của mỗi slide dẫn sang slide sau.
- Tối đa 12 slide, gồm bìa và slide cảm ơn. Nền sáng, không có khối tối màu.
- Số liệu lấy từ báo cáo và tệp đo trong `docs/course/soa/api`.

## Phân vai

Chia theo đoạn của câu chuyện để chỉ đổi người nói ba lần. Câu hỏi vấn đáp vẫn do người phụ trách service đó trả lời (xem `demo-runbook.md` mục 7).

| Đoạn | Slide | Người nói |
| --- | --- | --- |
| Mở đầu, bài toán, công nghệ | 1–3 | Giang |
| Kiến trúc và phối hợp giữa service | 4–8 | Hà |
| Sự kiện, kiểm chứng và demo | 9–12 | Trang |

## Từng slide

| # | Tiêu đề | Ý chính (một câu) | Hình | Chuyển sang slide sau |
| --- | --- | --- | --- | --- |
| 1 | WattPrint | Hệ thống giúp gia đình biết điện đi vào đâu, xây bằng năm service sau một cổng API. | Bìa, ảnh web và app | "Bắt đầu từ bài toán." |
| 2 | Bài toán và giải pháp | Chỉ thấy tổng, đo từng máy thì đắt; giải pháp là phần mềm trên công tơ tổng (NILM). | Ba cột bài toán như slide web, thẻ giải pháp, bốn màn sản phẩm thật | "Để làm bốn việc này, nhóm dùng công nghệ nào." |
| 3 | Tech stack | Python/FastAPI cho service; Envoy, Keycloak, RabbitMQ cho hạ tầng; mỗi service một database. | Bốn cột công nghệ có phiên bản, dải client | "Các khối này ghép thành kiến trúc thế nào." |
| 4 | Kiến trúc tổng thể | Client qua một cổng tới năm service, mỗi service một DB; text2sql chỉ gọi nội bộ; sự kiện qua RabbitMQ. | Sơ đồ toàn hệ thống, vì sao tách từ một API, ranh giới kiểm bằng CI | "Mọi request qua Envoy, nên vào cổng trước." |
| 5 | API Gateway | Cổng xác định bạn là ai, thuộc nhà nào; được làm gì là việc của service. | Đường đi của request qua bốn bộ lọc, mã lỗi dưới mỗi bộ lọc | "Qua cổng rồi, service áp quy tắc nghiệp vụ thế nào?" |
| 6 | Quy tắc nghiệp vụ trong API | Vi phạm quy tắc trả 4xx kèm code cố định, client rẽ nhánh theo code. | Năm quy tắc nối sang mã lỗi, một ví dụ request và response | "Có quy tắc cần dữ liệu của service khác, nên service phải gọi nhau." |
| 7 | Gọi giữa các service | Mọi lời gọi qua ServiceClient: timeout, thử lại, breaker, bulkhead; breaker mở thì lỗi trả trong 0 ms thay vì 6,6 s. | Chuỗi cơ chế, ba kết cục, biểu đồ đo thật, kết quả bulkhead | "Đó là một lời gọi. Có việc phải đi qua bốn nơi." |
| 8 | Saga xóa tài khoản | account điều phối (orchestration); chỉ bước đầu hoàn tác được, không biết kết quả thì giữ trạng thái và làm tiếp. | Sáu bước ngang, nhánh hoàn tác, nhánh chờ, số đo Keycloak treo | "Có việc không cần chờ trả lời: báo tin cho service khác." |
| 9 | Sự kiện qua RabbitMQ | Giao ít nhất một lần, inbox bỏ bản trùng; tin hỏng vào DLQ. | Luồng outbox, exchange, queue, inbox; ba kết quả đo | "Thiết kế là vậy; giờ tắt thật từng phần để kiểm." |
| 10 | Thử nghiệm lỗi | Kết luận trước: bản một API hỏng toàn bộ, bản năm service chỉ hỏng phần phụ thuộc, có code rõ. | Trước và sau, rồi ma trận tắt-route có chú giải màu | "Toàn bộ chạy bằng một lệnh, và đó là phần demo." |
| 11 | Triển khai, kiểm thử và demo | Một lệnh dựng 22 container; Postman và CI (1 638 + 398 test) kiểm mỗi lần đẩy mã; demo sáu bước trên stack cục bộ. | Lệnh, ba số, sáu bước demo | Vào demo |
| 12 | Cảm ơn | | Lời cảm ơn, đường dẫn, phân công | Hỏi đáp |

## Đối chiếu với đề

| Yêu cầu của đề | Slide |
| --- | --- |
| 1 Nghiệp vụ, ≥ 5 quy tắc | 2, 6 |
| 2 Phân rã service | 4 |
| 3 API REST, OpenAPI | 6 |
| 4 API Gateway, điểm cộng JWT | 5 |
| 5 Giao tiếp tin cậy, điểm cộng breaker, bulkhead | 7 |
| 6 Luồng nhiều bước | 8 |
| 7 Container | 3, 11 |
| 8 Kiểm thử và thử nghiệm lỗi, điểm cộng CI | 10, 11 |
| Điểm cộng RabbitMQ, DLQ | 9 |

## Sau review độc lập (Opus, 2026-12-20)

- (Số slide trong mục này theo bản trước khi sắp lại.) Giữ 12 slide: đề ghi tối đa 10 slide, nhưng chủ project chốt tối đa 12 slide gồm bìa và cảm ơn.
- Slide 6 đổi ví dụ sang account gọi energy: đường copilot gọi công cụ energy đặt 30 s và không thử lại, không khớp thông số mặc định.
- Slide 8: chỉ bước energy hoàn tác. Đó là bước xóa đầu tiên; các bước sau gặp lỗi thì ghi lại và thử tiếp.
- Slide 3: text2sql "không qua cổng", vì cả copilot và energy đều gọi nó.
- Slide 7 thêm nhánh nửa mở thử hỏng thì về Mở, khớp với dòng đo bên dưới.
- Slide 11: demo dựng stack cục bộ bằng một lệnh, gọi luồng chính qua localhost:21093. Web và Android trên production chỉ là phần xem thêm.
- Slide 2 (góp ý của chủ project): trình bày bài toán rồi giải pháp như slide web. Bỏ khối vai trò, vì quyền trong nhà đã nằm ở slide 5.

## Sau review đọc nguội (Opus, chỉ xem ảnh, 2026-12-20)

Chủ project hỏi: giảng viên chưa biết dự án có đọc hiểu slide mà không cần người nói không. Reviewer chỉ xem 12 ảnh. Sắp lại trong 12 slide:

- Thêm slide Tech stack (3), phiên bản lấy từ `uv.lock` và `docker-compose.yml`.
- Slide chia service thành Kiến trúc tổng thể (4): đủ client, Keycloak, RabbitMQ, đường gọi nội bộ tới text2sql, lý do tách từ một API.
- Gộp "Gọi giữa các service" và "Circuit breaker" (7): cơ chế ở trên, số đo ở dưới. Hết mâu thuẫn "2 s" với "6,6 s" vì ghi rõ 2 s mỗi lần thử, ba lần thử.
- Định nghĩa NILM và Wappi ở slide 2; gateway có chú giải nét đứt, nét liền và X-Service-Key; saga ghi orchestration; sự kiện ghi at-least-once kèm inbox thay cho "đúng 1 lần"; slide 10 đưa kết luận lên trước, thêm chú giải màu; tách số test 1 638 + 398; slide cảm ơn có phân công.
- Phân vai đổi lại: Giang 1–3, Hà 4–8, Trang 9–12.

## Đọc nguội lần 2 (7,5/10) và lần sửa cuối

Đã sửa các điểm reviewer đánh dấu MUST, đều đối chiếu với code:

- Slide 4: chú thích nét đứt là gọi đồng bộ qua ServiceClient; account còn gọi energy, copilot, notification.
- Slide 7: số đo ghi rõ là copilot gọi thẳng, không qua cổng; bulkhead đo với 4 (thật 32), breaker mở 10 s (thật 30 s). Pha bulkhead của `fault_breaker.py` đặt `retries=0`, nên mỗi lời gọi chỉ thử một lần, hết giờ sau 2,0 s.
- Slide 10: fail-closed khi tắt account là chủ ý. `/homes/provinces` là danh mục trong hồ sơ nhà của energy (`services/core/app/modules/home/routes/home.py`), route công khai, Envoy chờ tối đa 5 s.
- Slide 5: chú thích mã account từ chối ở ext_authz (403 `inactive_user`, 409 `account_deleting`).
- Slide 11: 22 container = 5 service, 4 worker, 7 kho dữ liệu, Envoy, Keycloak, RabbitMQ, Mailpit, 2 job khởi tạo (`docker compose config --services`).
- Ghi chú người nói có sẵn câu trả lời cho các câu reviewer đoán thầy sẽ hỏi: saga trả 503 khi energy từ chối (luật người dùng đã kiểm trước, đây là lỗi phía hệ thống), 202 sau 8 s (`saga_wait_s`), 6,6 s so với timeout của cổng (route của account 10–20 s), account là điểm lỗi đơn do chọn fail-closed.


## Đọc nguội lần 3 (7/10) và lần sửa cuối

Lần 3 không còn lỗi hiển thị hay số liệu lệch; còn thuật ngữ và vài chỗ nối giữa slide. Đã sửa, đối chiếu với code:

- Slide 3: thêm dấu cho httpx (mũi tên request/response, httpx không có logo trong simple-icons) và logo Postman (simple-icons 16.40.0). Hai tệp nằm trong `docs/course/soa/slides/img/tech`, không sửa bộ asset dùng chung của wattprint-nextjs.
- Slide 9: vẽ bước relay (`drain_outbox` trong `libs/wattprint_common/wattprint_common/events.py`) giữa energy và exchange.
- Slide 8: chỉ bước xóa đầu tiên (energy) hoàn tác; "Xong" trả 204 nếu xong trong 8 s (`saga_wait_s = 8.0`), quá 8 s trả 202 kèm saga_id; số đo saga 03/12 trên account đã tách ngày 02/12 (git log của `services/account`).
- Slide 4: account giữ thành viên và quyền, energy giữ số đo và hồ sơ nhà; text2sql ghi "câu hỏi → SQL".
- Slide 5: client gọi `/internal`, `/docs` nhận 404 tại cổng; service gọi nhau kèm X-Service-Key.
- Slide 7: bên gọi đổi thành copilot cho khớp số đo; bulkhead "32 cùng lúc".
- Slide 11: kê tên 4 worker và phần còn lại của 22 container.
