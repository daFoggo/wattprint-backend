# 3. Thiết kế kiểm thử hộp đen

Miền đầu vào là tổng kWh ≥ 0, chia thành 5 vùng theo R1. Mỗi ngưỡng 100, 200, 400, 700 kWh là điểm kết thúc của bậc dưới; giá trị ngay sau ngưỡng là điểm bắt đầu của bậc trên. R1 ghi ngưỡng bằng kWh nguyên (bậc 2 từ 101), nên bước biên là 1 kWh. Cùng điểm đầu miền 0 kWh, ta có 9 giá trị biên; giá trị ngay ngoài miền (-1 kWh) không tạo được vì kWh là tổng số đo công tơ. Đề yêu cầu tối thiểu 2-3 Test Case, nhưng bỏ ngưỡng nào thì thiếu biên đó, nên mục này giữ đủ 9.

Điều kiện chung: hộ đang xét có công tơ chính, ngày chốt kỳ là ngày 1; kiểm thử chạy trong tháng 12/2026, nên kỳ 01/12–31/12/2026 nằm trọn trong biểu giá R1, VAT 8%. Các bước: S1 nạp số đo công tơ để tổng kWh của kỳ bằng giá trị ở cột Input; S2 thành viên của hộ gọi `GET /api/v1/billing/current`; S3 đọc `amount_before_vat`, `vat_amount`, `amount_total`.

| Test Case | Mục tiêu (biên) | Input (kWh) | Trước VAT (đ) | VAT (đ) | Tổng (đ) |
|---|---|---|---|---|---|
| TC-HD-01 | Điểm đầu miền | 0 | 0 | 0 | 0 |
| TC-HD-02 | Cuối bậc 1 | 100 | 190.100 | 15.208 | 205.308 |
| TC-HD-03 | Đầu bậc 2 | 101 | 192.389 | 15.391 | 207.780 |
| TC-HD-04 | Cuối bậc 2 | 200 | 419.000 | 33.520 | 452.520 |
| TC-HD-05 | Đầu bậc 3 | 201 | 421.894 | 33.752 | 455.646 |
| TC-HD-06 | Cuối bậc 3 | 400 | 997.800 | 79.824 | 1.077.624 |
| TC-HD-07 | Đầu bậc 4 | 401 | 1.001.256 | 80.100 | 1.081.356 |
| TC-HD-08 | Cuối bậc 4 | 700 | 2.034.600 | 162.768 | 2.197.368 |
| TC-HD-09 | Đầu bậc 5 | 701 | 2.038.444 | 163.076 | 2.201.520 |

Bảng 3.1. Test Case hộp đen tại các biên bậc; Preconditions và Steps như trên.

Expected Output tính theo R1-R4. Ví dụ TC-HD-03: 100 × 1.901 + 1 × 2.289 = 192.389 đ; VAT 192.389 × 8% = 15.391,12, làm tròn 15.391 đ. Cặp "cuối bậc n / đầu bậc n+1" chênh đúng giá một kWh của bậc n+1; chênh khác đi là ngưỡng bị lệch.
