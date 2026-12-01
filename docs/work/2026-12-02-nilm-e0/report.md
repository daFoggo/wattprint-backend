# E0: trần dò và trần nối lượt chạy trên ENERTALK

**STOP: drop the main direction, move to the 15 s P -> 15 Hz P+Q limit study** (0/11 cặp qua cổng, GO từ 7, dừng ở 4). Cổng Q: qua về mặt kỹ thuật, không phải bằng chứng Q giúp ích.

Cấu hình chọn trên chính dữ liệu chấm nên đây là trần lạc quan.
Không tuyên bố về chuyển hộ, Việt Nam, điều hòa hay ý nghĩa thống kê.

## Bốn nhánh

| Nhánh | dp_min | settle | tol | Cặp qua (sau đối chứng) | Phủ trung vị | Precision trung vị |
|---|---:|---:|---:|---:|---:|---:|
| p_15s | 60 | 2 | 0.15 | 0/11 | 0.08 | 0.01 |
| p_1hz | 15 | 5 | 0.15 | 0/11 | 0.49 | 0.04 |
| pq_1hz | 60 | 2 | 0.15 | 0/11 | 0.47 | 0.09 |
| pq_15hz | 30 | 5 | 0.15 | 0/11 | 0.49 | 0.03 |

## pq_1hz theo cặp

| Cặp | Lượt thật | Lượt gán | Phủ kWh | Precision | Đối chứng qua | Đạt |
|---|---:|---:|---:|---:|---|---|
| 02/fridge | 1089 | 4609 | 0.96 | 0.59 | không | không |
| 02/rice-cooker | 46 | 508 | 0.03 | 0.19 | không | không |
| 02/washing-machine | 57 | 124 | 0.51 | 0.03 | không | không |
| 06/fridge | 86 | 2794 | 0.99 | 0.81 | có | không |
| 06/kimchi-fridge | 1677 | 4 | 0.00 | 0.02 | không | không |
| 06/washing-machine | 13 | 7 | 0.05 | 0.00 | không | không |
| 11/rice-cooker | 60 | 2111 | 0.13 | 0.09 | không | không |
| 15/fridge | 1474 | 24141 | 0.97 | 0.39 | không | không |
| 18/fridge | 923 | 3390 | 0.98 | 0.65 | không | không |
| 18/kimchi-fridge | 3863 | 164 | 0.05 | 0.02 | không | không |
| 18/washing-machine | 35 | 58 | 0.47 | 0.00 | không | không |

## Báo thêm

Precision bộ dò: tỷ lệ lượt gán được cho một ổ nào đó (cận dưới), theo hộ.

| Hộ | p_15s | p_1hz | pq_1hz | pq_15hz |
|---|---:|---:|---:|---:|
| 02 | 0.96 | 0.26 | 0.80 | 0.47 |
| 06 | 0.59 | 0.38 | 0.63 | 0.51 |
| 11 | 0.05 | 0.07 | 0.03 | 0.03 |
| 15 | 0.54 | 0.41 | 0.55 | 0.50 |
| 18 | 0.82 | 0.40 | 0.63 | 0.51 |

Cặp TV (ngoài N, pq_1hz):

| Cặp | Lượt thật | Lượt gán | Phủ kWh | Precision |
|---|---:|---:|---:|---:|
| 02/tv | 21 | 255 | 0.95 | 0.02 |
| 06/tv | 41 | 99 | 0.48 | 0.04 |
| 11/tv | 72 | 1508 | 0.84 | 0.02 |
| 15/tv | 222 | 1593 | 0.90 | 0.03 |
| 18/tv | 97 | 596 | 0.61 | 0.06 |

## Cổng Q (pq_1hz so với p_1hz)

Phủ trung vị 0.4703 so với 0.4855; precision trung vị 0.0914 so với 0.0411.

- Biên: precision +0.0503 so với ngưỡng +0.05 (dư +0.0003); phủ -0.0152 so với giới hạn mất -0.02 (còn +0.0048).
- Trung vị precision pq_1hz 0.0914 so với cổng cặp 0.8 (thấp hơn 9 lần); p_1hz 0.0411 (thấp hơn 19 lần). Hai nhánh đều xa cổng cặp.
- Kết quả phụ thuộc cách chọn cấu hình. Chọn cấu hình đếm số cặp qua trước đối chứng dịch: pq_1hz đếm 1 cặp qua, rồi đối chứng hủy cặp đó.
- Loại cặp bị hủy khỏi phép chọn: mọi cấu hình hòa; chọn pq_1hz #2 (dp_min 15, settle 5, tol 0.15), p_1hz #2 (dp_min 15, settle 5, tol 0.15); cổng Q không qua (phủ +0.0075, precision -0.0112).
- Cùng cấu hình #8 (dp_min 60, settle 2, tol 0.15) ở cả hai nhánh: cổng Q qua nhờ phủ (phủ +0.0573, precision +0.0089); 1/12 cấu hình dùng chung qua cổng.

Kết luận: cổng Q qua về mặt kỹ thuật, không phải bằng chứng Q giúp ích.
