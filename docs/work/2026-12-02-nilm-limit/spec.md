# Bài đo giới hạn nhận diện: tín hiệu nào đủ để thấy và phân biệt từng máy

Approval: delegated, **chờ người dùng duyệt trước khi khóa**. Lane L. Nguồn: [decision-update](../2026-12-02-nilm-self-discovery/decision-update.md), [E0](../2026-12-02-nilm-e0/report.md). Tên ngắn: **ID-limit**.

## Câu hỏi

Chỉ dùng tín hiệu tổng, trên cùng hộ và cùng ngày, khi đi theo thang 15 s P → 1 Hz P → 1 Hz P+Q → 15 Hz P+Q:

1. Bao nhiêu sự kiện bật/tắt của từng máy được dò thấy? Tỷ lệ này phụ thuộc thế nào vào mức trùng tải và tỷ lệ bước/nhiễu?
2. Với nhãn hoàn hảo, có thể phân biệt sự kiện của máy X với sự kiện khác đến mức nào? Đây là **trần trên** cho mọi phương pháp tự phát hiện dùng cùng đặc trưng.
3. Cần bao nhiêu sự kiện, tức bao nhiêu ngày, để chạm trần đó?
4. Bao nhiêu kWh của X nằm trong các đoạn có cả cạnh lên lẫn cạnh xuống được dò thấy?

Đây là bài đo trần trên. Không có mô hình tự học, không có đường học không nhãn.

## Tuyên bố được và không được

| Được (nếu qua cổng) | Không được |
|---|---|
| "Trên ENERTALK, 1 Hz dò thêm Δ sự kiện so với 15 s" | "Phương pháp tự phát hiện của chúng tôi đạt…" |
| "Q thêm/không thêm Δ vào khả năng phân biệt sự kiện cùng mức công suất" | Bất kỳ điều gì về Việt Nam, điều hòa, mùa hè |
| "Lớp k cần khoảng n sự kiện (≈d ngày) để chạm 90% trần" | Nói trần là giới hạn của mọi đặc trưng: chỉ đúng cho đặc trưng bước và quá độ đã nêu |
| "Lớp k vượt / không vượt ngưỡng khả thi ở mức tín hiệu s" | Ý nghĩa thống kê ngoài các so sánh chính đã đăng ký |

## Dữ liệu và hộ

| Mục | Quy định |
|---|---|
| Hộ phát triển | 02, 06, 11, 15, 18. Chỉ dùng để thiết kế, không phải bằng chứng |
| Hộ đã dùng, bị loại | 00, 05 |
| Hộ khóa | 01 03 04 07 08 09 10 12 13 14 16 17 19 20 21 (15 hộ). Zip 20 và 21 chưa có trên đĩa lúc viết spec |
| Mở hộ khóa | Đúng một lần, theo [plan](plan.md) mục L. Cần đủ: người dùng duyệt, `lock.json` (sha256 của bốn tệp: `spec.md`, `scripts/nilm_limit.py`, `scripts/nilm_e0.py`, `dataset/external/enertalk/manifest.json`; đường khóa chỉ đọc đúng manifest đã băm, không đọc manifest cạnh thư mục zip), bước `--check` không in thước |
| Lớp | fridge, kimchi-fridge, rice-cooker, washing-machine, tv, cùng microwave và water-purifier nếu tên file có (`CLASS_LIST`, chốt ở X1) |
| Ngày, giây hợp lệ, lệch đồng hồ | Như E0 (`finish_day`, `clock_lag`, phủ ≥95%) |
| Hộ đủ điều kiện | ≥7 ngày hợp lệ cho M1–M3, M5. ≥14 ngày cho M4 |
| Cặp đủ điều kiện | ≥20 sự kiện lên thật. Cặp thiếu được báo riêng, không bị bỏ ngầm |

## Bốn mức tín hiệu

Bốn nhánh của E0 (`ARMS`), cùng giây hợp lệ. Mỗi nhánh dùng đúng **một** cấu hình bộ dò, chọn trên hộ phát triển (X3) và khóa. Không chọn cấu hình trên hộ khóa.

| Mục | Quy định |
|---|---|
| Lưới cấu hình | settle ∈ {1, 2, 5} s × dp_min ∈ {10, 15, 30, 60} W = 12 cấu hình mỗi nhánh; p_15s chỉ 4 (lọc trung vị không đổi ở 1 mẫu). Cạnh lưu từ 10 W, dp_min lọc sau trên cạnh đã lưu. p_1hz dùng cạnh của pq_1hz |
| Chọn cấu hình | Trung vị M1 cao nhất trong các cấu hình đạt V0 (trung vị R^dịch ≤ 0,05 và trung vị M5^dịch ≤ 0,05; giá trị không xác định không tính là đạt); không cấu hình nào đạt V0 thì cao nhất tổng |
| p_15s | Khe 15 s là trung bình các giây hợp lệ, hợp lệ khi có ≥8/15 giây (`slot_mean`), không bắt cả 15 giây như E0 |

## Định nghĩa (khóa trước khi chạy hộ khóa)

| Đối tượng | Định nghĩa |
|---|---|
| Sửa lỗi ổ | Trước khi lấy sự kiện thật và đoạn ON: lấp lỗ NaN ≤5 s (nội suy tuyến tính) và khoảng tắt (<15 W) ≤5 s nằm giữa hai mẫu ON cùng mức (lệch ≤20%) (`repair_dropouts`) |
| Sự kiện thật của X | Cạnh trên P 1 Hz của ổ X đã sửa lỗi, dùng cùng bộ tìm cạnh của E0 (lọc trung vị 3 s, cực đại cục bộ, settle 3 s), với |ΔP| ≥ θ_X = max(15 W, 0,2 × p95 công suất ON của X). Thời điểm cạnh = (chỉ số + w) × dt như E0, cho cả cạnh thật và cạnh dò |
| Sự kiện không xác định | Sự kiện thật có một giây không hợp lệ của tổng trong ±4 s (`near_valid`): ra khỏi recall, đối chứng và M3; đoạn ON dựa vào chúng ra khỏi M5. Cạnh dò khớp (trong τ, cùng luật khớp) với sự kiện lên không xác định của X và chưa gán cho sự kiện xác định nào cũng ra khỏi M3: không thuộc nhãn X lẫn nhãn "khác" (nếu không, cạnh cùng cỡ của chính X thành âm khó). Lý do: tổng bị che ở đó nên cạnh không thể dò |
| Cạnh dò | Cạnh của bộ dò E0 trên tín hiệu tổng của nhánh, **trước** bước ghép lên/xuống |
| Khớp | Cùng dấu, |t_dò − t_thật| ≤ τ, |ΔP_dò − ΔP_thật| ≤ 0,3|ΔP_thật| + 10 W. Ghép tham lam một-một theo khoảng thời gian. τ theo nhánh: 2 s ở p_1hz, pq_1hz, pq_15hz (sự kiện thật chỉ có ở 1 Hz), 15 s ở p_15s. Độ nhạy: τ = 15 s cho mọi nhánh |
| Đối chứng | Dịch sự kiện thật 3 ngày 7 giờ 13 phút trên chuỗi giây hợp lệ (như E0), rồi khớp lại |
| Cô lập | Sự kiện thật không có cạnh tổng nào khác ≥15 W trong ±10 s |
| SNR bước | |ΔP_thật| / độ lệch chuẩn của sai phân P tổng 1 Hz trong 60 s kết thúc 6 s trước bước (cần ≥30 giây hợp lệ); thiếu thì không có SNR (nhóm "na") |

## Thước đo

| Mã | Thước | Định nghĩa |
|---|---|---|
| M1 | Recall sự kiện, đã trừ đối chứng | R_X − R_X^dịch, tính riêng lên và xuống. Thước chính của câu 1 |
| M1b | Precision cạnh | Tỷ lệ cạnh dò khớp được với ổ nào đó. Chỉ là cận dưới, vì có tải không gắn ổ |
| M2 | Recall theo nhóm | M1 theo (cô lập / không cô lập) × SNR {<3, 3–10, ≥10} |
| M3 | Khả năng phân biệt (trần) | Chỉ xét sự kiện lên đã khớp, cùng với cạnh lên không khớp (nhãn "khác"). Điểm s(e) = d_khác/(d_X + d_khác), d là khoảng cách trung bình tới 5 láng giềng gần nhất trong tập huấn luyện. Huấn luyện bỏ-một-ngày trong cùng hộ. Báo **TPR tại FPR 1%** và AUC với hai tập âm: (i) mọi sự kiện khác; (ii) âm khó, |ΔP| trong [0,67; 1,5] × trung vị của X. Trong cổng, "M3(ii)" nghĩa là TPR tại FPR 1% với âm khó (AUC chỉ báo kèm, vì ngẫu nhiên đã 0,50). Chỉ báo khi ≥10 cạnh lên khớp (`MIN_POS_M3`) |
| | Đặc trưng | p_15s và p_1hz: log|ΔP|/0,1. pq_1hz: thêm asinh(ΔQ/50)/0,1. pq_15hz: thêm tỷ lệ vọt lố P trong 1 s đầu (trần 5) và thời gian ổn định (≤5 s), chuẩn hóa bằng độ lệch chuẩn gộp trên hộ phát triển, khóa ở X4 (vọt lố 2,25; ổn định 1,18 s). Cửa sổ từ −3 s đến +7 s quanh cạnh: mức trước = trung vị −3…−1 s, mức sau = trung vị +5…+7 s; ổn định = lần cuối ra ngoài dải 10% quanh mức sau |
| M4 | Số sự kiện cần | Như M3(ii), nhưng tập huấn luyện là các ngày đầu, đến khi đủ n sự kiện X, n ∈ {5, 10, 20, 40, 80}. Kiểm trên ngày còn lại; một n chỉ chạy khi các ngày còn lại có ≥10 cạnh lên khớp (`MIN_TEST_POS`). n₉₀ là n nhỏ nhất đạt 90% giá trị tại n = 80. Cặp không chạy được n = 80 có n₉₀ "không đánh giá được" (tính là chưa đạt ở C5); n lớn nhất khả thi chỉ là cột mô tả. n₉₀ **chỉ có nghĩa khi TPR tại n = 80 ≥ 0,10** (`PLATEAU_MIN`); dưới mức đó đường phẳng ở mức ngẫu nhiên và báo "không có trần". Đổi ra ngày: n₉₀ chia số cạnh lên khớp mỗi ngày |
| M5 | Phủ kWh theo sự kiện | Đoạn ON của X (≥θ_X, không gộp khoảng nghỉ; dựng trên tín hiệu ổ đã bắc cầu lỗ NaN ≤30 s giữa hai mẫu ≥θ_X, `BRIDGE_S`) là "theo dõi được" khi cả cạnh lên mở đoạn và cạnh xuống đóng đoạn đều khớp (dung sai ghép đoạn 3 s). M5 = kWh các đoạn theo dõi được / kWh mọi đoạn. M5 thô, không trừ M5 của đối chứng, vào C6; M5 của đối chứng chỉ vào V0 (M5^dịch ≤ 0,05 nên M5 thô hợp lệ). **Trần M5** = cùng tỷ lệ khi mọi sự kiện thật đều được dò = tỷ lệ kWh nằm trong đoạn có đủ cạnh lên và cạnh xuống thật; **M5 theo trần** = M5 / trần M5 (bỏ cặp có trần 0) |

Mọi thước tính theo cặp thiết bị–hộ, trên tổng thật. Không cộng các ổ lại thành tổng.

## Đường cơ sở

| Đường cơ sở | Dùng cho |
|---|---|
| Đối chứng dịch thời gian | Mọi thước. Là mức ngẫu nhiên của M1, M5 |
| TPR = FPR (0,01) | Mức ngẫu nhiên của M3 |
| p_15s | Mức tín hiệu thấp nhất của thang (công tơ thông minh) |
| EdgeTCNformer LOHO, có giám sát, chỉ P | **Không bắt buộc**, chỉ ở phụ lục nếu reviewer đòi. Chạy lại, không trích số của tác giả |

## Cổng đăng ký trước (chạy trên hộ khóa, đơn vị là cặp)

Thống kê: bootstrap theo hộ, 10 000 lần, seed 0, CI 95% phân vị. Ba so sánh chính C1–C3: p là bootstrap hai phía so với 0 (2 × min(tỷ lệ mẫu ≤ 0, tỷ lệ mẫu ≥ 0)), hiệu chỉnh Holm trên ba p; qua cổng khi trung vị đạt ngưỡng, cận dưới CI > 0 **và** p hiệu chỉnh < 0,05. C4 và các so sánh khác không hiệu chỉnh, không phải so sánh chính.

| Cổng | Điều kiện | Nếu không qua |
|---|---|---|
| V0 hợp lệ | Với mỗi nhánh: trung vị R^dịch ≤ 0,05 và trung vị M5^dịch ≤ 0,05 | Nhánh đó bị báo là không hợp lệ, không vào so sánh |
| C1: 1 Hz so với 15 s (chính) | Trung vị hiệu ghép cặp M1 (p_1hz − p_15s) ≥ 0,10, cận dưới CI > 0, p Holm < 0,05 | Báo "không phát hiện khác biệt" |
| C2: Q (chính) | Trung vị hiệu M3(ii) (pq_1hz − p_1hz) ≥ 0,05, cận dưới CI > 0, p Holm < 0,05 | Nếu cận trên CI < 0,05: "Q thêm dưới 0,05". Nếu không: không kết luận |
| C3: 15 Hz (chính) | Trung vị hiệu M3(ii) (pq_15hz − pq_1hz) ≥ 0,05, cận dưới CI > 0, p Holm < 0,05. Ngưỡng giữ 0,05; báo cáo thêm kết quả theo lớp | Như C2 |
| C4: trùng tải | Hiệu M1 (cô lập − không cô lập) ≥ 0,10, CI > 0, ở pq_1hz; mỗi nhóm cô lập / không cô lập của một cặp cần ≥5 sự kiện, thiếu thì cặp bị bỏ | Không tuyên bố trùng tải là nút thắt |
| C5: số ngày | Lớp k "đủ trong 21 ngày" khi ≥80% **mọi** cặp của lớp có ≥14 ngày có n₉₀ ≤ 21 ngày và TPR tại n = 80 ≥ 0,10. Cặp đủ ngày mà thiếu M4 (ít hơn 10 cạnh lên khớp) hoặc không chạy được n = 80 vẫn nằm ở mẫu số, tính là chưa đạt | Báo n₉₀, không kèm tuyên bố |
| C6: khả thi theo lớp | Ở mức s, trung vị theo lớp: M1 ≥ 0,60, M3(ii) ≥ 0,50, M5 / trần M5 ≥ 0,80 (trung vị tỷ lệ theo cặp). M3(ii) không đánh giá được của một cặp (ít hơn 10 cạnh lên khớp) tính 0 và báo cáo liệt kê các cặp đó. Trần M5 của nhiều lớp dưới 0,60 theo cấu tạo, nên M5 thô không đạt được | Lớp k ghi là "không khả thi ở mức s" |
| N: mở lại hướng phương pháp | C6 qua ở pq_1hz cho ≥3 lớp | Không quảng bá tự phát hiện. Xem phương án dự phòng |

Mọi con số trong bảng này khóa trong `lock.json` trước khi mở hộ khóa.

## Rủi ro về độ tin cậy

| Rủi ro | Xử lý |
|---|---|
| Có tải không gắn ổ, nên một số cạnh "khác" thực chất là X | M1b chỉ là cận dưới. Báo tỷ lệ cạnh không khớp theo hộ |
| Sự kiện thật lấy từ ổ 1 Hz, nên nhánh 15 Hz không được lợi về thời gian | τ giống nhau ở 1 Hz và 15 Hz. Lợi ích của 15 Hz chỉ đo qua đặc trưng quá độ |
| p_15s là trung bình của 1 Hz, không phải công tơ thật | Ghi rõ trong bài |
| Một họ bộ dò (Hart) | Trần chỉ đúng cho dò dựa trên bước; nói rõ trong phần tuyên bố |
| ~13–15 hộ, các cặp trong cùng hộ phụ thuộc nhau | Bootstrap theo hộ. Báo độ rộng CI. Không gộp cặp như mẫu độc lập |
| Hộ 06 chỉ có 10 ngày hợp lệ; hộ khóa có thể dài tới 122 ngày | Điều kiện ≥7/≥14 ngày. Nhánh 15 Hz xử lý từng ngày để tránh tràn RAM |
| Hàn Quốc, thu–đông, không có điều hòa | Không ngoại suy |
| Chọn thiết kế trên 5 hộ phát triển | Đó là mục đích của hộ phát triển. Mọi lựa chọn ghi vào `design-log.md` |

## Bài báo Q1 sẽ chứa gì

| Phần | Nội dung | Bằng chứng |
|---|---|---|
| Động cơ | Tự phát hiện kiểu Sense cần thấy và phân biệt sự kiện trước khi gom cụm hay đặt tên | Các báo cáo cũ của dự án; E0 là ví dụ âm tính: ghép Hart cộng nối lượt cho 0/11 cặp trên 5 hộ, với các lỗi đo đã nêu |
| Giao thức | Định nghĩa theo sự kiện, đối chứng dịch thời gian có cổng V0, trần có nhãn | Spec này |
| Kết quả chính | M1–M5 trên thang 4 mức, ở 13–15 hộ khóa, kèm CI theo hộ | Lần chạy khóa |
| Hàm ý phần cứng | Công tơ 15 s so với thiết bị gắn thêm 1 Hz P+Q so với 15 Hz | C1–C3, C6 |
| Giới hạn | Bảng rủi ro ở trên | |

Nơi gửi thực tế nhất là **Energy and Buildings**, sau đó Applied Energy. Một tập dữ liệu và một nước là điểm yếu chính. Nên tái lập trên UK-DALE (tổng 16 kHz đổi ra P, Q 1 Hz ở hộ 1, 2, 5) nếu còn thời gian; chưa kiểm khả thi. Bằng chứng kiểu E0 (5 hộ, cấu hình chọn trên dữ liệu chấm) chỉ đủ cho phần động cơ, không đủ cho kết quả.

## Nếu kết quả âm

| Kết quả | Hướng đi |
|---|---|
| C1–C3 âm, C6 âm ở mọi mức | Vẫn viết bài giới hạn: "dò dựa trên bước ở ≤15 Hz không nhận diện được lớp k". Khả năng vào Q1 thấp; nhắm Energy Informatics hoặc workshop BuildSys/e-Energy |
| C6 chỉ qua ở tủ lạnh | Sản phẩm: chỉ tự theo dõi tủ lạnh. Lớp khác cần nhãn người dùng (kiểu Castangia 2024), với một đăng ký trước mới |
| V0 trượt ở nhiều nhánh | Thước sự kiện vẫn rò rỉ. Dừng và báo, không sửa trên hộ khóa |
