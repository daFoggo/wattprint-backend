# 1. Chức năng và yêu cầu nghiệp vụ

## 1.1. Mục đích và cách hoạt động

Thành viên của hộ mở trang Hóa đơn để xem tiền điện ước tính của kỳ đang chạy. Dịch vụ Core cộng kWh của công tơ chính từ ngày chốt kỳ, áp giá bậc thang rồi cộng VAT. Hàm `_tier_split` trong `billing/services/bill.py` chia số kWh vào các bậc và tính tiền từng bậc. Đầu vào là tổng kWh của kỳ (số thập phân, không âm); đầu ra là tiền trước VAT, tiền VAT và tổng tiền.

## 1.2. Quy tắc nghiệp vụ

| Mã | Quy tắc và kết quả |
|---|---|
| R1 | Biểu giá điện sinh hoạt trong dữ liệu Project (theo QĐ 2892/QĐ-BCT), áp dụng từ 01/11/2026, 5 bậc (đồng/kWh, chưa VAT): bậc 1 từ 0 đến 100 kWh giá 1.901; bậc 2 từ 101 đến 200 giá 2.289; bậc 3 từ 201 đến 400 giá 2.894; bậc 4 từ 401 đến 700 giá 3.456; bậc 5 từ 701 trở lên giá 3.844. |
| R2 | Lũy tiến: mỗi bậc chỉ tính phần kWh nằm trong bậc đó, ví dụ bậc 2 tính phần kWh x với 100 < x ≤ 200; bậc 5 không có trần. |
| R3 | Tiền từng bậc làm tròn đến đồng; tiền trước VAT là tổng các bậc. |
| R4 | VAT 8% với kỳ trước 01/01/2027, làm tròn đến đồng; tổng tiền = trước VAT + VAT. |
| R5 | Hộ không có biểu giá cho kỳ: `404 tariff_not_found`. |

Bảng 1.1. Quy tắc nghiệp vụ, theo tài liệu 04-NV-01 của Project, QĐ 2892/QĐ-BCT và mã nguồn.
