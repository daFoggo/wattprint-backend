# 3. Quy trình, chiến lược và kế hoạch kiểm thử

## 3.1. Quy trình kiểm thử

Các bước đã thực hiện với chức năng mã mời:

1. Đọc đặc tả và mã nguồn hàm accept_invite, rút ra 6 quy tắc ở Bảng 2.1.
2. Xác định rủi ro (Bảng 2.2) để biết trường hợp nào cần kiểm trước.
3. Lập bảng quyết định và thiết kế Test Case hộp đen.
4. Vẽ đồ thị dòng của hàm, tính V(G) và chọn các đường cơ sở.
5. Đối chiếu Test Case với bộ test tự động có sẵn, viết thêm test cho chỗ còn thiếu.
6. Chạy các test bằng pytest trên cơ sở dữ liệu test, ghi kết quả và đánh giá.

## 3.2. Chiến lược kiểm thử

Project đã có bộ test tự động chạy trên GitHub Actions, nên em không viết lại toàn bộ mà chọn 5 Test Case tiêu biểu để phân tích, đối chiếu và bổ sung.

- Chức năng ưu tiên: gia nhập bằng mã mời, vì đây là cách duy nhất để một tài khoản xem được dữ liệu của một nhà. Lỗi ở đây ảnh hưởng thẳng đến quyền riêng tư.
- Phương pháp: kiểm thử tích hợp qua API trên PostgreSQL thật. Hộp đen dùng bảng quyết định, hộp trắng dùng kiểm thử đường cơ sở trên hàm accept_invite.
- Giới hạn: bộ đếm lượt thử nằm trong bộ nhớ, nên test chỉ đúng khi dịch vụ chạy một tiến trình. Chưa kiểm hai người gửi cùng một mã cùng lúc.

## 3.3. Kế hoạch kiểm thử

Kế hoạch chia việc kiểm thử theo từng đối tượng:

| STT | Chức năng hoặc thành phần | Nội dung kiểm thử | Phương pháp | Người thực hiện |
|---|---|---|---|---|
| 1 | API gia nhập bằng mã mời | 6 luật của bảng quyết định, 5 Test Case | Hộp đen | Nguyễn Trường Giang |
| 2 | Hàm accept_invite | 9 đường cơ sở của đồ thị dòng | Hộp trắng | Nguyễn Trường Giang |
| 3 | Bộ test tự động hiện có | Đối chiếu với Test Case đã thiết kế, viết thêm test còn thiếu, chạy lại | Hộp đen và hộp trắng | Nguyễn Trường Giang |

Bảng 3.1. Kế hoạch kiểm thử.
