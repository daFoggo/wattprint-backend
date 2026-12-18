# Mở đầu

WattPrint là hệ thống theo dõi điện năng cho hộ gia đình: một công tơ đo tổng, hệ thống tách ra mức dùng của từng thiết bị và một trợ lý giải thích hóa đơn. Một nhà có nhiều người cùng xem, nên chủ nhà cấp mã mời để người thân gia nhập. Báo cáo này kiểm thử chức năng gia nhập hộ bằng mã mời. Chức năng được chọn vì kết quả do tổ hợp năm điều kiện quyết định và mỗi trường hợp có mã lỗi riêng. Quy tắc R1-R6 kế thừa từ tài liệu nghiệp vụ và mã nguồn của Project, nơi đã có kiểm thử tự động; bảng quyết định và 5 Test Case là phần báo cáo tự thiết kế.

Nhóm chỉ có một thành viên, người đã làm toàn bộ Project, nên phần cá nhân được gộp vào báo cáo này thay cho phụ lục riêng. Bảng 0.1 tóm tắt thông tin chung và phần việc.

| Mục | Nội dung |
|---|---|
| Nhóm | Nhóm 03 |
| Project | WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình |
| Thành viên | Nguyễn Trường Giang (B23DCCC055) |
| Phần việc | Toàn bộ Project (phân tích, thiết kế, mã nguồn, tài liệu); toàn bộ báo cáo, gồm 5 Test Case ở mục 3 và 4. Test Case tiêu biểu: TC-HD-01, chọn để so luật 5 với luật 6 và kiểm mã không bị dùng mất khi gia nhập thất bại |
| Chức năng được chọn | Gia nhập hộ gia đình bằng mã mời (`POST /api/v1/homes/invites/accept`) |
| Kỹ thuật hộp đen | Bảng quyết định |
| Kỹ thuật hộp trắng | Phủ nhánh và điều kiện con (phủ cấp 4, kiểm thử luồng điều khiển) |

Bảng 0.1. Thông tin chung của báo cáo.

Mục 1 mô tả chức năng và quy tắc, mục 2 lý do chọn hai kỹ thuật, mục 3 bảng quyết định và 3 Test Case hộp đen, mục 4 hai Test Case hộp trắng, mục 5 nhận xét. Báo cáo dừng ở mức thiết kế Test Case, không ghi Actual Output.
