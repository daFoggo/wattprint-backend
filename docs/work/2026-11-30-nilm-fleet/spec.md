# Tách tải có thể từ chối ở hộ mới

- Thu thập sự kiện ghép cạnh tăng và cạnh giảm trên công suất tổng. Giới hạn cho tải bật/tắt rõ và sự kiện ngắn; bỏ sự kiện qua khoảng trống.
- Học phân loại và lớp chưa xác định từ các hộ nguồn có đồng hồ đo thiết bị. Chốt mức tin cậy trên hộ validation riêng.
- Sau khi đóng băng mô hình, đọc phần đầu chuỗi của hộ test bằng công suất tổng. Chỉ mở nhãn có sự kiện tin cậy lặp lại. Hai tuần quan sát không bảo đảm đủ sự kiện.
- Đo phần sau trên các hộ test không xuất hiện ở nghiên cứu REFIT 2/3/5/6. Dữ liệu nhãn của hộ test chỉ đi vào tính điểm. Dùng cùng cửa sổ và thước đo với fallback House 2. So thêm model chung chưa thích nghi để đo tác động của bước thích nghi.
- Báo kWh, energy F1, precision và recall theo mẫu ON/OFF và năng lượng trong Other. Ép tổng công suất không âm và bằng công tơ trên các bin có dữ liệu.
- Điều kiện đề xuất chạy thử: đạt precision ON tối thiểu 0,8 ở cả hai hộ test cho mỗi nhãn định công bố, có dữ liệu hoạt động thật, và không giảm energy F1 trung bình so với fallback trên các nhãn đó. Báo cả recall để thấy giá của việc từ chối. Các ngưỡng này là tiêu chí thử nghiệm, không phải cam kết sản phẩm.
- Giữ tín hiệu thấp ở Other. Không đăng ký model mới, thay dữ liệu lịch sử hay ghi vào DB từ công cụ nghiên cứu.
