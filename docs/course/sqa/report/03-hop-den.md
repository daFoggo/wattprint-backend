# 3. Thiết kế kiểm thử hộp đen

Năm điều kiện Y/N lấy từ R1-R5 cho 2⁵ = 32 tổ hợp. Hệ thống xét điều kiện theo thứ tự, nên điều kiện sau điều kiện đã quyết định kết quả không ảnh hưởng ("–"); rút bớt còn 6 luật, và mỗi tổ hợp thuộc đúng một luật.

| Điều kiện và hành động | L1 | L2 | L3 | L4 | L5 | L6 |
|---|---|---|---|---|---|---|
| C1. Tài khoản là khách demo | Y | N | N | N | N | N |
| C2. Đã thử 10 lần trong 15 phút | – | Y | N | N | N | N |
| C3. Nhà của mã đang bị xóa | – | – | Y | N | N | N |
| C4. Mã đúng, chưa dùng, còn hạn | – | – | – | N | Y | Y |
| C5. Đã là chủ hoặc thành viên một nhà | – | – | – | – | Y | N |
| Hành động: trả về | 403 (R1) | 429 (R2) | 409 (R3) | 404 (R4) | 409 (R5) | 200 (R6) |

Bảng 3.1. Bảng quyết định của chức năng gia nhập bằng mã mời.

Theo kỹ thuật, mỗi luật cho một Test Case: TC-HD-0n kiểm luật Ln. Điều kiện chung: nhà H1 không bị xóa, có mã K (K7PQ2MXR9T) tạo 1 ngày trước, chưa dùng; tài khoản ở cột Input chưa thử mã lần nào, trừ khi ghi khác. Các bước: S1 đăng nhập bằng tài khoản ở cột Input; S2 gửi `POST /api/v1/homes/invites/accept` với mã ở cột Input; S3 ghi ở cột Steps.

| Test Case và mục tiêu | Preconditions | Input | Steps | Expected Output |
|---|---|---|---|---|
| TC-HD-01: chặn khách demo dù mã hợp lệ | G là khách demo | G, mã K | S1, S2 | `403 guest_cannot_join`; mã K chưa bị dùng |
| TC-HD-02: chặn lần thử thứ 11 | E đã thử 10 lần trong 10 phút qua | E, mã K | S1, S2 | `429 invite_rate_limited` |
| TC-HD-03: không vào nhà đang bị xóa | Chủ duy nhất của H3 tạo mã P rồi xóa tài khoản (`202`) | F chưa có nhà, mã P | S1, S2 | `409 home_closing`; F vẫn chưa có nhà |
| TC-HD-04: từ chối mã quá 7 ngày | H1 có mã Q tạo 8 ngày trước, chưa dùng | C chưa có nhà, mã Q | S1, S2 | `404 invite_invalid` |
| TC-HD-05: đã có nhà thì không vào nhà khác | B là member nhà H2 | B, mã K | S1, S2; S3: người khác gửi mã K | S2: `409 already_has_home`; S3: `200` |
| TC-HD-06: gia nhập thành công | A là viewer nhà demo | A, mã K | S1, S2 | `200`, hồ sơ H1; A là member `daily` của H1, rời nhà demo |

Bảng 3.2. Test Case hộp đen, mỗi luật một Test Case.
