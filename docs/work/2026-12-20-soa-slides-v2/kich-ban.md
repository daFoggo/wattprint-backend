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
| Mở đầu | 1 | Giang |
| Bài toán và kiến trúc | 2–5 | Hà |
| Giao tiếp và độ tin cậy | 6–9 | Giang |
| Kiểm chứng và demo | 10–12 | Trang |

## Từng slide

| # | Tiêu đề | Ý chính (một câu) | Hình | Chuyển sang slide sau |
| --- | --- | --- | --- | --- |
| 1 | WattPrint | Hệ thống giúp gia đình biết điện đi vào đâu, xây bằng năm service sau một cổng API. | Bìa, ảnh web và app | "Bắt đầu từ bài toán." |
| 2 | Bài toán và giải pháp | Chỉ thấy tổng, đo từng máy thì đắt; giải pháp là phần mềm trên công tơ tổng. | Ba cột bài toán như slide web, thẻ giải pháp, bốn màn sản phẩm thật | "Bốn khả năng này chia thành service thế nào?" |
| 3 | Chia service theo nghiệp vụ | Mỗi service giữ một nhóm dữ liệu và một lý do tách riêng; không service nào đọc DB của service khác. | Cổng ở trên, năm cột service, mỗi cột: lý do tách, DB | "Client không gọi thẳng năm service; mọi request vào qua một cửa." |
| 4 | API Gateway | Envoy chỉ trả lời "bạn là ai, có được vào không", còn "được làm gì" là việc của service. | Đường đi của request qua bốn bộ lọc, mã lỗi dưới mỗi bộ lọc | "Qua cổng rồi, service áp quy tắc nghiệp vụ thế nào?" |
| 5 | Quy tắc nghiệp vụ trong API | Vi phạm quy tắc trả 4xx kèm code cố định, client rẽ nhánh theo code. | Năm quy tắc nối sang mã lỗi, một ví dụ request và response | "Có quy tắc cần dữ liệu của service khác, nên service phải gọi nhau." |
| 6 | Gọi giữa các service | Mọi lời gọi có timeout và thử lại; lỗi nghiệp vụ trả nguyên, lỗi hạ tầng thành 503 hoặc 504. | account gọi energy qua ServiceClient (đường gọi dùng thông số mặc định), ba kết cục | "Nhưng nếu energy treo hẳn thì mỗi lời gọi vẫn chờ 6,6 s." |
| 7 | Circuit breaker và bulkhead | Breaker mở thì lỗi trả ngay trong 0 ms thay vì chờ 6,6 s, và tự đóng khi energy sống lại. | Biểu đồ thời gian đo thật, kết quả bulkhead | "Đó là một lời gọi. Có việc phải đi qua bốn nơi." |
| 8 | Saga xóa tài khoản | Xóa tài khoản đi qua bốn nơi; bước nào từ chối thì hoàn tác, không biết kết quả thì giữ trạng thái và làm tiếp. | Năm bước ngang, nhánh hoàn tác, nhánh chờ, số đo Keycloak treo | "Có việc không cần chờ trả lời: báo tin cho service khác." |
| 9 | Sự kiện qua RabbitMQ | Cảnh báo đi qua hàng đợi không mất, không trùng; tin hỏng vào DLQ. | Luồng outbox, exchange, queue, inbox; ba kết quả đo | "Thiết kế là vậy; giờ tắt thật từng phần để kiểm." |
| 10 | Thử nghiệm lỗi | Tắt một thành phần chỉ làm hỏng phần phụ thuộc nó, có code rõ; bản một API cũ hỏng toàn bộ. | Ma trận tắt-route, trước và sau | "Toàn bộ chạy bằng một lệnh, và đó là phần demo." |
| 11 | Triển khai, kiểm thử và demo | Một lệnh dựng 22 container; Postman và CI kiểm mỗi lần đẩy mã; demo chạy trên stack cục bộ, sáu bước. | Lệnh, ba số, sáu bước demo | Vào demo |
| 12 | Cảm ơn | | Lời cảm ơn, đường dẫn repo và demo | Hỏi đáp |

## Đối chiếu với đề

| Yêu cầu của đề | Slide |
| --- | --- |
| 1 Nghiệp vụ, ≥ 5 quy tắc | 2, 5 |
| 2 Phân rã service | 3 |
| 3 API REST, OpenAPI | 5 |
| 4 API Gateway, điểm cộng JWT | 4 |
| 5 Giao tiếp tin cậy, điểm cộng breaker, bulkhead | 6, 7 |
| 6 Luồng nhiều bước | 8 |
| 7 Container | 11 |
| 8 Kiểm thử và thử nghiệm lỗi, điểm cộng CI | 10, 11 |
| Điểm cộng RabbitMQ, DLQ | 9 |

## Sau review độc lập (Opus, 2026-12-20)

- Giữ 12 slide: đề ghi tối đa 10 slide, nhưng chủ project chốt tối đa 12 slide gồm bìa và cảm ơn.
- Slide 6 đổi ví dụ sang account gọi energy: đường copilot gọi công cụ energy đặt 30 s và không thử lại, không khớp thông số mặc định.
- Slide 8: chỉ bước energy hoàn tác. Đó là bước xóa đầu tiên; các bước sau gặp lỗi thì ghi lại và thử tiếp.
- Slide 3: text2sql "không qua cổng", vì cả copilot và energy đều gọi nó.
- Slide 7 thêm nhánh nửa mở thử hỏng thì về Mở, khớp với dòng đo bên dưới.
- Slide 11: demo dựng stack cục bộ bằng một lệnh, gọi luồng chính qua localhost:21093. Web và Android trên production chỉ là phần xem thêm.
- Slide 2 (góp ý của chủ project): trình bày bài toán rồi giải pháp như slide web. Bỏ khối vai trò, vì quyền trong nhà đã nằm ở slide 5.
