# Quyết định

| Vấn đề | Chọn | Lý do |
|---|---|---|
| Cấu trúc báo cáo | 8 chương theo mục báo cáo của đề: giới thiệu và nghiệp vụ, kiến trúc, API, giao tiếp, độ tin cậy, triển khai và kiểm thử, đánh giá, kết luận | Người chấm đối chiếu theo đề; mỗi tiêu chí chấm có một chương |
| Dẫn nguồn trong báo cáo | Chỉ tên tệp, không số dòng | Số dòng đổi theo mỗi commit; báo cáo PDF không bấm được |
| Số liệu lỗi "sau" | Đo lại ngày 18/12 bằng `fault_m7.sh` trên HEAD `7e462ce` | Số 03/12 và 09/12 cũ hơn nhiều commit; `/copilot/conversations` không còn 503 khi tắt energy |
| Số liệu breaker | Đo lại 18/12 bằng `fault_breaker.sh energy` | Cùng kết quả với 09/12, nay cùng ngày với các số khác |
| Số liệu "trước" | K1–K6 ngày 02/12 trên bản một API | Mốc duy nhất trước khi tách service |
| Font sơ đồ | Geist cho chữ, Geist Mono cho nhãn kỹ thuật, bỏ Instrument Serif | Người dùng yêu cầu; serif nghiêng hiển thị lỗi dấu tiếng Việt |
| Logo công nghệ | Simple Icons 16.40.0 (CC0) qua `logos.py`, như slide Web | Người dùng yêu cầu; giấy phép CC0 |
| Kiểm tràn chữ | `logos.py` đo bằng Chrome headless, assert 0 lỗi trước khi xong | Người dùng nhắc lỗi đè, tràn khung |
| `h5-1-breaker` và `breaker-states` trùng ý | Chỉ dùng `breaker-states` | Một ý một hình |
| Tệp HTML trùng SVG trong `img/` | Xóa | Chỉ giữ bản mới nhất, SVG là nguồn |
| Kịch bản SMTP 18/12 | Không dùng; giữ số 03/12 | `notification` trên máy này gửi qua `smtp.gmail.com` (biến `SMTP_HOST` trong `.env`), tắt Mailpit không chạm tới đường gửi. Mã hàng gửi không đổi từ 03/12 |
| Câu trả lời "0 thiết bị" của text2sql | Báo cáo chỉ ghi mã 200, không ghi số thiết bị | Script hỏi một nhà cố định; kiểm tra là tính sẵn sàng khi energy tắt, không phải nội dung |
| Thứ tự chương | Bỏ chương gateway riêng, gateway vào 2.5 | Đề đặt gateway trong phần kiến trúc; tránh lặp |
| Tài liệu tham khảo | 14 nguồn chính thức, kiểm HTTP 200 ngày 18/12 | Không bịa URL |
| Sơ đồ kiến trúc trong docx | Xoay 90° và rộng 11,5 cm cho đủ một trang | Đề yêu cầu sơ đồ một trang |
| Đầu chương | Mỗi chương sang trang mới; danh sách đánh số bắt đầu lại từ 1 | Bản Web để chương nối tiếp và danh sách chạy số liên tục |
| Test chập chờn `test_retention_tiers` | Ghi vào hạn chế, không sửa trong việc này | Mã thuộc việc away detection đang làm; sửa test ngoài phạm vi báo cáo |
| Envoy 504 trả văn bản thuần (R1) | Thêm mapper 504 `gateway_timeout` vào `envoy.yaml`, cập nhật contract test, kiểm trực tiếp | Báo cáo nói mọi lỗi có `code`; sửa hệ thống cho đúng thiết kế thay vì sửa câu chữ. Bảng 5.2 giữ số đo thật, ghi rõ 504 lúc đo còn là văn bản thuần |
| Cổng quản trị text2sql 21101 (R1) | Giữ, ghi vào báo cáo | Chỉ mở ở 127.0.0.1 trên máy lập trình, bản prod bỏ; client không đi qua cổng này |
| Tệp PDF | Không commit (`report/.gitignore`), docx là bản lưu | Như báo cáo Web |
| Nhãn tiếng Anh trên sơ đồ (R3) | Giữ | Là tên giao thức và thao tác trong mã (ROUTE, ERASE, Admin API); dịch ra làm lệch với mã |
