# 1. Chức năng và yêu cầu nghiệp vụ

## 1.1. Mục đích và cách hoạt động

Chủ nhà tạo mã mời; người được mời nhập mã để trở thành thành viên của nhà.

- **Mã mời:** 10 ký tự, dùng một lần, hết hạn sau 7 ngày.
- **Đầu vào:** tài khoản đã đăng nhập và trường `code` dài 1-32 ký tự (bỏ khoảng trắng đầu cuối, viết hoa trước khi so khớp).
- **Xử lý:** hàm `accept_invite` của dịch vụ Account nhận `POST /api/v1/homes/invites/accept`, xét lần lượt R1-R5 (Bảng 1.1).
- **Đầu ra:** hợp lệ thì thành thành viên, quyền xem theo ngày (`daily`); không thì trả mã lỗi của quy tắc chặn.

## 1.2. Quy tắc nghiệp vụ

| Mã | Quy tắc và kết quả |
|---|---|
| R1 | Khách demo (địa chỉ `@guest.wattprint.local`) không được gia nhập: `403 guest_cannot_join`. |
| R2 | Mỗi tài khoản thử tối đa 10 lần trong 15 phút; lần thứ 11 trả `429 invite_rate_limited`, `Retry-After: 900`. Lượt cũ hơn 15 phút không còn được tính. Giả định: Account chạy một tiến trình. |
| R3 | Nhà đang bị xóa (chủ nhà duy nhất đang xóa tài khoản): `409 home_closing`. |
| R4 | Mã sai, đã dùng, hoặc quá 7 ngày kể từ lúc tạo: `404 invite_invalid`. |
| R5 | Tài khoản đã là chủ hoặc thành viên của một nhà: `409 already_has_home`, mã vẫn chưa bị dùng. |
| R6 | Hợp lệ: tài khoản thành member mức `daily`, mã bị đánh dấu đã dùng, người đang xem nhà demo (`viewer`) được chuyển sang nhà mới. Trả `200` và hồ sơ nhà. |

Bảng 1.1. Quy tắc nghiệp vụ, theo tài liệu 01-NV-10, 02-NV-03, 02-NV-04 của Project và mã nguồn.
