# Sense v2 ở 15 giây

**Kết luận**  
Chưa đưa nhãn nào vào pilot. Một mô hình Random Forest học trên các cụm của 14 hộ nguồn. Cụm của hộ mới được tìm từ công suất tổng trong 14 ngày đầu. Ba hộ validation quyết định ngưỡng đặt tên. H8, H19 và H21 chỉ được đưa vào benchmark sau khi khóa ngưỡng v2. Mô hình không học lại theo thiết bị hay theo hộ. Lượt chạy hồi cứu có thể dùng tối đa 24 giờ công suất tổng tương lai trong mỗi đoạn qua bộ lọc nền 48 giờ đặt giữa.

## Tái lập

```powershell
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:TEMP 'wattprint-sense-v2-env'
uv sync --locked --python 3.14 --group dev --group nilm
uv run --no-sync python -m scripts.nilm_sense --output docs/work/2026-11-30-nilm-sense-v2/results.json
uv run --no-sync python -m pytest --noconftest -q tests/test_nilm_sense.py tests/test_nilm_fleet.py
```

Môi trường đo gồm CPython 3.14.8, NumPy 2.5.4, pandas 3.1.1, scikit-learn 1.9.1, PyTorch 2.15.0+cpu. Dữ liệu là REFIT Cleaned ở lưới gốc khoảng 8 giây, lấy trung bình lên 15 giây. Hai pipeline được chấm trên cùng bin có công tơ hợp lệ, `Issues == 0`, có đầu ra fallback và có công tơ phụ của lớp đang chấm. Các lớp trống công tơ phụ có thể vẫn tồn tại trong hộ. Fallback dùng trọng số House 2, checksum và cửa sổ đọc có trong [kết quả máy đọc](results.json). H8/H19 từng xuất hiện trong báo cáo v1 và H21 được thêm ở v2.

## Kết quả benchmark

Fleet có 185 cụm gắn nhãn nguồn. Dishwasher 4, Fridge 5, Kettle 5, Microwave 3, Unknown 167, Washing Machine 1.
Validation có 19 cụm ở H7, 16 cụm ở H18, 10 cụm ở H20. Không lớp nào đạt ít nhất 3 cụm dự đoán, precision cụm ≥ 80% và đúng ở ít nhất hai hộ.

| Lớp | Ngưỡng thử thấp nhất | Cụm được dự đoán | Cụm đúng | Hộ có dự đoán đúng |
|---|---:|---:|---:|---|
| Dishwasher | 0.45 | 0 | 0 | — |
| Fridge | 0.45 | 0 | 0 | — |
| Kettle | 0.45 | 0 | 0 | — |
| Microwave | 0.45 | 2 | 0 | — |
| Washing Machine | 0.45 | 0 | 0 | — |

| Hộ | Bin so được / đủ điều kiện | Cụm chưa định danh | Always On, kWh | Other, kWh |
|---|---:|---:|---:|---:|
| H8 | 159,255 / 159,948 | 23 | 123.14 | 396.43 |
| H19 | 128,538 / 146,151 | 23 | 78.67 | 67.23 |
| H21 | 153,246 / 153,594 | 29 | 82.93 | 251.08 |

V2 không gán tên và không phân bổ kWh vào cả năm nhãn. Trên các lớp có tải đo thật, precision của v2 không xác định do không có dự đoán ON, recall và Energy F1 bằng 0.

| Hộ | Lớp có công tơ phụ | kWh đo thật | Fallback kWh | Fallback precision ON | Fallback recall ON | Fallback Energy F1 |
|---|---|---:|---:|---:|---:|---:|
| H8 | Kettle | 13.74 | 24.81 | 0.513 | 0.920 | 0.623 |
| H8 | Microwave | 6.32 | 3.90 | 0.283 | 0.149 | 0.179 |
| H8 | Fridge | 16.11 | 23.41 | 0.445 | 0.546 | 0.450 |
| H8 | Washing Machine | 21.06 | 14.81 | 0.644 | 0.521 | 0.236 |
| H19 | Kettle | 1.74 | 2.88 | 0.572 | 0.979 | 0.602 |
| H19 | Microwave | 1.11 | 0.97 | 0.671 | 0.488 | 0.370 |
| H19 | Fridge | 22.32 | 20.77 | 0.601 | 0.700 | 0.515 |
| H19 | Washing Machine | 2.10 | 4.52 | 0.000 | 0.000 | 0.017 |
| H21 | Kettle | 3.48 | 4.95 | 0.748 | 0.936 | 0.712 |
| H21 | Fridge | 22.77 | 23.84 | 0.609 | 0.769 | 0.554 |
| H21 | Washing Machine | 3.65 | 6.98 | 0.153 | 0.272 | 0.074 |
| H21 | Dishwasher | 18.24 | 32.22 | 0.360 | 0.957 | 0.553 |

V1 cũng từ chối toàn bộ dự đoán Kettle ở H8/H19. V2 mở rộng lớp và chẩn đoán cụm trên ba hộ nhưng chưa cải thiện kết quả đặt tên. Toaster chỉ có ở benchmark v1. [Báo cáo v1](../2026-11-30-nilm-fleet/report.md).

## Chẩn đoán trước bước đặt tên

Đo trên 14 ngày đầu của H7, H18 và H20. Với mỗi sự kiện tổng, mượn công tơ phụ để kiểm xem có cạnh thiết bị tương thích. Tính tỷ lệ bin ON thật được phủ bởi các sự kiện này, gộp theo số bin. Đây là chẩn đoán độ phủ theo một quy tắc ghép nhãn có điều kiện, chưa phải recall dự đoán của mô hình.

| Bộ dò | Kettle | Microwave | Fridge | Washing Machine | Dishwasher | Ứng viên mang nhãn Unknown |
|---|---:|---:|---:|---:|---:|---:|
| v2 | 8,6% | 5,4% | 14,7% | 10,6% | 11,1% | 1.167 |
| Cho phép chu kỳ thấp từ 2 phút thay vì 4 phút | 8,6% | 5,4% | 14,7% | 10,6% | 11,1% | 1.406 |
| Nới mức cạnh xuống và sai số khi trở về nền | 10,9% | 6,8% | 17,4% | 19,3% | 11,1% | 1.530 |

Hai thử nghiệm thăm dò chỉ dùng validation. Thử nghiệm cuối hạ tỷ lệ cạnh xuống tối thiểu từ 0,65 xuống 0,45 và tăng sai số cho phép lên 0,42 đối với thang cao và 0,45 đối với thang thấp. Cả hai được giữ ngoài benchmark quyết định. Sau DBSCAN, độ phủ theo sự kiện ghép được của Fridge còn 7,2% ở H7, 9,0% ở H18 và 11,8% ở H20. Các cụm thật sự có thể đặt tên cũng hiếm. Chỉ một cụm Kettle đúng nhãn ở H7, hai cụm Fridge ở H7/H18, một Dishwasher ở H18 và một Washing Machine ở H20 trước bước phân loại.

Phiên bản trước review cho thấy vì sao cần kiểm cả thời điểm. Ở H19, ấm đun được ước lượng 1,73 kWh, gần 1,74 kWh đo thật, nhưng chỉ có 1 trên 212 bin dự đoán ON trùng với thời điểm thiết bị chạy. Số liệu này là chẩn đoán một phiên bản cũ. Nó không được dùng để chọn ngưỡng bản chốt.

## Câu hỏi tiếp theo

Giữ một mô hình fleet và cụm không nhãn theo hộ. Thử bộ dò cho tải chồng lấp hoặc chu kỳ nhiều trạng thái trước khi huấn luyện lại. Đánh giá riêng độ phủ ứng viên trên validation, rồi kiểm đặt tên trên hộ mới. Nếu có smart plug tự nguyện, dùng làm xác nhận tên và đo sai số thực tế. REFIT ở Anh và lưới 15 giây chỉ có công suất tác dụng. Kết quả chưa đo được khả năng chuyển sang hộ WattPrint ở Việt Nam.

Nguồn dữ liệu và sản phẩm tham chiếu. [REFIT data descriptor](https://doi.org/10.1038/sdata.2016.122), [Sense về phát hiện tải lặp lại](https://help.sense.com/hc/en-us/articles/115009732808-Devices-How-Sense-Detects-Devices-In-Your-Home).
