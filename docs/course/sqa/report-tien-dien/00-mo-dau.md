# Mở đầu

WattPrint là hệ thống theo dõi điện năng cho hộ gia đình: một công tơ đo tổng, hệ thống tách ra mức dùng của từng thiết bị và một trợ lý giải thích hóa đơn. Báo cáo này kiểm thử chức năng tính tiền điện theo bậc thang. Chức năng được chọn vì quy tắc lấy từ biểu giá điện sinh hoạt của Bộ Công Thương, nên Expected Output tính tay được, và các ngưỡng bậc là giá trị biên rõ ràng.

Nhóm chỉ có một thành viên, người đã làm toàn bộ Project, nên phần cá nhân được gộp vào báo cáo này thay cho phụ lục riêng. Bảng 0.1 tóm tắt thông tin chung và phần việc.

| Mục | Nội dung |
|---|---|
| Nhóm | Nhóm 03 |
| Project | WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình |
| Thành viên | Nguyễn Trường Giang (B23DCCC055) |
| Phần việc | Toàn bộ Project (phân tích, thiết kế, mã nguồn, tài liệu); toàn bộ báo cáo, gồm 11 Test Case ở mục 3 và 4. Test Case tiêu biểu: cặp TC-HD-02/03 (100 và 101 kWh), chọn để kiểm ngưỡng bậc 1 sang bậc 2 |
| Chức năng được chọn | Tính tiền điện kỳ hiện tại theo bậc thang (`GET /api/v1/billing/current`) |
| Kỹ thuật hộp đen | Phân tích giá trị biên |
| Kỹ thuật hộp trắng | Phủ nhánh (phủ cấp 2, kiểm thử luồng điều khiển) |

Bảng 0.1. Thông tin chung của báo cáo.

Mục 1 mô tả chức năng và quy tắc nghiệp vụ. Mục 2 nêu lý do chọn hai kỹ thuật. Mục 3 thiết kế 9 Test Case hộp đen tại các biên bậc; mục 4 thiết kế 2 Test Case hộp trắng. Mục 5 nhận xét phạm vi đã kiểm và phần còn lại. Báo cáo dừng ở mức thiết kế Test Case, không ghi Actual Output.
