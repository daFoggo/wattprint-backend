# 3. Thiết kế kiểm thử hộp đen

Năm điều kiện Y/N C1-C5 (ứng với R1-R5) cho 2⁵ = 32 tổ hợp. Hệ thống xét lần lượt, nên điều kiện đứng sau điều kiện đã quyết định kết quả ghi "–"; rút bớt còn 6 luật, mỗi tổ hợp thuộc đúng một luật (16 + 8 + 4 + 2 + 1 + 1 = 32).

| Điều kiện và hành động | Luật 1 | Luật 2 | Luật 3 | Luật 4 | Luật 5 | Luật 6 |
|---|---|---|---|---|---|---|
| C1. Tài khoản là khách demo | Y | N | N | N | N | N |
| C2. Đã thử 10 lần trong 15 phút | – | Y | N | N | N | N |
| C3. Nhà của mã đang bị xóa | – | – | Y | N | N | N |
| C4. Mã đúng, chưa dùng, còn hạn | – | – | – | N | Y | Y |
| C5. Đã là chủ hoặc thành viên một nhà | – | – | – | – | Y | N |
| Hành động: trả về | 403 (R1) | 429 (R2) | 409 (R3) | 404 (R4) | 409 (R5) | 200 (R6) |

Bảng 3.1. Bảng quyết định của chức năng gia nhập bằng mã mời.

Ba Test Case dưới đây cùng TC-HT-02, TC-HT-01 ở mục 4 (luật 2, 4) phủ đủ 6 luật. TC-HD-01 đặt luật 5 cạnh luật 6: cùng mã, chỉ khác C5 mà kết quả đổi từ 409 sang 200. TC-HD-02, TC-HD-03 kiểm các ô "–": điều kiện đứng trước quyết định kết quả dù điều kiện sau cũng đúng. `HOPLE` (còn dùng được) và `DANGXOA` (của nhà đang bị xóa) là tên gọi thay cho mã 10 ký tự; mọi tài khoản chưa thử mã lần nào. Các bước: S1 đăng nhập bằng tài khoản ở cột Preconditions; S2 gửi `POST /api/v1/homes/invites/accept` với mã ở cột Input; S3 một tài khoản khác, chưa có nhà, không phải khách demo, gửi cùng mã.

| Test Case và mục tiêu | Preconditions | Input | Steps | Expected Output |
|---|---|---|---|---|
| TC-HD-01 (luật 5, 6): đã có nhà thì bị chặn, chưa có nhà thì vào được | Tài khoản là member nhà khác | `HOPLE` | S1, S2, S3 | S2: `409 already_has_home`, `HOPLE` chưa bị dùng; S3: `200`, tài khoản ở S3 thành member `daily`, `HOPLE` đã dùng |
| TC-HD-02 (luật 1): chặn khách demo | Tài khoản khách demo | `HOPLE` | S1, S2 | `403 guest_cannot_join`; `HOPLE` chưa bị dùng |
| TC-HD-03 (luật 3): nhà đang xóa xét trước đã có nhà | Tài khoản là member nhà khác; chủ duy nhất của nhà có `DANGXOA` xóa tài khoản khi dịch vụ Energy (lưu số đo) ngừng (`202`, xóa dở) | `DANGXOA` | S1, S2 | `409 home_closing`, không phải `409 already_has_home` |

Bảng 3.2. Test Case hộp đen.
