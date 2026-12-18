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

Chốt ngày 2026-12-18: **gia nhập hộ bằng mã mời** (`accept_invite`, `services/account/account_service/services/members.py:57`). Tiền điện theo bậc chấm điểm cao hơn cho riêng báo cáo, nhưng chủ báo cáo muốn một chức năng để ôn đủ mọi kỹ thuật thi; mã mời có đủ bảng quyết định, chuyển trạng thái, giá trị biên, vòng lặp và luồng dữ liệu.

| Phần | Kỹ thuật | Test Case | Expected Output |
|---|---|---|---|
| Hộp đen | Bảng quyết định, 5 điều kiện, 6 luật | 3 Test Case: luật 5 và 6 (TC-HD-01), luật 1, luật 3; luật 2, 4 kiểm qua hộp trắng, đủ 6/6 luật | 409 `already_has_home` rồi 200, 403, 409 `home_closing` |
| Hộp trắng | Phủ nhánh và điều kiện con (phủ cấp 4), đoạn giới hạn lượt thử (dòng 59-68) | 1 lượt cũ hơn 15 phút; 10 lượt trong 15 phút | qua giới hạn rồi 404; 429 `invite_rate_limited` |

Nhóm một người nên phần cá nhân gộp vào báo cáo (Bảng 0.1 ghi phần việc), không có phụ lục riêng. Đề cho phép lược Test Case: mục 3 giữ 3 Test Case hộp đen, mục 4 giữ 2 Test Case hộp trắng, cùng phủ 6/6 luật; mã quá hạn và mã đã dùng (biến thể của luật 4) ghi ở phần chưa kiểm thử.

Cách gỡ các hạn chế, không sửa code: hộp trắng chỉ xét đoạn giới hạn lượt thử (Python thuần, không cần database); ba lý do mã sai, quá hạn, đã dùng là ba lớp ở hộp đen nhưng là một quyết định `home_id is None` ở mã; đoạn trích giữ nguyên văn, phần lược thay bằng `...`.

Giả định cần ghi: giới hạn 10 lần trong 15 phút tính cho mỗi tài khoản, Account chạy một tiến trình (code đếm theo tiến trình, có `shortcut:`).

Chưa có test tự động cho giới hạn lượt thử (`services/account/tests` không có ca `invite_rate_limited`).

Không xét: các phần cần mô hình (NILM, Wappi), vì Expected Output không cố định.
