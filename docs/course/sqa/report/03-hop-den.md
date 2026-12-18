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

Đề yêu cầu 2-3 Test Case minh họa, nên chọn ba luật thể hiện rõ nhất kỹ thuật: luật 6 (mọi điều kiện N, gia nhập thành công); luật 5 (cùng mã hợp lệ, chỉ khác C5 mà kết quả đổi sang 409, tức kết quả do tổ hợp điều kiện quyết định); luật 1 (điều kiện xét đầu tiên chặn trước mọi điều kiện khác). Luật 2 và luật 4 (mã sai) được kiểm ở mục 4 bởi TC-HT-02, TC-HT-01. Tên mã đặt theo nghĩa cho dễ nhớ (mã thật 10 ký tự ngẫu nhiên): `HOPLE` là mã còn dùng được. Điều kiện chung: nhà được mời có mã `HOPLE` tạo 1 ngày trước, chưa dùng; tài khoản chưa thử mã lần nào. Các bước: S1 đăng nhập bằng tài khoản ở cột Preconditions; S2 gửi `POST /api/v1/homes/invites/accept` với mã ở cột Input; S3 một tài khoản mới gửi cùng mã.

| Test Case và mục tiêu | Preconditions | Input | Steps | Expected Output |
|---|---|---|---|---|
| TC-HD-01 (luật 6): gia nhập thành công | Tài khoản là viewer nhà demo | `HOPLE` | S1, S2 | `200`, hồ sơ nhà; tài khoản thành member `daily`, rời nhà demo; `HOPLE` đã dùng |
| TC-HD-02 (luật 5): chặn người đã có nhà | Tài khoản là member nhà khác | `HOPLE` | S1, S2, S3 | S2: `409 already_has_home`; S3: `200` (mã chưa bị dùng mất) |
| TC-HD-03 (luật 1): chặn khách demo | Tài khoản khách demo | `HOPLE` | S1, S2 | `403 guest_cannot_join`; `HOPLE` chưa bị dùng |

Bảng 3.2. Test Case hộp đen.
