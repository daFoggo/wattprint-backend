# 3. Thiết kế kiểm thử hộp đen

Năm điều kiện Y/N (R1-R5) cho 2⁵ = 32 tổ hợp. Hệ thống xét lần lượt, nên điều kiện đứng sau điều kiện đã quyết định kết quả ghi "–"; rút bớt còn 6 luật, mỗi tổ hợp thuộc đúng một luật (16 + 8 + 4 + 2 + 1 + 1 = 32).

| Điều kiện và hành động | Luật 1 | Luật 2 | Luật 3 | Luật 4 | Luật 5 | Luật 6 |
|---|---|---|---|---|---|---|
| C1. Tài khoản là khách demo | Y | N | N | N | N | N |
| C2. Đã thử 10 lần trong 15 phút | – | Y | N | N | N | N |
| C3. Nhà của mã đang bị xóa | – | – | Y | N | N | N |
| C4. Mã đúng, chưa dùng, còn hạn | – | – | – | N | Y | Y |
| C5. Đã là chủ hoặc thành viên một nhà | – | – | – | – | Y | N |
| Hành động: trả về | 403 (R1) | 429 (R2) | 409 (R3) | 404 (R4) | 409 (R5) | 200 (R6) |

Bảng 3.1. Bảng quyết định của chức năng gia nhập bằng mã mời.

Bảng quyết định chỉ đủ khi mỗi luật có một Test Case (bài giảng, mục 5.4), nên mục này có 6 Test Case thay vì 2-3, đánh số khớp: quy tắc Rn, luật n, TC-HD-0n. Luật 3 và 5 cùng HTTP 409 nhưng khác mã lỗi (`home_closing`, `already_has_home`). Tên mã mời đặt theo nghĩa cho dễ nhớ (mã thật 10 ký tự ngẫu nhiên): `HOPLE` còn dùng được, `HETHAN` quá 7 ngày, `DANGXOA` thuộc nhà đang bị xóa. Điều kiện chung: nhà được mời có mã `HOPLE` tạo 1 ngày trước, chưa dùng; tài khoản chưa thử mã lần nào, trừ khi ghi khác. Các bước: S1 đăng nhập bằng tài khoản ở cột Preconditions; S2 gửi `POST /api/v1/homes/invites/accept` với mã ở cột Input; S3 (chỉ TC-HD-05) một tài khoản mới gửi cùng mã.

| Test Case và mục tiêu | Preconditions | Input | Steps | Expected Output |
|---|---|---|---|---|
| TC-HD-01: chặn khách demo | Tài khoản khách demo | `HOPLE` | S1, S2 | `403 guest_cannot_join`; `HOPLE` chưa bị dùng |
| TC-HD-02: chặn lần thử thứ 11 | Tài khoản đã thử 10 lần trong 10 phút qua | `HOPLE` | S1, S2 | `429 invite_rate_limited` |
| TC-HD-03: chặn nhà đang bị xóa | Chủ duy nhất của nhà xóa tài khoản khi dịch vụ Energy ngừng, nhận `202` (xóa dở) | `DANGXOA` | S1, S2 | `409 home_closing`; tài khoản vẫn chưa có nhà |
| TC-HD-04: chặn mã quá hạn | Mã `HETHAN` tạo 8 ngày trước, chưa dùng | `HETHAN` | S1, S2 | `404 invite_invalid` |
| TC-HD-05: chặn người đã có nhà | Tài khoản là member nhà khác | `HOPLE` | S1, S2, S3 | S2: `409 already_has_home`; S3: `200` |
| TC-HD-06: gia nhập thành công | Tài khoản là viewer nhà demo | `HOPLE` | S1, S2 | `200`, hồ sơ nhà; tài khoản thành member `daily`, rời nhà demo |

Bảng 3.2. Test Case hộp đen, mỗi luật một Test Case.
