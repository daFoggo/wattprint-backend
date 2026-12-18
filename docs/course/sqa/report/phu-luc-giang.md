# Phụ lục A. Phụ lục cá nhân: Nguyễn Trường Giang

| Mục | Nội dung |
|---|---|
| Họ tên | Nguyễn Trường Giang |
| Mã sinh viên | B23DCCC055 |
| Nhóm | Nhóm 03 |
| Project | WattPrint |
| Phần việc | Toàn bộ Project: phân tích, thiết kế, mã nguồn, tài liệu và báo cáo này |

## A.1. Test Case cá nhân

Hai Test Case phủ hai luật của bảng 3.1 chưa có ở mục 3 và 4: L1 và L3.

| Mục | TC-CN-01 (L1) | TC-CN-02 (L3) |
|---|---|---|
| Test Objective | Khách demo không gia nhập được, kể cả khi mã hợp lệ | Không gia nhập được nhà đang bị xóa |
| Preconditions | Khách demo G (`guest-3f9a1c2b7d4e@guest.wattprint.local`), chưa thử mã. Mã K7PQ2MXR9T của H1 tạo 1 ngày trước, chưa dùng. | Chủ nhà duy nhất của H3 tạo mã P8RW5KX2MZ, rồi gửi yêu cầu xóa tài khoản và nhận `202` (saga xóa còn chạy). F chưa có nhà, chưa thử mã. |
| Input/Test Data | G, K7PQ2MXR9T | F, P8RW5KX2MZ |
| Steps | 1. Gửi yêu cầu bằng G. 2. Một tài khoản thường chưa có nhà gửi lại cùng mã. | Gửi yêu cầu bằng F. |
| Expected Output | Bước 1: `403 guest_cannot_join`, lượt thử của G không được tính. Bước 2: `200`, mã chưa bị dùng. | `409 home_closing`; F vẫn chưa có nhà, mã chưa bị dùng. |

TC-CN-01 dùng mã hợp lệ để chắc lỗi `403` đến từ loại tài khoản; lượt thử không được tính vì kiểm tra khách demo đứng trước bộ đếm. TC-CN-02 dựa trên tài liệu 01-NV-10: trong lúc chủ nhà duy nhất đang bị xóa, mã của nhà trả `409 home_closing`. Kiểm tra này đứng trước bước dùng mã, nên mã vẫn còn nếu việc xóa được hoàn tác.
