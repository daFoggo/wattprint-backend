# 2. Phân tích chức năng và rủi ro chất lượng

## 2.1. Phân tích chức năng

Trong các chức năng ở mục 1.1, em chọn trình bày chức năng gia nhập nhà bằng mã mời: chủ nhà gửi mã cho người thân, người đó đăng nhập rồi nhập mã.

- Đầu vào: tài khoản đã đăng nhập và mã mời 10 ký tự, dùng một lần, hết hạn sau 7 ngày. Mã được bỏ khoảng trắng và đổi sang chữ hoa trước khi so khớp.
- Xử lý: hàm accept_invite của dịch vụ Account nhận yêu cầu POST /api/v1/homes/invites/accept và xét lần lượt các quy tắc ở Bảng 2.1.
- Đầu ra: nếu hợp lệ, tài khoản thành member của nhà với quyền xem theo ngày và mã bị đánh dấu đã dùng. Nếu không, hệ thống trả mã lỗi của quy tắc chặn yêu cầu.

| Quy tắc | Nội dung | Kết quả |
|---|---|---|
| R1 | Khách demo không được gia nhập nhà thật | 403 guest_cannot_join |
| R2 | Mỗi tài khoản thử tối đa 10 lần trong 15 phút, lượt cũ hơn 15 phút không tính | 429 invite_rate_limited |
| R3 | Nhà đang bị xóa (chủ nhà duy nhất đang xóa tài khoản) thì từ chối | 409 home_closing |
| R4 | Mã sai, đã dùng hoặc quá 7 ngày bị từ chối | 404 invite_invalid |
| R5 | Người đã là chủ hoặc thành viên nhà khác bị từ chối và mã chưa bị dùng. Người chỉ đang xem nhà demo thì được chuyển sang nhà mới | 409 already_has_home |
| R6 | Các trường hợp còn lại gia nhập thành công | 200 |

Bảng 2.1. Quy tắc nghiệp vụ của chức năng gia nhập bằng mã mời.

## 2.2. Phân tích rủi ro chất lượng

Từ các quy tắc ở Bảng 2.1, em xác định bốn rủi ro chính của chức năng:

| STT | Chức năng hoặc thành phần | Rủi ro có thể xảy ra | Hậu quả | Mức độ ưu tiên |
|---|---|---|---|---|
| 1 | Giới hạn lượt thử (R2) | Kẻ xấu thử nhiều mã để đoán trúng mã còn hạn | Người lạ xem được dữ liệu điện của gia đình | Cao |
| 2 | Kiểm tra nhà đang xóa (R3) | Có người nhập mã đúng lúc chủ nhà duy nhất đang xóa tài khoản | Thành viên mới bị gắn vào nhà sắp mất, dữ liệu các dịch vụ lệch nhau | Cao |
| 3 | Đánh dấu mã đã dùng (R4, R5) | Mã bị đánh dấu đã dùng dù lần gia nhập bị từ chối | Người được mời thật không dùng được mã | Trung bình |
| 4 | Thứ tự xét điều kiện | Hai điều kiện cùng đúng nhưng bị xét sai thứ tự | Người dùng nhận sai mã lỗi, khách demo có thể vào nhà thật | Trung bình |

Bảng 2.2. Rủi ro chất lượng của chức năng gia nhập bằng mã mời.
