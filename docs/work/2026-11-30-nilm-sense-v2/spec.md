# Spec: Sense-Style Cluster-First NILM v2 (15 s Aggregate)

## 1. Kiến trúc 5 bước lấy cảm hứng từ Sense trên lưới 15 giây

1. **Always On (Baseload):** ước lượng nền luôn bật bằng rolling 5th-percentile (cửa sổ 48 giờ đặt giữa, giữ NaN qua gap, có thể đọc trước tối đa 24 giờ trong cùng đoạn; benchmark hồi cứu). Tách `dynamic = clip(aggregate - always_on, 0)` để báo cáo `Always On` riêng và giảm nhiễu nền cho bộ dò sự kiện.
2. **Dò sự kiện hai thang đo (không băng qua gap, chịu được cạnh chia 2 bin):**
   - Dùng bước nhảy 2-bin so với baseline trung bình hai bin trước cạnh, cho phép cạnh dàn qua hai bin 15 giây.
   - **Thang ngắn–trung bình (30 s – 45 min, $\Delta P \ge 350$ W):** bắt tải điện trở/nhiệt/lò (`Kettle`, `Microwave`, `Toaster`, pha gia nhiệt `Washing Machine` / `Dishwasher`, và các tải chưa gắn nhãn như oven/shower/dryer).
   - **Thang chu kỳ công suất thấp (4 min – 60 min, $50 \text{ W} \le \Delta P < 350 \text{ W}$):** bắt chu kỳ máy nén (`Fridge` / `Fridge-Freezer` / `Freezer`).
3. **Gom cụm không nhãn trên hộ mới (Cluster-First, chỉ dùng công suất tổng):**
   - Trên cửa sổ quan sát ban đầu (`observe_days = 14`, chỉ đọc `Aggregate`), gom các sự kiện của từng thang đo bằng **DBSCAN** trên không gian `(log(power_W), log(duration_bins))`; sự kiện công suất cao được chia theo có hay không có lượt tương tự trong vòng 12 phút.
   - Mỗi cụm có $\ge 3$ sự kiện không chồng lấp là một **thiết bị ứng viên (`CandidateDevice`)** của riêng hộ đó.
4. **Phân loại cấp cụm bằng mô hình Fleet (tất cả hộ REFIT hợp lệ):**
   - Với mỗi cụm ứng viên, rút **đặc trưng cấp cụm** (những tín hiệu không tồn tại ở sự kiện đơn):
     - Hình dạng & điện năng: `power_med`, `power_iqr_ratio`, `dur_med`, `dur_iqr_ratio`, `flatness_med`, `energy_wh_med`, `up_down_ratio`.
     - Hành vi lặp theo thời gian: `runs_per_day`, `inter_arrival_med_min`, `inter_arrival_p25_min`, `burst_fraction` (tỷ lệ sự kiện cách nhau < 15 phút — dấu hiệu để thử phân biệt thermostat/lò nướng với ấm đun), `night_fraction` (00:00–05:00 — dấu hiệu để thử phân biệt tải làm lạnh với tải theo lịch sinh hoạt), `morning_fraction` (06:00–10:00), `evening_fraction` (17:00–22:00).
   - Huấn luyện **một mô hình fleet chung** (`RandomForestClassifier` / `ExtraTreesClassifier` có `class_weight="balanced"`) trên các cụm trích từ tập **FIT** (gồm các lớp mục tiêu + lớp `Unknown`).
   - Chốt ngưỡng tin cậy theo từng lớp trên tập **VALIDATE** (3 hộ riêng biệt) trên 14 ngày đầu mỗi hộ: precision cụm ≥ 0,80, tối thiểu 3 cụm được dự đoán và có dự đoán đúng ở ít nhất 2 hộ. Nhãn cụm nguồn yêu cầu công suất đo ở thiết bị tăng và trở về nền tương thích với sự kiện tổng.
5. **Suy luận trên phần sau của hộ test + Không chắc thì không đoán:**
   - Gán nhãn cho cụm nào vượt ngưỡng; các cụm không vượt ngưỡng được báo là `unlabeled_clusters` (sẵn sàng cho vòng phản hồi người dùng đặt tên) và năng lượng của chúng **giữ trong `Other`**.
   - Trên phần chấm điểm (28 ngày sau), mỗi sự kiện mới được khớp vào cụm đã khám phá của chính hộ đó (cùng nhóm lặp dày, sai khác công suất và thời lượng trong ngưỡng đối xứng). Giữ ở Other khi có cụm không nhãn hoặc khác nhãn cùng khớp; nếu cụm đã được gán nhãn thì phân bổ công suất cho nhãn đó, cân công suất bằng `app.modules.nilm.services.windows.balance` (không âm, tổng = công tơ).

## 2. Chia tập dữ liệu không rò rỉ (20 hộ REFIT)

- **FIT (14 hộ):** `1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 15, 16, 17`
- **VALIDATE (3 hộ):** `7, 18, 20`
- **TEST (3 hộ giữ ngoài fit và calibration v2):** `8, 19, 21`. H8/H19 đã được báo cáo ở v1 nên so sánh Kettle ở mức lịch sử. H21 là hộ bổ sung có công tơ phụ máy rửa chén. H8/H19 không đo riêng máy rửa chén.
- **Nhãn mục tiêu (5 lớp khớp với House 2 fallback):** `Kettle`, `Microwave`, `Fridge`, `Washing Machine`, `Dishwasher` (nhóm `Fridge-Freezer` / `Fridge` / `Freezer` theo bảng chính thức `MetaData_Tables.xlsx` được gộp về `Fridge`, cộng các kênh công tơ phụ hợp lệ cùng lớp trong từng hộ).

## 3. Tiêu chí đánh giá & giới hạn

- Đo trên cùng cửa sổ 28 ngày và cùng tập bin hợp lệ với `fallback` House 2 (`dataset/models/nilm/house2/nilm_pipeline.pt`):
  - Báo `Always On kWh`, `Other kWh`, số cụm khám phá được (`discovered_clusters`), số cụm gán nhãn / chưa gán nhãn.
  - Báo cho từng nhãn ở từng hộ test: `precision`, `recall`, `energy_f1`, `true_kwh`, `estimated_kwh`, và kWh không đối soát được cho lớp không có công tơ phụ.
- Tiêu chí đề xuất chạy thử cho từng nhãn: `precision >= 0.75` trên tất cả hộ test có thiết bị đó, cần kiểm riêng báo động giả trên hộ đã xác minh thiết bị vắng mặt, và cải thiện hoặc không tụt mạnh `energy_f1` so với `fallback`.
- **Areas of concern:**
  - `Fridge` công suất thấp (60–200 W) dễ bị nhiễu bởi tải nền dao động; cần kiểm thực tế xem bộ dò cạnh thấp có giữ được precision hay không.
  - Chu kỳ `Washing Machine` / `Dishwasher` có pha motor thấp xen pha gia nhiệt 2000 W; bộ dò khối cạnh sẽ bắt chủ yếu pha gia nhiệt (phần lớn kWh) chứ chưa bắt hết pha vắt nhẹ.
  - Hoàn toàn ngoại tuyến, không chạm DB, `tb_reading` hay model production.
