# Chọn chức năng cho báo cáo ĐBCLPM

Đối chiếu tài liệu nghiệp vụ (`docs/business/`, `docs/eval/legal/basis.md`) với code ngày 18/12/2026. Chọn: **tính tiền điện theo bậc**.

## Tiêu chí

Lấy từ yêu cầu đề (mục II.1, V.2, VII). Mỗi tiêu chí chấm 1 đến 5.

| Mã | Tiêu chí | Trọng số | Căn cứ trong đề |
|---|---|---|---|
| T1 | Quy tắc có văn bản, Expected Output có căn cứ | 20% | IV.1, VII.6 |
| T2 | Hợp một kỹ thuật hộp đen, ra 2–3 Test Case đúng chất kỹ thuật | 20% | II.1.4 |
| T3 | Có code thật, thuần (không cần DB), 3–8 điểm quyết định | 20% | II.1.5 "ưu tiên mã nguồn thực tế" |
| T4 | Tính tay Expected Output nhanh trên giấy | 15% | phiếu kiểm tra tại phòng thi, II.3 |
| T5 | Dùng lại khi ôn thi: dạng bài hay gặp, có tình huống đổi yêu cầu thật | 15% | V.2.1 đến V.2.4 |
| T6 | Trình bày gọn trong 4 trang | 10% | VI |

## Xếp hạng

| Hạng | Chức năng | Hộp đen | Hộp trắng (code) | T1 | T2 | T3 | T4 | T5 | T6 | Điểm |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Tính tiền điện theo bậc | Giá trị biên | `_tier_split`, `bill.py:34` | 5 | 5 | 5 | 5 | 5 | 5 | **5,00** |
| 2 | Vào nhà bằng mã mời | Bảng quyết định | `accept_invite`, `members.py:57` | 5 | 5 | 3 | 5 | 4 | 3 | 4,25 |
| 3 | Sửa hồ sơ nhà | Phân lớp tương đương, giá trị biên | không có nhánh (Pydantic), phải dùng mã giả | 5 | 5 | 1 | 5 | 4 | 5 | 4,05 |
| 4 | Theo dõi ngưỡng (watch) | Chuyển dịch trạng thái | `_check`, `watches.py:470` | 4 | 5 | 3 | 4 | 4 | 4 | 4,00 |
| 5 | Phát hiện dùng điện bất thường | Giá trị biên | `judge`, `detectors.py:189` | 3 | 4 | 5 | 3 | 3 | 3 | 3,60 |
| 6 | Kế hoạch tiết kiệm | Bảng quyết định | `_check_actions`, `plans.py:170` | 4 | 4 | 4 | 2 | 3 | 2 | 3,35 |

Đường dẫn code: `services/core/app/modules/billing/services/bill.py`, `services/account/account_service/services/members.py`, `services/core/app/modules/insight/services/`.

## Lý do từng hạng

1. **Tiền điện theo bậc.**
   - **Quy tắc:** có văn bản pháp lý là QĐ 2892/QĐ-BCT, áp dụng từ 1/11/2026. Biểu giá 5 bậc, chưa VAT: 1.901 / 2.289 / 2.894 / 3.456 / 3.844 đ/kWh, mốc 100 / 200 / 400 / 700 kWh. Biểu giá này khớp với dữ liệu migration `20261101_d7b3f9a2c6e4` (dòng 47).
   - **Hộp đen:** mốc bậc là biên tự nhiên. Ví dụ 100 kWh = 190.100 đ; 101 kWh = 192.389 đ; 200 kWh = 419.000 đ; 201 kWh = 421.894 đ (đều chưa VAT).
   - **Hộp trắng:** `_tier_split` chỉ 12 dòng, không cần database, có một vòng lặp, nhánh `to_kwh is None` và chốt `max(..., 0)`. Hợp với kiểm thử vòng lặp hoặc kiểm thử nhánh.
   - **Ôn thi:** đây là đề giá trị biên kinh điển. Còn có hai lần đổi yêu cầu thật để luyện mục V.2.4: biểu giá 6 bậc đổi sang 5 bậc ngày 1/11/2026, và VAT tăng từ 8% lên 10% từ 1/1/2027.
2. **Mã mời.** Các điều kiện tạo thành một bảng quyết định đẹp, mỗi luật có mã lỗi riêng: khách demo, quá 10 lần trong 15 phút, nhà đang đóng, mã sai/hết 7 ngày/đã dùng, đã có nhà, viewer được chuyển nhà. Điểm trừ: code chạy async và cần database, có tới khoảng 9 điểm quyết định, nên phần hộp trắng phải trích gọn. Bảng quyết định cũng dễ vượt 4 trang.
3. **Hồ sơ nhà.** Biên rất rõ: diện tích 1–10.000 m², số người 1–30, ngày chốt 1–28 (`schema_home.py:53-55`). Nhưng code là khai báo Pydantic, không có nhánh, nên phần hộp trắng phải dùng mã giả. Đề cho phép mã giả nhưng ưu tiên code thật.
4. **Watch.** Chuyển trạng thái rõ: `active` sang `fired`, `expired` hoặc `broken` (sau 3 lần đo lỗi liên tiếp). Code `_check` là async, có lỗi và cơ sở dữ liệu xen vào, nên khó trình bày ngắn gọn.
5. **Bất thường.** Hàm thuần và có nhiều nhánh, nhưng ngưỡng dựa trên mô hình P50/P95. Các giá trị `factor` và `min_vnd` không ghi trong tài liệu, nên Expected Output thiếu căn cứ.
6. **Kế hoạch tiết kiệm.** Có hai hàm thuần, nhưng kết luận tiến độ cần σ√n. Tính tay chậm, và giải thích dài.

## Phương án chốt

Một chức năng, một hàm, một quy tắc: tính tiền điện theo biểu giá 5 bậc (QĐ 2892), hàm `_tier_split` ở `bill.py:34`. Số tiền dưới đây chưa VAT, đã kiểm bằng script.

| Phần | Kỹ thuật | Test Case | Expected Output |
|---|---|---|---|
| Hộp đen | Giá trị biên quanh mốc 100 kWh | 0, 100, 101 kWh | 0 đ; 190.100 đ; 192.389 đ |
| Hộp trắng | Kiểm thử nhánh | 50, 750 kWh | 95.050 đ; 2.226.800 đ |
| Phụ lục cá nhân | Giá trị biên quanh mốc 700 kWh | 700 hoặc 701 kWh | 2.034.600 đ; 2.038.444 đ |

Hộp trắng xét ba quyết định trong mỗi lượt lặp: bậc có trần không (`to_kwh is None`), `min` lấy `kwh` hay lấy trần (`kwh < to_kwh`), `max` có chặn về 0 không (`top > from_kwh`). Ca 50 kWh phủ 5/6 nhánh (thiếu "`kwh` vượt trần"), ca 750 kWh phủ 4/6 (thiếu "`kwh` dưới trần" và "chặn về 0"). Gộp hai ca phủ đủ 6/6.

Giả định cần ghi: số kWh của kỳ do công tơ đo, người dùng không nhập, nên không có lớp kWh âm; kiểm ở mức hàm với số kWh cho trước.

Không xét: các phần cần mô hình (NILM, Wappi), vì Expected Output không cố định.
