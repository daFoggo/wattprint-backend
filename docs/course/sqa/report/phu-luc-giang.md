# Phụ lục A. Phụ lục cá nhân: Nguyễn Trường Giang

| Mục | Nội dung |
|---|---|
| Họ tên | Nguyễn Trường Giang |
| Mã sinh viên | B23DCCC055 |
| Nhóm | Nhóm 03 |
| Project | WattPrint |
| Phần việc | Toàn bộ Project: phân tích, thiết kế, mã nguồn, tài liệu và báo cáo này |

## A.1. Test Case cá nhân

| Mục | TC-CN-01 (luật L1) |
|---|---|
| Test Objective | Khách demo không gia nhập được nhà, kể cả khi mã hợp lệ |
| Preconditions | Tài khoản khách demo G có địa chỉ `guest-3f9a1c2b7d4e@guest.wattprint.local`, chưa thử mã lần nào. Mã K7PQ2MXR9T của nhà H1 tạo 1 ngày trước, chưa dùng, H1 không đang bị xóa. |
| Input/Test Data | G, mã K7PQ2MXR9T |
| Steps | 1. Vào chế độ demo bằng tài khoản G. 2. Gửi `POST /api/v1/homes/invites/accept` với mã trên. 3. Gửi lại cùng mã bằng một tài khoản thường chưa có nhà. |
| Expected Output | Bước 2: `403 guest_cannot_join`. Bước 3: `200`, vì mã chưa bị dùng. Lượt thử của G không được tính, do kiểm tra khách demo đứng trước bộ đếm. |

Test Case này phủ luật L1, luật chưa có Test Case ở mục 3 và 4 (ngoài L3). Chọn mã hợp lệ để chắc rằng lỗi `403` đến từ loại tài khoản, không phải từ mã; bước 3 cho thấy lần bị chặn không làm mất mã của người khác.
