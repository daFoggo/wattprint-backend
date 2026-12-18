# 5. Đánh giá chất lượng và đề xuất cải tiến

## 5.1. Đánh giá chất lượng Project

Đã kiểm chứng bằng chạy test:

- Tính đúng đắn và mức đáp ứng yêu cầu: cả 6 luật cho đúng mã trả về như đặc tả.
- Xử lý dữ liệu đầu vào: mã sai hoặc quá hạn trả 404, mã của nhà đang xóa trả 409 home_closing. Mã viết thường, có khoảng trắng hai đầu vẫn được nhận.
- Tình huống bất thường: chủ nhà xóa tài khoản đúng lúc có người gia nhập thì chỉ một việc thành công.

Mới nhận định qua phân tích:

- Khả năng bảo trì: mỗi quy tắc là một lệnh if riêng với một lớp ngoại lệ riêng, đọc mã là thấy thứ tự xét.
- Khả năng mở rộng: còn hạn chế khi chạy nhiều tiến trình, do bộ đếm lượt thử (mục 3.2).

## 5.2. Công cụ hỗ trợ đảm bảo chất lượng

Các công cụ em đã dùng hoặc đề xuất dùng thêm:

| Công cụ | Mục đích | Tình trạng |
|---|---|---|
| pytest | Chạy test tự động của từng dịch vụ | Đã dùng |
| GitHub Actions | Chạy kiểm tra và toàn bộ test mỗi lần đẩy code | Đã dùng |
| Ruff | Kiểm tra lỗi và định dạng mã Python | Đã dùng |
| Docker Compose | Dựng môi trường chạy và cơ sở dữ liệu test giống nhau trên mọi máy | Đã dùng |
| Git và GitHub | Quản lý mã nguồn, lịch sử thay đổi | Đã dùng |
| coverage.py | Đo độ bao phủ câu lệnh và nhánh khi chạy test | Đề xuất, chưa dùng |

Bảng 5.1. Công cụ hỗ trợ đảm bảo chất lượng.

## 5.3. Đề xuất cải tiến

Từ các hạn chế ở trên, em đề xuất ba cải tiến:

| STT | Vấn đề hiện tại | Nội dung cải tiến | Lợi ích dự kiến |
|---|---|---|---|
| 1 | Bộ đếm lượt thử nằm trong bộ nhớ, sai khi chạy nhiều tiến trình | Lưu lượt thử vào cơ sở dữ liệu dùng chung | Giới hạn 10 lần đúng ở mọi cách triển khai |
| 2 | Chưa có test gửi cùng một mã đồng thời | Viết test cho hai tài khoản gửi cùng một mã cùng lúc | Chứng minh mã chỉ dùng được một lần |
| 3 | Độ bao phủ đang đếm tay từ đồ thị dòng | Thêm coverage.py vào bước chạy test trên GitHub Actions | Thấy ngay nhánh nào chưa có test khi mã thay đổi |

Bảng 5.2. Đề xuất cải tiến.
