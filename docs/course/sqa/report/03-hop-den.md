# 3. Thiết kế kiểm thử hộp đen

Năm điều kiện lấy từ R1-R5. Hệ thống xét điều kiện theo thứ tự, nên các điều kiện sau điều kiện đã quyết định kết quả nhận giá trị "–".

| Điều kiện và kết quả | L1 | L2 | L3 | L4 | L5 | L6 |
|---|---|---|---|---|---|---|
| C1. Tài khoản là khách demo | Y | N | N | N | N | N |
| C2. Đã thử 10 lần trong 15 phút | – | Y | N | N | N | N |
| C3. Nhà của mã đang bị xóa | – | – | Y | N | N | N |
| C4. Mã đúng, chưa dùng, còn hạn | – | – | – | N | Y | Y |
| C5. Đã là chủ hoặc thành viên một nhà | – | – | – | – | Y | N |
| Kết quả (theo quy tắc) | 403 (R1) | 429 (R2) | 409 (R3) | 404 (R4) | 409 (R5) | 200 (R6) |

Bảng 3.1. Bảng quyết định của chức năng gia nhập bằng mã mời.

Ba Test Case dưới đây phủ L6, L5, L4 (L2 ở mục 4, L1 và L3 ở phụ lục). Mỗi ca đăng nhập bằng tài khoản ở dòng Input rồi gửi mã đó; nhà H1 không đang bị xóa, tài khoản chưa thử mã lần nào.

| Mục | TC-HD-01 (L6) | TC-HD-02 (L5) | TC-HD-03 (L4) |
|---|---|---|---|
| Test Objective | Viewer nhà demo gia nhập bằng mã hợp lệ | Tài khoản đã có nhà không vào được nhà khác | Mã quá 7 ngày bị từ chối |
| Preconditions | A là viewer nhà demo. Mã K7PQ2MXR9T của H1 tạo 1 ngày trước, chưa dùng. | B là member nhà H2. Mã K7PQ2MXR9T như TC-HD-01. | C chưa có nhà. Mã M4TW8HZQ3N của H1 tạo 8 ngày trước, chưa dùng. |
| Input/Test Data | A, K7PQ2MXR9T | B, K7PQ2MXR9T | C, M4TW8HZQ3N |
| Steps | Gửi yêu cầu; chủ H1 mở danh sách thành viên. | Gửi yêu cầu; một tài khoản chưa có nhà gửi lại cùng mã. | Gửi yêu cầu. |
| Expected Output | `200`, hồ sơ H1. A là member mức `daily` của H1, không còn là viewer nhà demo. | `409 already_has_home`, B vẫn thuộc H2. Lần gửi lại trả `200`: mã chưa bị dùng (R5). | `404 invite_invalid`, C vẫn chưa có nhà. |

Bảng 3.2. Test Case hộp đen.
