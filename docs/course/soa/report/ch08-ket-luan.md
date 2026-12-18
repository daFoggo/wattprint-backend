# Chương 8. Kết luận

Chương này tóm tắt kết quả, bài học của nhóm và hướng phát triển tiếp.

## 8.1. Kết quả đạt được

Nhóm đã chuyển backend WattPrint từ một API duy nhất sang năm service là `account`, `energy`, `copilot`, `notification` và `text2sql`. Mỗi service có mã nguồn, `Dockerfile`, cơ sở dữ liệu và tệp OpenAPI riêng. Envoy là điểm vào duy nhất, kiểm token và hỏi quyền trước khi chuyển yêu cầu. Các service gọi nhau qua `ServiceClient` có timeout, thử lại, circuit breaker và bulkhead, và báo cho nhau qua RabbitMQ với outbox, inbox và DLQ. Việc trải qua nhiều service như xóa tài khoản và tạo tài khoản khách dùng saga và các bước có hoàn tác.

Số đo ngày 18/12/2026 cho thấy tắt một cơ sở dữ liệu hay một service chỉ làm lỗi các route cần đến nó, với mã 503 hoặc 504 thay vì 500 văn bản thuần. Sự kiện không mất khi RabbitMQ hoặc bên nhận dừng. Cả hệ thống 22 container chạy bằng một lệnh `docker compose up -d --wait`, đã qua 64 yêu cầu Postman và hơn 2 000 test tự động trên CI.

## 8.2. Bài học

- **Chia theo dữ liệu, không theo màn hình.** Giữ bốn tiến trình của `energy` trong một service tránh phải chép chuỗi số đo qua lại. Tách `copilot`, `notification` và `text2sql` có lợi rõ vì ba phần này chậm và lỗi theo cách khác phần còn lại.
- **Lỗi phải có dạng.** Thống nhất thân lỗi `{code, detail}` từ sớm, kể cả ở Envoy, giúp ứng dụng web và Android xử lý mọi lỗi bằng một nhánh mã.
- **Đo thay vì đoán.** Đo breaker trên service bị treo thật đã làm lộ lỗi ở trạng thái nửa mở. Lời gọi thử khi đó vẫn thử lại đủ ba lần. Sau khi sửa, nó giảm từ 6,6 giây xuống 2,0 giây (mục 5.5).

## 8.3. Hướng phát triển

- Chạy nhiều bản cho `account` và `energy`, bật `outlier_detection` ở Envoy và chuyển bộ đếm giới hạn tần suất vào nơi dùng chung.
- Gom log và trace về một chỗ bằng OpenTelemetry, dùng `X-Request-Id` sẵn có làm khóa nối.
- Đưa Newman và các kịch bản tắt container vào CI để kiểm độ tin cậy ở mỗi lần đẩy mã.
- Nhận số đo từ công tơ thật qua một service thu thập riêng, thay cho tiến trình `replay` đang phát lại dữ liệu mẫu.
