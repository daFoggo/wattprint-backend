# Mở đầu

WattPrint là hệ thống theo dõi điện năng cho hộ gia đình: một công tơ đo tổng, hệ thống tách ra mức dùng của từng thiết bị và một trợ lý giải thích hóa đơn. Một nhà có nhiều người cùng xem, nên chủ nhà cấp mã mời để người thân gia nhập. Báo cáo này kiểm thử chức năng gia nhập hộ bằng mã mời.

- **Lý do chọn:** kết quả do tổ hợp năm điều kiện quyết định, mỗi trường hợp có mã lỗi riêng.
- **Phần kế thừa:** quy tắc R1-R6, lấy từ tài liệu nghiệp vụ và mã nguồn của Project (Project đã có kiểm thử tự động).
- **Phần tự thiết kế:** bảng quyết định và 5 Test Case.
- **Phạm vi:** dừng ở mức thiết kế Test Case, không ghi Actual Output.
- **Phần cá nhân:** nhóm chỉ có một thành viên, người làm toàn bộ Project, nên phần cá nhân gộp vào Bảng 0.1 thay cho phụ lục riêng.
- **Bố cục:** mục 1 chức năng và quy tắc, mục 2 cơ sở chọn kỹ thuật, mục 3 hộp đen, mục 4 hộp trắng, mục 5 nhận xét.

| Mục | Nội dung |
|---|---|
| Nhóm | Nhóm 03 |
| Project | WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình |
| Thành viên | Nguyễn Trường Giang (B23DCCC055) |
| Phần việc | Toàn bộ Project (phân tích, thiết kế, mã nguồn, tài liệu) và toàn bộ báo cáo, gồm 5 Test Case ở mục 3 và 4 |
| Test Case tiêu biểu | TC-HD-01: cùng một mã, chỉ đổi C5 mà kết quả đổi từ 409 sang 200; kiểm mã không bị mất khi gia nhập thất bại |
| Chức năng được chọn | Gia nhập hộ gia đình bằng mã mời (`POST /api/v1/homes/invites/accept`) |
| Kỹ thuật | Hộp đen: bảng quyết định. Hộp trắng: phủ nhánh và điều kiện con (phủ cấp 4, kiểm thử luồng điều khiển) |

Bảng 0.1. Thông tin chung của báo cáo.
