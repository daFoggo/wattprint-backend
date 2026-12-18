# 1. Tổng quan Project và cơ sở lý thuyết áp dụng

## 1.1. Giới thiệu Project

Thông tin chung của Project được tóm tắt trong bảng dưới đây.

| Mục | Nội dung |
|---|---|
| Tên Project | WattPrint - Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình |
| Nhóm | Nhóm 03 |
| Lớp | INT1416-20261-01 |
| Thành viên | Nguyễn Trường Giang, mã sinh viên B23DCCC055 |
| Mã nguồn Backend | https://github.com/daFoggo/wattprint-backend |
| Mã nguồn Web | https://github.com/daFoggo/wattprint-nextjs |
| Mã nguồn Mobile app | https://github.com/daFoggo/wattprint-expo |
| Bản demo Web | https://wattprint-dashboard.vercel.app/ |
| Phân công | Dự án cá nhân, em làm toàn bộ Project và báo cáo (chi tiết ở mục 6) |

Bảng 1.1. Thông tin chung của Project.

- Mục tiêu và bài toán: hóa đơn chỉ cho biết tổng số kWh. WattPrint cho gia đình biết điện đi vào thiết bị nào và tháng này trả bao nhiêu, không cần gắn ổ cắm đo.
- Người dùng: chủ nhà, thành viên được mời, khách xem thử nhà demo và quản trị viên.
- Chức năng chính: theo dõi điện năng, tách điện từng thiết bị (NILM), tính hóa đơn bậc thang và dự báo, cảnh báo bất thường, trợ lý Wappi, quản lý nhà và thành viên bằng mã mời.
- Công nghệ: Backend Python FastAPI gồm năm dịch vụ, PostgreSQL và TimescaleDB, Keycloak. Web Next.js và Mobile app Expo viết bằng TypeScript, chạy bằng Docker Compose.

## 1.2. Cơ sở lý thuyết áp dụng

Báo cáo chỉ dùng các kiến thức sau.

- Quy trình kiểm thử: phân tích yêu cầu và rủi ro, lập kế hoạch, thiết kế Test Case, thực thi, đánh giá kết quả. Phần 3 đi theo đúng các bước này.
- Bảng quyết định (hộp đen): điều kiện và hành động xếp thành ma trận, mỗi cột là một luật. Liệt kê điều kiện, tính số tổ hợp, rút gọn các tổ hợp cho cùng hành động, rồi điền hành động. Mỗi luật cần ít nhất một Test Case.
- Kiểm thử đường cơ sở (hộp trắng): vẽ đồ thị dòng từ mã nguồn, mỗi điều kiện con là một nút quyết định. Độ phức tạp chu trình V(G) = E - N + 2 = P + 1 (E cung, N nút, P nút quyết định) là số đường độc lập cần kiểm thử.
- Tiêu chí đánh giá: số luật và số đường cơ sở có test, kết quả Pass/Fail khi chạy.
