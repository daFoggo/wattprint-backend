# Cập nhật quyết định sau E0

Ngày 2026-12-02. Nguồn: [E0 spec](../2026-12-02-nilm-e0/spec.md), [report](../2026-12-02-nilm-e0/report.md), `results.json`, `scripts/nilm_e0.py`.

**Kết quả: STOP, giữ nguyên.** 0/11 cặp qua cổng. Ngưỡng dừng là ≤4. Hướng chính (nối lượt chạy từ P+Q 1 Hz, chấm theo ngày 1–21) dừng đúng như đã đăng ký trước. Bước tiếp theo là bài đo giới hạn ([spec](../2026-12-02-nilm-limit/spec.md)).

## E0 cho thấy gì và không cho thấy gì

| Cho thấy | Không cho thấy |
|---|---|
| Với bộ dò Hart hai trạng thái và luật gán lượt của E0, không nhánh tín hiệu nào cho cặp nào qua cổng, kể cả cấu hình chọn trên chính dữ liệu chấm | Nối lượt chạy là bất khả thi về nguyên tắc |
| Lượt dò bị vỡ vụn so với lượt thật (bảng dưới) | Q giúp hay không giúp: cổng Q "qua" nhưng nằm trên một thước không hợp lệ |
| Tủ kimchi gần như không xuất hiện trong mọi nhánh | Giới hạn nằm ở tín hiệu hay ở bộ dò: E0 chưa tách được |
| P 15 s phủ ít hơn hẳn 1 Hz ở máy giặt (0,03–0,18 so với 0,47–0,52) | Kết luận nào về hộ khóa, Việt Nam hay điều hòa |

## Vì sao 0/11 (nhánh pq_1hz, cấu hình chọn dp_min 60, settle 2, tol 0,15)

| Cặp | Lượt thật | Lượt gán | Gán/thật | Phủ | Precision | Đối chứng phủ/precision | Chẩn đoán |
|---|---:|---:|---:|---:|---:|---|---|
| 02/fridge | 1089 | 4609 | 4,2 | 0,96 | 0,59 | 0,95 / 0,61 | Vỡ vụn; đối chứng bằng thật |
| 06/fridge | 86 | 2794 | 32 | 0,99 | 0,81 | 0,97 / 0,82 (qua) | Qua cổng nhưng bị loại vì đối chứng cũng qua |
| 15/fridge | 1474 | 24141 | 16 | 0,97 | 0,39 | 0,93 / **0,68** | Đối chứng cao hơn thật |
| 18/fridge | 923 | 3390 | 3,7 | 0,98 | 0,65 | 0,98 / 0,72 | Như trên |
| 11/rice-cooker | 60 | 2111 | 35 | 0,13 | 0,09 | 0,10 / 0,01 | Máy nhiều trạng thái; tải khác lọt vào lượt hâm |
| 02/rice-cooker | 46 | 508 | 11 | 0,03 | 0,19 | 0,02 / 0,03 | Như trên |
| 02/washing-machine | 57 | 124 | 2,2 | 0,51 | 0,03 | 0,10 / 0,00 | Phủ một nửa, nối gần 0 |
| 18/washing-machine | 35 | 58 | 1,7 | 0,47 | 0,00 | 0,03 / 0,00 | Như trên |
| 06/washing-machine | 13 | 7 | – | 0,05 | 0,00 | – | Trượt theo luật: dưới 20 lượt; hộ 06 chỉ có 10/44 ngày hợp lệ |
| 06/kimchi-fridge | 1677 | 4 | 0,002 | 0,00 | 0,02 | – | Gần như không dò được |
| 18/kimchi-fridge | 3863 | 164 | 0,04 | 0,05 | 0,02 | – | Như trên |

Ở nhánh p_15s, 02/fridge qua với 0,98/0,92, nhưng đối chứng đạt 0,98/0,99. Cổng Q: precision trung vị 0,091 so với 0,041 (+0,050, đúng bằng ngưỡng), phủ 0,470 so với 0,485 (−0,015). Hai số này đến từ hai cấu hình khác nhau.

## Tách lỗi đo khỏi giới hạn tín hiệu

| Loại | Hiện tượng | Bằng chứng | Kiểm ở |
|---|---|---|---|
| (a) Lỗi đo | Luật gán (≥50% số giây ổ ON) tự thỏa với máy chạy gần như liên tục. Phủ của tủ lạnh đo chu kỳ làm việc, không đo việc dò | Đối chứng dịch 3 ngày 7 giờ vẫn cho phủ tủ lạnh 0,93–0,98 | X1 |
| (a) Lỗi đo | Lượt thật gộp các khoảng OFF <120 s, còn bộ dò tách từng chu kỳ máy nén. Đơn vị đếm hai bên không khớp | Gán/thật 3,7–32 ở tủ lạnh | X1 |
| (a) Lỗi đo | Mẫu âm gồm mọi lượt khác trong hộ, kể cả lượt không gán. Với máy hiếm, precision bị tỷ lệ nền kéo về gần 0 | Máy giặt có phủ 0,47–0,51 nhưng precision 0,00–0,03 | X1, X4 |
| (a) Lỗi đo | Cấu hình chọn trên dữ liệu chấm. Mỗi nhánh chọn một cấu hình khác nhau, nên cổng Q so hai cấu hình | `selected` = 8, 2, 8, 6 | Spec mới |
| (b) Giới hạn của phương pháp | Ghép hai trạng thái lên/xuống không mô tả được nồi cơm (nấu rồi hâm) và máy giặt | Phủ nồi cơm 0,03–0,13 ở mọi nhánh | X2 |
| (b) Có thể là giới hạn tín hiệu | Tủ kimchi: bước công suất nhỏ, hoặc trùng chu kỳ tủ lạnh | ≤164 lượt gán trên 1677–3863 lượt thật, mọi nhánh, kể cả dp_min 15 | X1, X3 |
| (b) Có thể là giới hạn tín hiệu | 15 s làm mất bước ngắn | Máy giặt: phủ 0,03–0,18 ở 15 s, 0,47–0,52 ở 1 Hz | X3 |

Phần lớn kết quả 0/11 do thước đo, không phải do tín hiệu. E0 không chứng minh được hướng chính sai. Nó chỉ cho thấy cách đo này không thể nói hướng chính đúng.

## Được phép và không được phép

| Được phép | Không được phép |
|---|---|
| Bài đo giới hạn theo spec mới, thiết kế trên 5 hộ phát triển | Chạy E0b: luật này chỉ áp dụng cho kết quả 5–6 cặp |
| Dùng `analysed.pkl` và `results.json` để chẩn đoán | Chấm lại E0 bằng thước mới rồi gọi hướng chính là GO |
| Đổi thước, cách định nghĩa sự kiện, bộ dò trước khi khóa. Mỗi thay đổi ghi vào `design-log.md` | Đổi ngưỡng 0,60/0,80/0,50 hay số cặp để cứu E0 |
| Tải zip 20, 21 và kiểm md5 (không đọc nội dung) | Mở 15 hộ khóa trước khi người dùng duyệt và có `lock.json` |
| Mở lại hướng phương pháp như một **nghiên cứu mới**, nếu cổng N của bài đo giới hạn qua; khi đó cần dữ liệu giữ lại mới | Dùng 15 hộ khóa cho cả bài giới hạn lẫn bài phương pháp |

## Tuyên bố tính mới

| Tuyên bố cũ ([novelty](papers/novelty.md)) | Sau E0 |
|---|---|
| (a) Đường học theo ngày, không nhãn | **Bỏ.** Hướng chính đã dừng |
| (b) So 15 s P → 15 Hz P+Q trên cùng hộ, cùng quy trình | **Giữ, thành tuyên bố chính.** Vẫn phải quét IEEE/Scholar (X6) |
| (c) Giao thức chấm rõ ràng | Giữ ở dạng giao thức đo nhận diện theo sự kiện, có đối chứng hợp lệ |
| Q có ích | **Chưa được nói.** Cổng Q của E0 qua trên thước không hợp lệ |
| Khám phá không cần xác nhận | Bỏ |

Mục "Chưa được tuyên bố" trong [decision](decision.md) vẫn giữ nguyên, thêm một dòng: không nêu cổng Q của E0 làm bằng chứng.
