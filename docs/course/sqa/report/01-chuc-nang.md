# 1. Chức năng và yêu cầu nghiệp vụ

## 1.1. Mục đích và cách hoạt động

Chủ nhà tạo một mã 10 ký tự, dùng một lần, hết hạn sau 7 ngày. Người được mời đăng nhập, nhập mã và trở thành thành viên của nhà với quyền xem theo ngày (`daily`). Hàm `accept_invite` của dịch vụ Account xử lý yêu cầu `POST /api/v1/homes/invites/accept`. Đầu vào là tài khoản đã đăng nhập và trường `code` dài 1-32 ký tự (bỏ khoảng trắng đầu cuối, viết hoa trước khi so khớp). Hệ thống xét R1 đến R5 theo thứ tự: điều kiện đầu tiên không đạt quyết định mã lỗi, đạt hết thì thực hiện R6.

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
