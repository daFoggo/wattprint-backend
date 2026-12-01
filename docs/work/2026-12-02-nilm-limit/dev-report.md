# Thiết kế trên hộ phát triển, không phải bằng chứng

Ngày 2026-12-02. Năm hộ phát triển 02, 06, 11, 15, 18 (17 cặp đủ điều kiện: ≥20 cạnh lên thật, ≥7 ngày hợp lệ). Cấu hình bộ dò, định nghĩa sự kiện và đặc trưng được chọn và sửa trên chính các hộ này, nên mọi số dưới đây chỉ dùng để thiết kế. Không có hộ khóa nào được mở. Nguồn: [spec](spec.md), [plan](plan.md), [design-log](design-log.md), số liệu đầy đủ ở `dev-results.json`, `x1_audit.json`, `x2_events.json`, `x3_detect.json`, `x4_ident.json`.

## Khuyến nghị: CHƯA khóa. Sửa 1–5 của phản biện R1 đã áp dụng, số liệu đã tính lại; chờ R2 và người dùng

Số liệu dưới đây là bản tính lại sau khi sửa năm lỗi của R1 (nhãn âm khó chứa cạnh của chính X, Holm không quyết định cổng, mẫu số C5, n₉₀ đọc theo n = 80, và đường chạy khóa chưa tồn tại). Thay đổi lớn nhất: M3(ii) ở pq_1hz tăng từ 0,18 lên 0,31 (trung vị 17 cặp) và tủ kimchi từ 0,07 lên 0,63; cổng N từ 0 lên 1 lớp. Khuyến nghị cũ "GO khóa" dựa trên M3 lệch nên bị bỏ. Chỉ khóa sau khi reviewer R2 xác nhận sửa 1–5 và người dùng đọc lại số liệu rồi ký `lock.json`. Đường chạy khóa đã có (`--split locked`, từ chối khi `lock.json` chưa ký hoặc hash lệch), nhưng chưa ai chạy nó trên hộ khóa.

Thước đo chạy được và phân biệt được các nhánh: đối chứng dịch giữ V0 ở cả bốn nhánh, recall sự kiện cách nhau rõ giữa 15 s và 1 Hz, Q và 15 Hz thêm khả năng phân biệt ở một số lớp. Bốn sửa thiết kế A1–A4 (design-log mục 14–17) giữ nguyên; các sửa của R1 là mục 18–26.

| # | Sửa | Vì sao | Trạng thái |
|---|---|---|---|
| A1 | Cổng C6, vế M5 ≥ 0,60 thành M5 / trần M5 ≥ 0,80 | Trần M5 trung vị chỉ 0,25; tủ lạnh 0,47, TV 0,25, nồi cơm 0,12, máy lọc nước 0,11 | Đã áp dụng |
| A2 | Quy tắc "n90 chỉ có nghĩa khi TPR ≥ 0,10", nay đọc tại n = 80 | Không có, lớp ở mức ngẫu nhiên vẫn có n90 = 5 | Đã áp dụng, đã ghi vào spec |
| A3 | Ghi vào spec mười một thay đổi thiết kế (design-log mục 2–12) | Spec cũ mô tả bản chưa chạy được | Đã áp dụng |
| A4 | C3 giữ 0,05, báo thêm theo lớp | Đổi ngưỡng để qua là khớp theo dữ liệu | Đã áp dụng |

Bốn mục A1–A4, không phải ba như bản trước ghi. Cổng N không qua: ở pq_1hz chỉ kimchi qua C6 (1 lớp, cần 3). Ở pq_15hz chỉ tủ lạnh.

## Bốn câu hỏi, trên hộ phát triển

| Câu | Trả lời | Số liệu (trung vị 17 cặp, đã trừ đối chứng) |
|---|---|---|
| 1. Dò thấy bao nhiêu sự kiện | 15 s thấy ít (0,19), 1 Hz thấy nhiều (0,79); 15 Hz không thêm gì cho việc dò (0,79). Trùng tải làm giảm recall 0,13 | M1: p_15s 0,19 (lên 0,13, xuống 0,27); p_1hz và pq_1hz 0,79 (0,79, 0,87); pq_15hz 0,79 (0,74, 0,86). Theo lớp ở pq_1hz: máy giặt 0,95, tủ kimchi 0,94, tủ lạnh 0,85, máy lọc nước 0,82, TV 0,68, nồi cơm 0,59. Ở 15 s: kimchi 0,69, tủ lạnh 0,46, máy giặt 0,16, TV 0,11, nồi cơm 0,09. C4 0,134, CI [0,108; 0,200]. Không đổi sau R1 (M1 không phụ thuộc nhãn M3) |
| 2. Trần phân biệt | Q là phần thêm lớn nhất; 15 Hz thêm ít, chỉ ở tủ lạnh. Trần còn thấp trừ tủ kimchi (06) và tủ lạnh ở 15 Hz | M3(ii) TPR tại FPR 1%: p_15s 0,01; p_1hz 0,05; pq_1hz 0,31; pq_15hz 0,36. AUC âm khó: 0,56; 0,77; 0,93; 0,93. Theo lớp ở pq_1hz: kimchi 0,63 (hộ 06 0,85, hộ 18 0,41), tủ lạnh 0,34, TV 0,33, máy giặt 0,31, máy lọc nước 0,07, nồi cơm 0,06. Tủ lạnh ở pq_15hz 0,91 |
| 3. Cần bao nhiêu sự kiện | Tủ lạnh chạm trần sau 20–40 sự kiện (0,5–0,9 ngày, pq_1hz); TV 20–80 sự kiện (2–17 ngày); máy giặt 80 sự kiện (9 ngày); kimchi (hộ 18) 5 sự kiện, trần 0,19. Nồi cơm không có trần ở mọi nhánh. Nhiều cặp không chạy được n = 80, nên n₉₀ không đánh giá được | n₉₀ ở pq_1hz: 02/tủ lạnh 20 (0,5 ngày), 15/tủ lạnh 40 (0,9 ngày), 18/tủ lạnh không đánh giá được (n lớn nhất khả thi 20); TV 02: 80 (17,1 ngày), 15: 80 (2,0), 18: 20 (2,7), 11: không đánh giá được; máy giặt 02: 80 (9,0 ngày), 18: không đánh giá được. Chỉ 12 cặp có đủ ≥14 ngày |
| 4. kWh theo dõi được | Chỉ tủ kimchi và máy giặt qua mức 0,60. Phần lớn giới hạn là định nghĩa đoạn ON, không phải bộ dò | M5 ở pq_1hz (trần): kimchi 0,86 (0,94); máy giặt 0,80 (0,85); tủ lạnh 0,33 (0,47); TV 0,15 (0,25); nồi cơm 0,08 (0,12); máy lọc nước 0,05 (0,11). M5 của đối chứng: 0 |

Tủ kimchi: "không có trần" không còn đúng ở pq_1hz (xem Điều bất ngờ). Ở pq_1hz kimchi đạt M3(ii) 0,63, nhưng hộ 18 chỉ 0,41 và n₉₀ của hộ đó đọc ở n = 80 cho trần 0,19.

## V0 trên hộ phát triển

| Nhánh | Cấu hình đã khóa tạm | Trung vị R^dịch | Trung vị M5^dịch | V0 |
|---|---|---:|---:|---|
| p_15s | settle 2, dp_min 30 | 0,040 | 0,00 | đạt |
| p_1hz | settle 2, dp_min 10 | 0,037 | 0,00 | đạt |
| pq_1hz | settle 2, dp_min 10 | 0,037 | 0,00 | đạt |
| pq_15hz | settle 1, dp_min 10 | 0,029 | 0,00 | đạt |

p_15s đạt V0 vì luật chọn, không phải vì tín hiệu: luật chọn lấy cấu hình có R^dịch ≤ 0,05 (nay cả M5^dịch ≤ 0,05), nên nhánh này đạt V0 theo cấu tạo. Theo M1 thuần, dp_min 10 cho R^dịch 0,068 (trượt). Biên mỏng ở nhánh 1 Hz (0,037 so với 0,05). Nếu dùng τ = 15 s cho cả nhánh 1 Hz (độ nhạy), R^dịch lên 0,14 và V0 trượt, nên τ = 15 s chỉ dùng cho p_15s. R^dịch theo cặp lên tới 0,15 ở hộ có tổng dày cạnh (11/nồi cơm); hộ khóa có thể làm V0 trượt ở vài nhánh. Spec nói khi đó dừng và báo, không sửa trên hộ khóa.

## Cổng đăng ký trước: đạt được hay cần đổi

CI là bootstrap theo hộ trên năm hộ; chỉ dùng độ rộng CI. Với 15 hộ khóa, độ rộng sẽ nhỏ hơn khoảng 0,6 lần. C1–C3 nay qua khi p Holm < 0,05 cùng với ngưỡng và CI.

| Cổng | Ngưỡng | Giá trị dev, CI 95% | Đánh giá |
|---|---:|---|---|
| V0 | ≤ 0,05 | 0,029–0,040 | Đạt được, biên mỏng ở 1 Hz |
| C1 (1 Hz so với 15 s, M1) | ≥ 0,10 | 0,486 [0,348; 0,501], p Holm 0 | Thừa biên. Giữ |
| C2 (Q, M3(ii)) | ≥ 0,05 | 0,207 [0,159; 0,334], p Holm 0 | Đạt được. Giữ |
| C3 (15 Hz, M3(ii)) | ≥ 0,05 | 0,021 [0,018; 0,039], p Holm 0,019 | Không qua: M3 pq_1hz của kimchi tăng nên phần 15 Hz thêm còn nhỏ hơn. Kết quả phụ thuộc lớp (tủ lạnh +0,57, máy lọc nước +0,43 với một cặp, kimchi −0,14, TV và máy giặt ≈ 0, nồi cơm ≈ 0). Giữ ngưỡng, báo thêm theo lớp (A4) |
| C4 (trùng tải) | ≥ 0,10 | 0,134 [0,108; 0,200] | Đạt được, cận dưới sát 0,10 |
| C5 (21 ngày; mẫu số mọi cặp ≥14 ngày) | ≥ 80% cặp | pq_1hz: tủ lạnh 2/3, kimchi 1/1, nồi cơm 0/2, TV 3/4, máy giặt 1/2; pq_15hz: 2/3, 1/1, 0/2, 3/4, 0/2 | Không lớp nào có thể qua trừ kimchi (1 cặp): nhiều cặp không chạy được n = 80 |
| C6 (khả thi theo lớp) | M1 ≥ 0,60; M3(ii) ≥ 0,50; M5 / trần M5 ≥ 0,80 | pq_1hz: kimchi qua (0,94; 0,63; 0,92). pq_15hz: tủ lạnh qua (0,81; 0,91; 0,82) | M3(ii) là vế chặn ở các lớp khác (≤ 0,34 ở pq_1hz) |
| N (≥ 3 lớp qua C6 ở pq_1hz) | 3 lớp | 1 lớp (kimchi) | Không qua |

Các cặp không có M3 (ít hơn 10 cạnh lên khớp) nay tính 0 ở C6; ở dev chỉ 06/máy giặt ở p_15s.

## Điều bất ngờ

- Thước đo E0 hỏng nhiều hơn dự kiến, nhưng tín hiệu tốt hơn dự kiến: tủ kimchi E0 gần như không dò được (0,00–0,05 phủ) mà theo thước mới đạt M1 0,94 ở 1 Hz. Máy giặt 0,95. 0/11 của E0 phần lớn là lỗi đo (chu kỳ làm việc, đơn vị đếm lệch, đối chứng bằng thật).
- Tủ kimchi là chỗ số liệu đổi nhiều nhất sau phản biện R1: trước sửa lỗi nhãn "khác" (cạnh của chính X bị tính là âm khó), M3(ii) ở pq_1hz là 0,07 và tôi đã viết "không có trần". Sau sửa là 0,63 (hộ 06: 0,85; hộ 18: 0,41). Kết luận "tủ kimchi không có trần" **không còn đứng vững** ở pq_1hz; vẫn đúng ở p_15s (0,01) và p_1hz (0,12).
- ENERTALK rơi 1,9–4,5% số giây hợp lệ thành lỗ ngắn (trung vị 1 s, p90 4–5 s) và ổ cắm đôi khi trả 0 W trong 1–2 s giữa lúc đang chạy. Luật E0 (cả 15 giây phải hợp lệ) làm hỏng 9–23% số khe 15 s (đo trên cache) và cắt đoạn ON của ổ thành hàng nghìn mảnh. Phải sửa bốn chỗ (lấp lỗ ổ, sự kiện cạnh lỗ không xác định, khe 15 s trung bình giây hợp lệ, cầu nối đoạn ON); xem design-log.
- Nồi cơm là chuỗi xung IH (khoảng 1000 W bật 8 s, 88 W tắt 3–4 s), 23k–89k cạnh lên mỗi hộ, không phải máy hai trạng thái. Chỉ 5/17 cặp có cạnh lên và xuống cân bằng (≤0,1): hai cạnh lên/xuống của tủ lạnh hộ 18 lệch 41 so với 759 (chưa rõ nguyên nhân, có thể bật mềm theo dốc dài: ổ cắm chỉ thấy bước ≥25 W khi tắt), tủ lạnh hộ 06 và máy lọc nước cũng thế. Trần M5 của hai tủ lạnh đó 0,05 và 0,16.
- 15 Hz không thêm gì cho việc dò (M1 như 1 Hz vì sự kiện thật chỉ có 1 Hz) nhưng thêm rất nhiều cho nhận diện tủ lạnh: TPR 0,34 lên 0,91, từ quá độ khởi động máy nén. Ở nồi cơm, máy lọc nước và TV không thêm gì; ở kimchi 15 Hz thấp hơn 1 Hz (0,49 so với 0,63; hộ 18 chỉ 0,11 so với 0,41), chưa rõ vì sao.
- Lưới cấu hình ban đầu dính mép (mọi nhánh chọn dp_min 15, settle 2); mở rộng xuống 10 W và settle 1 s cho nhánh 15 Hz chọn settle 1.
- Thời gian chạy: X2 mất 195 s (5 hộ, ba tiến trình), không phải 1–1,5 giờ; X3 12 s, X4 16 s, X5 1 s; X1 40 s.
- M1 của p_1hz và pq_1hz bằng nhau theo cấu tạo (bộ tìm cạnh E0 chọn cạnh theo |dP|, Q chỉ vào đặc trưng); khác biệt giữa hai nhánh chỉ ở M3.

## X0: dữ liệu

Mọi zip trong 22 file khớp md5 với `manifest.json` (chỉ so md5 cả file). Zip 07 bị cụt (856.902.400 byte, đủ là 961.500.138) khi bắt đầu; `dl_enertalk.sh` đã tiếp tục tải bằng `curl -C -` và khớp (78b09164...). Zip 20 (1.122.378.817 byte) và 21 (1.495.285.638 byte) đã tải xong từ trước và khớp.

## X1: kiểm định lỗi đo E0 (từ `analysed.pkl`)

Tên ổ ở năm hộ dev: fridge, kimchi-fridge, rice-cooker, tv, washing-machine, water-purifier (không có microwave). Danh sách lớp chốt: fridge, kimchi-fridge, rice-cooker, washing-machine, tv, microwave, water-purifier. θ_X = max(15 W, 0,2 × p95 ON) giữ nguyên: ở 0,1 số cạnh lên của TV và máy giặt gấp 2–8 lần, ở 0,5 tủ lạnh, TV và máy giặt còn khoảng một nửa hoặc ít hơn, tủ kimchi gần như không đổi.

| Hộ | Ổ | Chu kỳ làm việc | Công suất ON trung vị (W) | p95 ON (W) | θ_X (W) |
|---|---|---:|---:|---:|---:|
| 11 | rice-cooker | 0.31 | 81 | 282 | 57 |
| 11 | tv | 0.20 | 36 | 36 | 15 |
| 15 | fridge | 0.65 | 148 | 192 | 38 |
| 15 | tv | 0.47 | 279 | 289 | 58 |
| 18 | fridge | 0.76 | 77 | 124 | 25 |
| 18 | kimchi-fridge | 0.41 | 89 | 127 | 25 |
| 18 | tv | 0.14 | 166 | 176 | 35 |
| 18 | washing-machine | 0.02 | 157 | 2202 | 440 |
| 02 | fridge | 0.66 | 112 | 138 | 28 |
| 02 | rice-cooker | 0.28 | 55 | 326 | 65 |
| 02 | tv | 0.06 | 131 | 141 | 28 |
| 02 | washing-machine | 0.02 | 111 | 209 | 42 |
| 06 | fridge | 0.95 | 86 | 254 | 51 |
| 06 | kimchi-fridge | 0.48 | 23 | 210 | 42 |
| 06 | tv | 0.35 | 51 | 74 | 15 |
| 06 | washing-machine | 0.05 | 102 | 1755 | 351 |
| 06 | water-purifier | 0.12 | 100 | 125 | 25 |

Lỗi đo (a) đã xác nhận, nhánh pq_1hz của E0:

| Cặp | Lượt thật | Lượt gán (pq_1hz) | Gán/thật | Lượt dò bắt đầu trong mỗi lượt thật (trung vị / p90) | Phủ thật | Phủ đối chứng | Chênh |
|---|---:|---:|---:|---|---:|---:|---:|
| 11/rice-cooker | 60 | 2111 | 35.18 | 940.5 / 4597 | 0.13 | 0.10 | 0.02 |
| 15/fridge | 1474 | 24141 | 16.38 | 5 / 75 | 0.97 | 0.93 | 0.04 |
| 18/fridge | 923 | 3390 | 3.67 | 3 / 9 | 0.98 | 0.98 | -0.00 |
| 18/kimchi-fridge | 3863 | 164 | 0.04 | 1 / 2 | 0.05 | 0.05 | 0.01 |
| 18/washing-machine | 35 | 58 | 1.66 | 39 / 189 | 0.47 | 0.03 | 0.44 |
| 02/fridge | 1089 | 4609 | 4.23 | 2 / 10 | 0.96 | 0.95 | 0.01 |
| 02/rice-cooker | 46 | 508 | 11.04 | 129 / 256 | 0.03 | 0.02 | 0.01 |
| 02/washing-machine | 57 | 124 | 2.18 | 3 / 34 | 0.51 | 0.10 | 0.41 |
| 06/fridge | 86 | 2794 | 32.49 | 20.5 / 168 | 0.99 | 0.97 | 0.02 |
| 06/kimchi-fridge | 1677 | 4 | 0.00 | 1 / 3 | 0.00 | 0.00 | 0.00 |
| 06/washing-machine | 13 | 7 | 0.54 | 83 / 207 | 0.05 | 0.01 | 0.04 |

- Lượt gán gấp 2–35 lần lượt thật ở tủ lạnh và nồi cơm: bộ dò tách từng chu kỳ máy nén, lượt thật gộp khoảng tắt dưới 120 s.
- Phủ của tủ lạnh 0,96–0,99 trong khi đối chứng 0,93–0,98: chênh ≤0,04. Phủ tủ lạnh đo chu kỳ làm việc, không đo việc dò. Máy giặt có chênh thật (0,41–0,44).
- Tủ kimchi: lượt gán 0–4% lượt thật. Nó ít trùng với ổ khác (cạnh lên của kimchi chỉ 1–2% có cạnh ổ khác trong ±10 s), nên lỗi của E0 không phải do trùng mà do luật đếm.

## X2: sự kiện thật và số lên/xuống

| Cặp | Cạnh lên | Cạnh xuống | |lên−xuống|/lên | Cân bằng (≤0,1) | Khoảng tắt/lỗ được lấp | Đoạn ON |
|---|---:|---:|---:|---|---:|---:|
| 11/rice-cooker | 88978 | 48947 | 0.45 | không | 2548 | 110634 |
| 11/tv | 68 | 67 | 0.01 | có | 0 | 92 |
| 15/fridge | 2911 | 3027 | 0.04 | có | 7 | 2041 |
| 15/tv | 2571 | 2324 | 0.10 | có | 1 | 587 |
| 18/fridge | 41 | 759 | 17.51 | không | 14 | 1171 |
| 18/kimchi-fridge | 3672 | 3638 | 0.01 | có | 1 | 4417 |
| 18/tv | 393 | 245 | 0.38 | không | 1 | 156 |
| 18/washing-machine | 104 | 42 | 0.60 | không | 228 | 424 |
| 02/fridge | 1486 | 1667 | 0.12 | không | 5 | 1458 |
| 02/rice-cooker | 22541 | 25826 | 0.15 | không | 1 | 57789 |
| 02/tv | 181 | 139 | 0.23 | không | 2 | 47 |
| 02/washing-machine | 673 | 895 | 0.33 | không | 999 | 3274 |
| 06/fridge | 73 | 46 | 0.37 | không | 0 | 121 |
| 06/kimchi-fridge | 1094 | 1115 | 0.02 | có | 0 | 1304 |
| 06/tv | 122 | 82 | 0.33 | không | 0 | 72 |
| 06/washing-machine | 90 | 33 | 0.63 | không | 71 | 440 |
| 06/water-purifier | 121 | 11 | 0.91 | không | 0 | 32 |

Chỉ 5/17 cặp cân bằng. Nồi cơm (xung IH), tủ lạnh 06 và 18 (bật mềm), máy lọc nước (chỉ thấy 11 xuống trong 121 lên) và máy giặt (nhiều mức) phải đọc theo cạnh lên và xuống riêng; thước M1 báo riêng hai hướng. Không tách bậc tải nhiều mức, vì đo theo cạnh vẫn có ý nghĩa; quyết định tách bậc hoãn đến L1.

## Hạn chế của lần chạy này

- Năm hộ, 17 cặp; hộ 06 chỉ 10 ngày hợp lệ nên không vào M4.
- Số trên tính trên `x3_detect.json` và `x4_ident.json` do mã đã được sửa nhiều lần trên chính các hộ này (design-log liệt kê). Không dùng làm bằng chứng.
- Ngày của M4 tính bằng n90 chia số sự kiện khớp mỗi ngày (không phải số sự kiện thật).
- Đặc trưng quá độ 15 Hz lấy từ cạnh dò trên tổng, độ lệch thời điểm cạnh dưới 1 mẫu có thể làm lệch vọt lố; chưa kiểm.

<!-- tables -->
## Bảng số liệu (tự sinh từ dev-results.json)

### Bốn nhánh

| Nhánh | Cấu hình | V0 R^dịch | V0 M5^dịch | V0 | Trung vị M1 | M1 lên | M1 xuống | M1b | M3(ii) TPR | M3(ii) AUC | M5 | Trần M5 |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p_15s | s2_d30 | 0.04 | 0.00 | đạt | 0.19 | 0.13 | 0.27 | 0.35 | 0.01 | 0.56 | 0.07 | 0.25 |
| p_1hz | s2_d10 | 0.04 | 0.00 | đạt | 0.79 | 0.79 | 0.87 | 0.22 | 0.05 | 0.77 | 0.17 | 0.25 |
| pq_1hz | s2_d10 | 0.04 | 0.00 | đạt | 0.79 | 0.79 | 0.87 | 0.22 | 0.31 | 0.93 | 0.17 | 0.25 |
| pq_15hz | s1_d10 | 0.03 | 0.00 | đạt | 0.79 | 0.74 | 0.86 | 0.09 | 0.36 | 0.93 | 0.15 | 0.25 |

### Theo lớp (trung vị các cặp): M1 / M3(ii) TPR / M5 / trần M5 / M5 theo trần

| Lớp | Cặp | p_15s | p_1hz | pq_1hz | pq_15hz |
|---|---:|---|---|---|---|
| fridge | 4 | 0.46 / 0.00 / 0.18 / 0.47 / 0.44 | 0.85 / 0.02 / 0.33 / 0.47 / 0.78 | 0.85 / 0.34 / 0.33 / 0.47 / 0.78 | 0.81 / 0.91 / 0.35 / 0.47 / 0.82 (C6) |
| kimchi-fridge | 2 | 0.69 / 0.01 / 0.52 / 0.94 / 0.55 | 0.94 / 0.12 / 0.86 / 0.94 / 0.92 | 0.94 / 0.63 / 0.86 / 0.94 / 0.92 (C6) | 0.89 / 0.49 / 0.76 / 0.94 / 0.82 |
| rice-cooker | 2 | 0.09 / 0.02 / 0.00 / 0.12 / 0.01 | 0.59 / 0.03 / 0.08 / 0.12 / 0.58 | 0.59 / 0.06 / 0.08 / 0.12 / 0.58 | 0.41 / 0.03 / 0.03 / 0.12 / 0.12 |
| tv | 5 | 0.11 / 0.00 / 0.06 / 0.25 / 0.11 | 0.68 / 0.05 / 0.15 / 0.25 / 0.83 | 0.68 / 0.33 / 0.15 / 0.25 / 0.83 | 0.66 / 0.31 / 0.15 / 0.25 / 0.49 |
| washing-machine | 3 | 0.16 / 0.14 / 0.25 / 0.85 / 0.25 | 0.95 / 0.01 / 0.80 / 0.85 / 0.94 | 0.95 / 0.31 / 0.80 / 0.85 / 0.94 | 0.72 / 0.33 / 0.76 / 0.85 / 0.90 |
| water-purifier | 1 | 0.47 / 0.00 / 0.03 / 0.11 / 0.26 | 0.82 / 0.05 / 0.05 / 0.11 / 0.47 | 0.82 / 0.07 / 0.05 / 0.11 / 0.47 | 0.80 / 0.50 / 0.00 / 0.11 / 0.00 |

### M4: số sự kiện và số ngày để chạm 90% giá trị ở n = 80 (theo cặp, chỉ hộ ≥14 ngày)

| Cặp | p_15s | p_1hz | pq_1hz | pq_15hz |
|---|---|---|---|---|
| 02/fridge | không có trần (TPR 0.07) | không có trần (TPR 0.01) | n90 20, 0.5 ngày, trần 0.15, n lớn nhất 80 | n90 40, 0.9 ngày, trần 0.86, n lớn nhất 80 |
| 15/fridge | không có trần (TPR 0.01) | n90 10, 0.2 ngày, trần 0.20, n lớn nhất 80 | n90 40, 0.9 ngày, trần 0.39, n lớn nhất 80 | n90 40, 0.8 ngày, trần 0.58, n lớn nhất 80 |
| 18/fridge | n90 không đánh giá được (n lớn nhất khả thi 10) | n90 không đánh giá được (n lớn nhất khả thi 20) | n90 không đánh giá được (n lớn nhất khả thi 20) | n90 không đánh giá được (n lớn nhất khả thi 20) |
| 18/kimchi-fridge | không có trần (TPR 0.01) | không có trần (TPR 0.06) | n90 5, 0.1 ngày, trần 0.19, n lớn nhất 80 | n90 10, 0.1 ngày, trần 0.10, n lớn nhất 80 |
| 02/rice-cooker | không có trần (TPR 0.01) | không có trần (TPR 0.02) | không có trần (TPR 0.01) | không có trần (TPR 0.02) |
| 11/rice-cooker | không có trần (TPR 0.01) | không có trần (TPR 0.01) | không có trần (TPR 0.03) | không có trần (TPR 0.01) |
| 02/tv | n90 không đánh giá được (n lớn nhất khả thi 20) | không có trần (TPR 0.04) | n90 80, 17.1 ngày, trần 0.17, n lớn nhất 80 | n90 5, 1.1 ngày, trần 0.15, n lớn nhất 80 |
| 11/tv | n90 không đánh giá được (n lớn nhất khả thi -) | n90 không đánh giá được (n lớn nhất khả thi 10) | n90 không đánh giá được (n lớn nhất khả thi 10) | n90 không đánh giá được (n lớn nhất khả thi 20) |
| 15/tv | không có trần (TPR 0.01) | không có trần (TPR 0.06) | n90 80, 2.0 ngày, trần 0.14, n lớn nhất 80 | n90 80, 2.0 ngày, trần 0.14, n lớn nhất 80 |
| 18/tv | n90 không đánh giá được (n lớn nhất khả thi 40) | không có trần (TPR 0.04) | n90 20, 2.7 ngày, trần 0.50, n lớn nhất 80 | n90 80, 11.1 ngày, trần 0.49, n lớn nhất 80 |
| 02/washing-machine | không có trần (TPR 0.00) | không có trần (TPR 0.01) | n90 80, 9.0 ngày, trần 0.24, n lớn nhất 80 | n90 không đánh giá được (n lớn nhất khả thi 20) |
| 18/washing-machine | n90 không đánh giá được (n lớn nhất khả thi -) | n90 không đánh giá được (n lớn nhất khả thi 40) | n90 không đánh giá được (n lớn nhất khả thi 40) | n90 không đánh giá được (n lớn nhất khả thi 40) |

### Cổng đăng ký trước (trên hộ phát triển, chỉ để xem độ rộng CI)

| Cổng | Trung vị | CI 95% | Rộng | Ngưỡng | Cặp | p (Holm) | Đạt |
|---|---:|---|---:|---:|---:|---:|---|
| C1 | 0.486 | [0.348; 0.501] | 0.153 | 0.1 | 17 | 0.000 | có |
| C2 | 0.207 | [0.159; 0.334] | 0.175 | 0.05 | 17 | 0.000 | có |
| C3 | 0.021 | [0.018; 0.039] | 0.020 | 0.05 | 17 | 0.019 | không |
| C4 | 0.134 | [0.108; 0.200] | 0.093 | 0.1 | 17 | - | có |

Cổng N: C6 qua ở pq_1hz cho 1 lớp (kimchi-fridge); cần ≥3.

### C5 theo lớp (≥80% cặp đủ ≥14 ngày có n90 ≤ 21 ngày; mẫu số là mọi cặp đủ ngày)

| Lớp | p_15s | p_1hz | pq_1hz | pq_15hz |
|---|---|---|---|---|
| fridge | 0/3 | 1/3 | 2/3 | 2/3 |
| kimchi-fridge | 0/1 | 0/1 | 1/1 | 1/1 |
| rice-cooker | 0/2 | 0/2 | 0/2 | 0/2 |
| tv | 0/4 | 0/4 | 3/4 | 3/4 |
| washing-machine | 0/2 | 0/2 | 1/2 | 0/2 |
| water-purifier | - | - | - | - |

### Cặp không đánh giá được M3 (tính 0 ở C6)

- p_15s: 06/washing-machine
- p_1hz: không
- pq_1hz: không
- pq_15hz: không

Thời gian chạy (s): {"events": 13, "detect": 13, "ident": 29, "report": 2}
