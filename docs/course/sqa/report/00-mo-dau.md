# Mở đầu

WattPrint là hệ thống theo dõi điện năng cho hộ gia đình: một công tơ đo tổng, hệ thống tách ra mức dùng của từng thiết bị và một trợ lý giải thích hóa đơn. Một nhà có nhiều người cùng xem, nên chủ nhà cấp mã mời để người thân gia nhập. Báo cáo này kiểm thử chức năng gia nhập hộ bằng mã mời. Chức năng được chọn vì kết quả phụ thuộc vào tổ hợp nhiều điều kiện (loại tài khoản, số lần đã thử, trạng thái nhà, trạng thái mã và việc đã có nhà hay chưa), và mỗi trường hợp có mã lỗi riêng ghi trong tài liệu nghiệp vụ, nên Expected Output có căn cứ.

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

Mục 1 mô tả chức năng và quy tắc nghiệp vụ. Mục 2 nêu lý do chọn hai kỹ thuật. Mục 3 lập bảng quyết định 6 luật và thiết kế 3 Test Case hộp đen; mục 4 thiết kế 2 Test Case hộp trắng. Mục 5 nhận xét phạm vi đã kiểm và phần còn lại. Báo cáo dừng ở mức thiết kế Test Case, không ghi Actual Output.
