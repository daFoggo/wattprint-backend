# WattPrint NILM fleet ở 15 giây

**Quyết định cuối cho pilot tự nhận diện trên lưới 15 giây**  
Chưa duyệt lớp nào. Bản v3 phát hiện tải chồng nhau tốt hơn ở bước sinh ứng viên và học được một số chữ ký hữu ích. Chất lượng không duy trì ở đủ số hộ độc lập. Bản chấm áp dụng một mô hình Random Forest fleet, 14 ngày quan sát công suất tổng theo hộ và ngưỡng xác định trên REFIT. Không có mô hình riêng theo thiết bị hoặc theo hộ.

## Phát hiện và huấn luyện

- Ghép cạnh tăng/giảm theo độ lớn và thời lượng, mỗi cạnh dùng một lần. Giữ được các khoảng hoạt động của nhiều tải chồng nhau. Một cặp công tơ phụ chỉ được dùng làm nhãn khi ghép một-một; nhãn xung đột trở thành Unknown. Always On dùng thống kê lịch sử, tránh cửa sổ đặt giữa như v2.
- So sánh ba phương án trên REFIT. Nhãn cấp cụm DBSCAN chỉ cho 10 cụm mang nhãn thiết bị. Dùng nhãn cấp sự kiện tăng số mẫu, nhưng DBSCAN nối các chữ ký sát nhau thành cụm lớn (ví dụ cụm công suất thấp H7 có gần 2.000 lượt). Bản khóa dùng cụm có biên công suất và thời lượng hữu hạn, bỏ đặc trưng giờ địa phương và dùng trung bình xác suất cấp cụm để bỏ phiếu. Toàn bộ ba phương án đều không chốt được ngưỡng đủ điều kiện trên REFIT validation.
- Bản khóa có 686 mẫu sự kiện mang nhãn thiết bị và 46.909 Unknown, từ 13 hộ nguồn thật sự đóng góp. H13 quá ngắn cho một cửa sổ đủ 14 ngày; H2, H9, H15 và H16 chỉ có hai cửa sổ. [Manifest nguồn và số liệu](results.json).

| Lớp | V2: bin ON có sự kiện khớp | Ghép cạnh: bin ON có sự kiện khớp |
|---|---:|---:|
| Kettle | 8,9% | 15,6% |
| Microwave | 6,8% | 5,0% |
| Fridge | 3,4% | 4,4% |
| Washing Machine | 10,6% | 18,6% |
| Dishwasher | 9,6% | 11,6% |

Dùng cùng một quy tắc ghép tham chiếu một-một để tính tử số cho hai bộ dò trên 14 ngày đầu của H7, H18, H20. Mẫu số là số bin ON đo ở công tơ phụ. Bảng đo độ phủ theo quy tắc đó trước bước huấn luyện, khác với recall dự đoán của mô hình. [Số đo theo từng hộ](detector-development.json).

## Đối chứng REFIT trên cùng bin

Ở H8/H19/H21, công cụ chấm lại House 2 và mô hình khóa trên cùng mặt nạ cho từng lớp. Bản v3 từ chối mọi nhãn, nên Energy F1 của v3 bằng 0. Kết quả House 2 dưới đây chỉ là mốc đối chứng trong miền dữ liệu REFIT. [Đối chứng từng hộ và từng lớp](refit-comparison.json).

| REFIT | Devices scored | Fallback energy F1 range |
|---|---:|---:|
| H8 | 4 | 0.179–0.623 |
| H19 | 4 | 0.017–0.602 |
| H21 | 4 | 0.074–0.712 |

## Kiểm trên bộ dữ liệu độc lập

Plegma H2–H13 được chấm theo cửa sổ cố định. H3/H4/H11 từng có kết quả trong repo, nên chỉ dùng để đọc chẩn đoán. Chín hộ còn lại có thể đóng góp bằng chứng độc lập. H1 bị loại từ đầu. Không dùng các nhãn Plegma để chọn đặc trưng, huấn luyện hoặc chọn ngưỡng. Một hộ cần ít nhất 95% độ phủ và 10 khoảng ON đo được, mỗi khoảng từ hai bin. Điều kiện pilot là ít nhất ba hộ đủ dữ liệu, precision từ 0,75 và recall từ 0,30 trên mỗi hộ, cùng Energy F1 trung vị từ 0,45. [Giao thức khóa](freeze.md).

Tập validation REFIT trả ngưỡng rỗng. Với cấu hình khóa, tất cả lớp đều từ chối dự đoán. Để phân biệt tác dụng của cổng từ chối với khả năng thực tế của chữ ký, giao thức có lượt chẩn đoán ở một ngưỡng cố định 0,45:

| Lớp | Hộ độc lập đủ dữ liệu | Hộ qua precision và recall ở ngưỡng chẩn đoán | Chi tiết |
|---|---:|---:|---|
| Kettle | 0 | 0 | Kênh H2 thiếu độ phủ và chỉ có hai khoảng ON. |
| Microwave | 0 | 0 | Không có kênh đối soát trong các cửa sổ đã chọn. |
| Fridge | 4 | 1 | H10 precision 0,952, recall 0,395, Energy F1 0,506. Ba hộ còn lại recall tối đa 0,075. |
| Washing Machine | 2 | 0 | H6 recall 0,054, H8 không có bin ON dự đoán. |
| Dishwasher | 3 | 2 | H8 precision 0,756, recall 0,955, Energy F1 0,812. H10 đạt 0,802 / 0,686 / 0,720. H12 không có bin ON dự đoán. |

Những kết quả trên một vài hộ chưa đủ để tuyên bố chuyển tốt sang hộ mới. Dữ liệu vận hành của hộ Việt Nam chưa được đo. Bản đo hoàn tất khoảng thiết bị sau khi thấy cạnh tắt, nên chưa kiểm chứng thông báo realtime. Điều hòa và bình nóng lạnh chưa nằm trong năm lớp của thí nghiệm.

## Vì sao máy rửa chén H12 bị bỏ sót

Chẩn đoán sau khi chấm Plegma, không dùng để điều chỉnh ứng viên. Ở H12, công tơ phụ cho thấy 37 cặp cạnh hoàn chỉnh, nhưng không có cặp sự kiện công suất tổng nào khớp một-một theo biên thời gian và độ lớn đã khóa. Với cùng phép đo, H8 có 11 cặp khớp và H10 có 49 cặp khớp. Công suất trung vị của các cặp công tơ phụ H12 chỉ 93 W, với nhiều cụm gia nhiệt quanh 1,6 kW. H8/H10 có trung vị xấp xỉ 2,1 kW. Có bằng chứng hụt ở bước ghép sự kiện tại H12 ngay cả khi mượn công tơ phụ để đối chiếu. Hạ ngưỡng Random Forest không sửa được phần thiếu đó.

## Tái lập

Python 3.14.8, NumPy 2.5.4, pandas 3.1.1, scikit-learn 1.9.1 và PyTorch 2.15.0+cpu. Giải nén đúng hai tháng theo từng hộ được ghi trong kết quả máy đọc. Hash nguồn và archive ở giao thức khóa.

```powershell
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:TEMP 'wattprint-sense-v2-env'
uv sync --locked --python 3.14 --group dev --group nilm
uv run --no-sync python -m scripts.nilm_generalization --plegma $plegmaCleanDataset --output results.json
uv run --no-sync python -m scripts.nilm_generalization --fallback dataset/models/nilm/house2/nilm_pipeline.pt --output refit-comparison.json
```

Bước có thể thay đổi kết quả rõ nhất là kiểm tra tập đo có thêm tín hiệu phân biệt tải. Schema WattPrint đã có `reactive_power_var`, nhưng thử nghiệm này chỉ dùng công suất tác dụng. Với dữ liệu công tơ hợp lệ có P và Q, có thể kiểm lại cùng giao thức và dùng smart plug tự nguyện làm nhãn kiểm chứng. Cần dành hộ mới cho lần xác nhận sau khi đã xem kết quả Plegma.

Nguồn công khai. [REFIT](https://doi.org/10.1038/sdata.2016.122), [Plegma](https://pureportal.strath.ac.uk/en/datasets/plegma-dataset/), [Sense về chữ ký lặp lại và đo đạc](https://help.sense.com/hc/en-us/articles/115009732808-Devices-How-Sense-Detects-Devices-In-Your-Home).
