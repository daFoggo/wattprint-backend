# E0: trần dò và trần nối lượt chạy trên ENERTALK

**STOP: drop the main direction, move to the 15 s P -> 15 Hz P+Q limit study** (0/11 cặp qua cổng, GO từ 7, dừng ở 4). Cổng Q: giữ tuyên bố Q.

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

## Cổng Q (pq_1hz so với p_1hz)

Phủ trung vị 0.47 so với 0.49; precision trung vị 0.09 so với 0.04. Kết quả: qua.
