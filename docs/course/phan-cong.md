# Phân công nhóm

| Thành viên | Vai trò | Trang và module phụ trách | Service phụ trách | Service liên quan | Tài liệu phụ trách |
|---|---|---|---|---|---|
| Nguyễn Trường Giang<br>B23DCCC055 | Trưởng nhóm, Full-stack, AI/Data Engineer | Wappi Copilot, Tổng quan, Thống kê, Thiết bị<br>`home`, `energy`, `nilm`, `ops`, `tools` | `energy`, `copilot`, `text2sql` | `account`: đăng nhập và quyền xem nhà | Soát lại toàn bộ tài liệu và cung cấp số liệu kỹ thuật |
| Lê Thị Hà<br>B23DCCC056 | Full-stack, Tester | Hóa đơn, Cài đặt<br>`billing` | `account` | `energy`: module `billing` và thông tin nhà<br>`notification`: tùy chọn thông báo ở trang Cài đặt | Bài toán và nghiệp vụ<br>Luồng nghiệp vụ và sequence<br>Thiết kế kiến trúc: sơ đồ, bảng service và dữ liệu<br>Báo cáo môn Web<br>Slide<br>Khai báo việc dùng AI<br>Bìa báo cáo |
| Nguyễn Thị Quỳnh Trang<br>B23DCCC160 | Full-stack, Tester, trưởng kiểm thử | Cảnh báo, Kế hoạch tiết kiệm<br>`insight`, `expect` | `notification` | `energy`: module `insight` và `expect`<br>`copilot`: Wappi đề xuất kế hoạch tiết kiệm | Thiết kế API<br>Độ tin cậy và xử lý lỗi<br>Triển khai và kiểm thử<br>Đánh giá và hạn chế<br>Phụ lục<br>Hướng dẫn sử dụng<br>README chung |

- Service phụ trách: người đó trả lời sâu khi vấn đáp về thiết kế, mã và đánh đổi.
- Service liên quan: người đó hiểu API và dữ liệu mà các trang của mình gọi.
- `billing`, `insight` và `expect` nằm trong mã của service `energy`. `account` và `notification` có container và database riêng.
- Hà và Trang viết toàn bộ tài liệu. Giang soát lại trước khi nộp.
- Mỗi người có commit thật trong phần của mình, để lịch sử git khớp bảng.
