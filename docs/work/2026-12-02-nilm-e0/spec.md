# E0: trần dò và trần nối lượt chạy trên ENERTALK

Approval: delegated. Lane L. Nguồn: [decision](../2026-12-02-nilm-self-discovery/decision.md), [báo cáo, mục E0](../2026-12-02-nilm-self-discovery/reports/NILM%20tự%20học%20hộ%20mới.md), [tính mới](../2026-12-02-nilm-self-discovery/papers/novelty.md). E0 là phép thử để loại hướng nghiên cứu, không phải bằng chứng thống kê. Đây không phải đánh giá trên hộ chưa xem.

## Dữ liệu và phạm vi hộ

| Mục | Quy định |
|---|---|
| Hộ được mở | **02, 06, 11, 15, 18**, không hộ nào khác. Hộ 00 và 05 đã dùng trước đây. 15 hộ còn lại bị khóa |
| Cách khóa | Code chỉ có hằng `DEV_HOMES`. Nếu hộ nằm ngoài tập này, code `raise PermissionError` trước khi tạo đường dẫn (không dùng `assert`, để vẫn chạy khi bật `-O`). Mọi member trong zip phải bắt đầu bằng `f"{house:02d}/"`. CLI không có tham số chọn hộ |
| Nguồn | `dataset/external/enertalk/zips/enertalk-dataset-XX.zip`, đọc thẳng từ zip, không giải nén |
| Cột | Giả định `timestamp` (ms, UTC), `active_power`, `reactive_power`. Bước kiểm tra phải xác nhận cả ba và dừng nếu thiếu |
| Ngày | Theo thư mục `YYYYMMDD`, cắt từng ngày riêng. `shortcut:` lượt chạy vắt qua nửa đêm bị cắt đôi; nối ngày liền nhau khi chuyển sang luồng nhiều ngày |

## 11 cặp thiết bị–hộ

| Hộ | fridge | kimchi-fridge | rice-cooker | washing-machine | Số cặp | tv (chỉ báo thêm) |
|---|---|---|---|---|---:|---|
| 02 | x | | x | x | 3 | x |
| 06 | x | x | | x | 3 | x |
| 11 | | | x | | 1 | x |
| 15 | x | | | | 1 | x |
| 18 | x | x | | x | 3 | x |
| **Tổng** | | | | | **11** | 5 |

Nếu tên file thực tế cho N ≠ 11: lập lại danh sách từ tên file với 4 lớp trên **trước** khi chấm, ghi vào `results.json.data_check`, và đổi ngưỡng sang tỷ lệ: GO khi ≥ ceil(7N/11), dừng khi ≤ floor(4N/11).

## Kiểm tra dữ liệu

| Phép đo | Quy định |
|---|---|
| Giây hợp lệ | Tổng có ≥10/15 mẫu, P và Q hữu hạn, mỗi ổ của cặp chấm có ≥1 mẫu |
| Ngày hợp lệ | Phủ chung ≥95% của 86 400 giây. Chỉ ngày hợp lệ được dùng |
| Lệch đồng hồ | Tương quan chéo giữa sai phân P tổng 1 Hz và sai phân tổng các ổ, trễ ±30 s, theo ngày. Nếu trung vị theo hộ có \|trễ\| ≥1 s thì dịch các ổ đúng bằng trễ đó và báo lại |
| Q | Q tổng phải có và không hằng trong ngày hợp lệ; nếu không, E0 dừng |
| Lượt thật | Ổ ≥**15 W** (theo Castangia). Gộp khoảng OFF <120 s, bỏ lượt <30 s. Cặp có <20 lượt thật hoặc không có ngày hợp lệ là **trượt** và vẫn nằm trong N |

## Bốn tín hiệu và bộ dò

| Nhánh | Đầu vào |
|---|---|
| `p_15s` | Trung bình P theo bin 15 s |
| `p_1hz` | Trung bình P theo giây |
| `pq_1hz` | Trung bình P và Q theo giây |
| `pq_15hz` | P và Q trên lưới 1/15 s |

Mọi nhánh dùng chung một bộ dò kiểu Hart, tham số theo W và giây:

1. Lọc trung vị với cửa sổ `settle`.
2. Tìm cạnh nơi \|ΔP\| ≥ `dp_min` và đạt cực đại cục bộ.
3. Ghép mỗi cạnh lên với cạnh xuống đầu tiên chưa dùng thỏa ‖Δ_xuống + Δ_lên‖ ≤ `tol`·‖Δ_lên‖ (vector P hoặc P+Q), trong 12 h.
4. Cho phép lượt chồng nhau.

Ngân sách dò tham số giống nhau cho mọi nhánh, 12 cấu hình: `dp_min` ∈ {15, 30, 60} W × `settle` ∈ {2, 5} s (tối thiểu 1 mẫu) × `tol` ∈ {0,15, 0,30}. Mỗi nhánh chọn **một** cấu hình chung cho 5 hộ, xếp theo: số cặp đạt, rồi trung vị phủ, rồi trung vị precision. Cấu hình chọn trên chính dữ liệu chấm nên kết quả là trần lạc quan. Lưu cả 12 cấu hình.

## Thước đo

| Thước | Định nghĩa |
|---|---|
| Gán lượt | Lượt dò r gán cho máy X khi: ≥50% số giây của r có X ≥15 W, X có tỷ lệ cao nhất, và \|ΔP_r\| trong [0,5; 2] × trung vị P của X trên phần trùng. Mỗi lượt tối đa một máy |
| Phủ kWh | Σ P_X tại các giây X ≥15 W nằm trong **hợp** các lượt gán cho X, chia Σ P_X tại các giây X ≥15 W |
| Precision nối | Các cặp lượt có ít nhất một lượt thuộc X. Dương: cả hai thuộc X. Âm: lượt kia không thuộc X, kể cả lượt không gán. d = ‖(Δln P/0,1, Δasinh(Q/50)/0,1, Δln thời lượng/0,5)‖₂, bỏ thành phần Q ở nhánh P. Precision tại ngưỡng d nhỏ nhất đạt recall ≥0,50 của cặp X–X (histogram 2 000 bin log). <2 lượt gán: cặp trượt |
| Đối chứng xáo thời gian | Dịch vòng chuỗi ổ của mỗi hộ 3 ngày 7 giờ 13 phút trên các giây hợp lệ nối liền, chấm lại cấu hình đã chọn. Nếu đối chứng của một cặp cũng qua cổng E0 thì cặp đó **không hợp lệ**: tính là trượt |
| Báo thêm | Precision bộ dò (tỷ lệ lượt gán được máy nào đó; cận dưới) và các cặp TV |

## Ngưỡng đăng ký trước (khóa trước khi chạy)

| Cổng | GO | NO-GO / hành động |
|---|---|---|
| **E0: tín hiệu** | ≥7/11 cặp: phủ ≥60% kWh **và** precision nối ≥0,80 tại recall 0,50 (P+Q 1 Hz) | ≤4/11: **dừng hướng chính**. 5–6: sửa bộ dò đúng một lần, rồi quyết |
| E0: Q | Trung vị phủ hoặc precision tăng ≥0,05 so với P 1 Hz; thước còn lại giảm ≤0,02 | Bỏ tuyên bố Q |

| Kết quả E0 trên 11 cặp | Hành động |
|---|---|
| ≥7 cặp phủ ≥60% kWh và precision nối ≥0,80 tại recall 0,50 | Viết spec phương pháp |
| 5–6 cặp | Sửa bộ dò đúng một lần (E0b, cùng ngưỡng, cùng đối chứng) |
| ≤4 cặp | Dừng, chuyển sang bài đo giới hạn 15 s P → 15 Hz P+Q |

## Areas of concern

- Cấu hình chọn trên dữ liệu chấm: chỉ là trần; qua cổng chỉ cho phép viết spec phương pháp.
- Tên cột Q và tên file ổ lấy từ Bảng 2 của bài dữ liệu, chưa mở zip.
- Thư mục ngày có thể theo KST, không UTC.
- Lệch đồng hồ: mã tương quan với tổng các ổ **được chấm** (fridge, kimchi-fridge, rice-cooker, washing-machine), bỏ tv và water-purifier, không phải tổng mọi ổ như bảng trên ghi. Lý do: các ổ không chấm thêm nhiễu cho tương quan, và đổi mã sẽ lệch với kết quả đã chạy. Không ảnh hưởng kết quả: trung vị trễ bằng 0 ở cả 5 hộ (`lag_median` trong results.json).

## Không tuyên bố

Không tuyên bố gì về chuyển hộ, Việt Nam, điều hòa hay ý nghĩa thống kê. Không dùng kết quả để chỉnh ngưỡng G0–G5.
