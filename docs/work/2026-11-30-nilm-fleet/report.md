# Báo cáo thử nghiệm NILM cho hộ mới (hướng Sense, ngoại tuyến)

## 1. Lệnh chạy và môi trường

- Lệnh thực thi trong container `wattprint-nilm` (không ghi DB, không đăng ký model):
  ```sh
  uv pip install --target /tmp/skl scikit-learn
  PYTHONPATH=/code:/tmp/skl python -m scripts.nilm_fleet \
    --data /data/CLEAN_REFIT_081116 \
    --fallback /data/models/nilm/house2/nilm_pipeline.pt \
    --output /tmp/nilm_fleet_results.json
  ```
- Môi trường: `CPython 3.14.10`, `numpy 2.5.5`, `pandas 3.1.1`, `scipy 1.18.1`, `scikit-learn 1.9.1`, `torch 2.15.0+cpu`.
- Dữ liệu nguồn: `dataset/CLEAN_REFIT_081116/CLEAN_House{2,3,5,6,7,8,19}.csv`, cửa sổ 42 ngày mỗi hộ (`observe_days = 14`, phần chấm điểm 28 ngày sau).
- Fallback đối chứng: `dataset/models/nilm/house2/nilm_pipeline.pt`.
- Kết quả máy đọc: [`results.json`](results.json).

## 2. Đóng băng mô hình và chẩn đoán validation (H7)

- Tập huấn luyện gộp (`FIT = H2, H3, H5, H6`, `Issues == 0`):
  - `Kettle`: 217 sự kiện
  - `Toaster`: 48 sự kiện
  - `Unknown`: 1822 sự kiện
- Tập validation (`VALIDATE = H7`, `Issues == 0`):
  - Số sự kiện ứng viên ghép được: `Kettle = 28`, `Toaster = 11`, `Unknown = 970`.
  - Ngưỡng chốt được để đạt precision validation $\ge 0.85$ với $n \ge 5$: **`thresholds = {}`** (không có nhãn nào đạt ngưỡng).
  - Nguyên nhân chẩn đoán trên H7 (chỉ dùng `FIT` + `VALIDATE`, không đụng hộ test):
    - 3/4 hộ huấn luyện có ấm đun ở dải 2601–2720 W (H2: 2720 W, H5: 2704 W, H6: 2601 W; chỉ H3: 2070 W), trong khi ấm đun thật của H7 có trung vị 2189 W.
    - Trên H7 có nhiều tải điện trở không gắn submeter chạy 45–165 giây ở mức 2544–3124 W, trùng khít hộp đặc trưng `(up, down, duration, level, spread)` mà RandomForest học cho `Kettle` → ở ngưỡng $p \ge 0.60$, precision `Kettle` trên H7 chỉ đạt 0.077 ($n = 39$); ở $p \ge 0.80$ đạt 0.0 ($n = 9$).
    - Với `Toaster`, xác suất dự đoán cao nhất trên H7 chỉ đạt 0.576 ($n = 1$, precision 0.0).
    - Ngoài ra, trên lưới 15 giây, bước nhảy công suất thường bị chia qua 2 bin liên tiếp nên bộ dò cạnh đơn chỉ bắt được 28/168 lượt đun thật của H7 (~17%).
- Hệ quả đúng theo thiết kế "không chắc thì không đoán": mô hình đóng băng từ chối toàn bộ (`estimated_on_bins = 0`) trên cả H8 và H19 thay vì gán nhãn sai.

## 3. Kết quả trên hai hộ test chưa từng thấy (H8, H19)

Chấm điểm trên cùng tập bin hợp lệ (`Issues == 0`, có dữ liệu công tơ và có đầu ra fallback). `fleet` (chưa thích nghi) và `adapted` (thích nghi chỉ từ công suất tổng 14 ngày đầu) cho kết quả giống nhau vì `thresholds = {}`.

### House 8 (`2013-11-15` → `2013-12-13`, `matched_fallback_bins = 159,255` / `eligible_bins = 159,948`)

| Biến thể | Nhãn | Positive bins | Est. ON bins | Precision ON | Recall ON | Energy F1 | True kWh | Est. kWh | Unattributed kWh (2-label scope) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `adapted` / `fleet` | Kettle | 1,200 | 0 | n/a | 0.000 | 0.000 | 13.74 | 0.00 | 512.07 |
| `fallback` (H2) | Kettle | 1,200 | 2,150 | 0.513 | 0.920 | 0.623 | 13.74 | 24.81 | 483.58 |
| `adapted` / `fleet` | Toaster | 461 | 0 | n/a | 0.000 | 0.000 | 1.64 | 0.00 | 512.07 |
| `fallback` (H2) | Toaster | 461 | 1,069 | 0.346 | 0.803 | 0.406 | 1.64 | 3.68 | 483.58 |

### House 19 (`2014-03-20` → `2014-04-17`, `matched_fallback_bins = 128,538` / `eligible_bins = 146,151`)

| Biến thể | Nhãn | Positive bins | Est. ON bins | Precision ON | Recall ON | Energy F1 | True kWh | Est. kWh | Unattributed kWh (2-label scope) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `adapted` / `fleet` | Kettle | 142 | 0 | n/a | 0.000 | 0.000 | 1.74 | 0.00 | 145.90 |
| `fallback` (H2) | Kettle | 142 | 243 | 0.572 | 0.979 | 0.602 | 1.74 | 2.88 | 142.25 |
| `adapted` / `fleet` | Toaster | 107 | 0 | n/a | 0.000 | 0.000 | 0.40 | 0.00 | 145.90 |
| `fallback` (H2) | Toaster | 107 | 288 | 0.302 | 0.813 | 0.338 | 0.40 | 0.77 | 142.25 |

## 4. Giới hạn

- Công tơ ở lưới 15 giây chỉ có công suất tác dụng $P$ (không có $Q$, hài hay dòng khởi động tần số cao như Sense), nên các tải điện trở ngắn ở cùng dải công suất (ấm đun, lò nướng, vòi sen điện, thanh nhiệt máy giặt) trùng đặc trưng vật lý.
- Chỉ huấn luyện trên 4 hộ REFIT (H2/3/5/6) và 1 hộ validation (H7), giới hạn trong 2 tải ngắn (`Kettle`, `Toaster`). Các tải có chu kỳ rõ hơn ở tần số thấp (tủ lạnh, bình nóng lạnh, máy giặt, điều hòa) chưa được kiểm trong vòng này.
- Cổng từ chối đã phát huy tác dụng (ngăn phát sinh false positive), nhưng khiến recall = 0 nên chưa đánh giá được lợi ích riêng của bước thích nghi lặp lại (`adapted` vs `fleet`).

## 5. Verdict

- **`Kettle`: KHÔNG ĐẠT (`passes = false`, `mean_energy_f1_delta = -0.613`)** — không đề xuất bật.
- **`Toaster`: KHÔNG ĐẠT (`passes = false`, `mean_energy_f1_delta = -0.372`)** — không đề xuất bật.
- **Kết luận sản phẩm:** Không đăng ký model mới, giữ nguyên chế độ ngoại tuyến. Đồng thời, số đo đối chứng cho thấy `fallback` House 2 tuy có energy F1 0.34–0.62 nhưng **precision ON thấp (0.30–0.57)** và **thổi phồng kWh từ +66% đến +125%** trên hộ unseen. Hướng tiếp theo nếu tiếp tục theo Sense ở tần số 15 giây: mở rộng tập hộ nguồn, bổ sung đặc trưng chu kỳ/ngữ cảnh thời gian hoặc ưu tiên tải có chu kỳ dài rõ (tủ lạnh, máy giặt, điều hòa), và/hoặc gom cụm không nhãn + xác nhận từ người dùng / smart plug thay vì phân loại cứng 5 đặc trưng cạnh đơn.
