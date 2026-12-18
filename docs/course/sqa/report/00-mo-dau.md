# Mở đầu

WattPrint là hệ thống theo dõi điện năng cho hộ gia đình: một công tơ đo tổng, hệ thống tách ra mức dùng của từng thiết bị và một trợ lý giải thích hóa đơn. Một nhà có nhiều người cùng xem, nên chủ nhà cấp mã mời để người thân gia nhập. Báo cáo này kiểm thử chức năng gia nhập hộ bằng mã mời. Chức năng được chọn vì kết quả phụ thuộc vào tổ hợp nhiều điều kiện (loại tài khoản, số lần đã thử, trạng thái mã và trạng thái nhà), và mỗi trường hợp có mã lỗi riêng ghi trong tài liệu nghiệp vụ, nên Expected Output có căn cứ.

Bảng 0.1 tóm tắt thông tin chung của báo cáo.

| Mục | Nội dung |
|---|---|
| Nhóm | Nhóm 03 |
| Project | WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình |
| Thành viên | Nguyễn Trường Giang (B23DCCC055), thực hiện toàn bộ Project và báo cáo |
| Chức năng được chọn | Gia nhập hộ gia đình bằng mã mời (`POST /api/v1/homes/invites/accept`) |
| Kỹ thuật hộp đen | Bảng quyết định |
| Kỹ thuật hộp trắng | Kiểm thử nhánh và điều kiện |

Bảng 0.1. Thông tin chung của báo cáo.

Mục 1 mô tả chức năng và quy tắc nghiệp vụ. Mục 2 nêu lý do chọn hai kỹ thuật. Mục 3 và mục 4 thiết kế Test Case hộp đen và hộp trắng. Mục 5 nhận xét phạm vi đã kiểm và phần còn lại. Báo cáo dừng ở mức thiết kế Test Case, không ghi Actual Output.
