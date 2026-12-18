# 5. Nhận xét và kết luận

- Đã kiểm tra: cả 9 giá trị biên của 5 bậc; 8/8 nhánh của `_tier_split`.
- Phát hiện lỗi: cặp TC-HD-02/03 (100 và 101 kWh) bắt lỗi lệch ngưỡng, ví dụ bậc 2 tính từ kWh thứ 100 thay vì 101; TC-HT-01 bắt lỗi bỏ `max` (bậc 2-5 ra kWh âm, tiền bị trừ).
- Chưa kiểm thử: kWh lẻ sát biên (100,001 kWh); kỳ có giá đổi giữa kỳ (chia ngưỡng theo ngày); VAT 10% từ 2027; hộ thiếu biểu giá (R5).
- Phù hợp: ngưỡng bậc là biên rõ ràng, Expected tính tay được; hàm ngắn, mỗi điểm quyết định một điều kiện nên phủ nhánh là đủ.
