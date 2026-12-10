# Intent: sửa các lỗi nghiệp vụ tìm thấy khi rà tài liệu

Record: không có ticket. Source: rà `docs/business` ngày 2026-12-10, đã đối chiếu lại với code.

## Vấn đề

> t muốn sửa toàn bộ những chỗ nào nghiệp vụ thiếu, sai, hợp lý dựa trên tổng kết scout của m.

## Kết quả mong muốn

Tám chỗ trong [spec.md](spec.md) chạy đúng như nghiệp vụ đã mô tả. Mỗi chỗ có test nếu có logic.

## Không làm

Người dùng đã chốt:

- Màn theo dõi tiến độ xóa tài khoản.
- Màn cho quản trị Text2SQL, luồng số đo trực tiếp và lịch sử thông báo.
- Rà lại cách tính tiền điện, quy định dữ liệu cá nhân và ngưỡng cảnh báo.

Mình đề xuất bỏ thêm:

- Giọng đọc trộn hai giọng. Đây là báo sai, code giữ một giọng cho cả lần đọc.
- `query_data` gửi `resume_id`. Đây là tính năng chưa làm, Wappi vẫn hỏi lại được.
- Ứng dụng di động Expo.
