# NILM cho hộ mới

Huấn luyện chung trên dữ liệu công khai có nhãn. Dùng công suất tổng của hộ mới để học các sự kiện lặp lại, rồi tách các tải có bằng chứng đủ chắc. Mục đích là giảm nhu cầu huấn luyện có nhãn riêng cho từng hộ.

WattPrint suy luận trên lưới 15 giây. Mốc đối chứng là model House 2 trong cấu hình fallback. Thử trước trên ấm đun và máy nướng bánh vì có nhiều hộ REFIT có nhãn và tín hiệu bật/tắt rõ. Các lớp khác chưa được chứng minh bằng lượt thử này.

Giữ kết quả nghiên cứu ở chế độ ngoại tuyến. Chỉ đề xuất bật cho hộ mới khi đo trên các hộ chưa dùng để fit hoặc chọn ngưỡng. Yêu cầu phát triển từ đầu tới khi có kết quả là căn cứ cho các quyết định thử nghiệm có thể đảo ngược trong đợt này.
