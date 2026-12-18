# 4. Thiết kế và phân tích kiểm thử hộp đen, hộp trắng

## 4.1. Kiểm thử hộp đen

### a. Lựa chọn chức năng kiểm thử

Chức năng gia nhập bằng mã mời có rủi ro 1 và 2 ở mức cao (Bảng 2.2). Kiểm thử hộp đen gọi đúng API mà Web và Mobile app gọi.

### b. Lựa chọn kỹ thuật kiểm thử

Kết quả do năm điều kiện Đúng/Sai cùng quyết định, mỗi tổ hợp cho một mã trả về, nên em chọn bảng quyết định. Phân vùng tương đương và giá trị biên chỉ hợp với một điều kiện số như 10 lần thử. Năm điều kiện cho 2^5 = 32 tổ hợp. Hệ thống xét điều kiện theo thứ tự, khi một điều kiện đã quyết định kết quả thì các điều kiện sau không cần xét (ghi "-"). Rút gọn còn 6 luật, mỗi tổ hợp thuộc đúng một luật (16 + 8 + 4 + 2 + 1 + 1 = 32).

| Điều kiện và hành động | Luật 1 | Luật 2 | Luật 3 | Luật 4 | Luật 5 | Luật 6 |
|---|---|---|---|---|---|---|
| C1. Tài khoản là khách demo | Đ | S | S | S | S | S |
| C2. Đã thử 10 lần trong 15 phút | - | Đ | S | S | S | S |
| C3. Nhà của mã đang bị xóa | - | - | Đ | S | S | S |
| C4. Mã đúng, chưa dùng, còn hạn | - | - | - | S | Đ | Đ |
| C5. Đã thuộc một nhà khác | - | - | - | - | Đ | S |
| Hành động: mã trả về | 403 | 429 | 409 home_closing | 404 | 409 already_has_home | 200 |

Bảng 4.1. Bảng quyết định của chức năng gia nhập bằng mã mời (Đ: đúng, S: sai).

### c. Thiết kế Test Case

Báo cáo chọn 5 Test Case tiêu biểu phủ đủ 6 luật, đều gửi mã qua POST /api/v1/homes/invites/accept. HOPLE, DANGXOA, KHONGCO là tên gọi thay cho mã thật 10 ký tự: HOPLE còn dùng được, DANGXOA thuộc nhà đang bị xóa, KHONGCO không tồn tại.

| ID | Chức năng | Điều kiện trước | Dữ liệu đầu vào hoặc thao tác | Kết quả mong đợi | Kỹ thuật áp dụng | Kết quả thực tế |
|---|---|---|---|---|---|---|
| TC-HD-01 | Mã mời | A là thành viên nhà khác. B chỉ đang xem nhà demo | A gửi HOPLE, sau đó B gửi HOPLE | A: 409 already_has_home, mã chưa bị dùng. B: 200, thành member xem theo ngày | Luật 5, 6 | A: 409, B: 200. Pass |
| TC-HD-02 | Mã mời | Tài khoản khách demo | Gửi HOPLE | 403 guest_cannot_join | Luật 1 | 403. Pass |
| TC-HD-03 | Mã mời | Tài khoản thuộc nhà khác. Nhà của mã DANGXOA đang bị xóa | Gửi DANGXOA | 409 home_closing, không phải 409 already_has_home | Luật 3 | 409. Pass |
| TC-HD-04 | Mã mời | Đã thử sai 10 lần trong 15 phút | Gửi thêm một mã | 429 invite_rate_limited | Luật 2 | 429. Pass |
| TC-HD-05 | Mã mời | Mã HOPLE đã quá 7 ngày | Gửi HOPLE | 404 invite_invalid | Luật 4 | 404. Pass |

Bảng 4.2. Test Case hộp đen tiêu biểu, thiết kế bằng bảng quyết định.

Kết quả thực tế lấy từ lần chạy test ngày 18/12/2026, TC-HD-03 dùng test em viết thêm.

### d. Nhận xét

- Phạm vi: 5 Test Case phủ đủ 6 luật. TC-HD-01 chỉ đổi điều kiện C5 mà kết quả đổi từ 409 sang 200, đồng thời kiểm mã không bị dùng mất khi bị từ chối.
- Trường hợp quan trọng: TC-HD-02 và TC-HD-03 kiểm thứ tự xét điều kiện (các ô "-"). Khách demo bị chặn dù mã hợp lệ, nhà đang xóa được xét trước việc đã thuộc nhà khác.
- Bộ test hiện có: gọi API thật trên cơ sở dữ liệu thật và chạy mỗi lần đẩy code. Hạn chế là chưa có test cho hai điều kiện cùng đúng như TC-HD-03.
- Còn thiếu: chưa có Test Case gửi lại một mã đã dùng.

## 4.2. Kiểm thử hộp trắng

### a. Hàm được chọn

- Tệp: services/account/account_service/services/members.py.
- Hàm: accept_invite (dòng 57-114), hàm độc lập, không thuộc lớp nào.

Hàm có vòng while với điều kiện ghép và 7 lệnh if. Đoạn dưới giữ các dòng ứng với nút của đồ thị, phần còn lại thay bằng "...". Số ở cuối dòng là số nút trên Hình 4.1:

```python
if user.email.endswith(f"@{GUEST_DOMAIN}"):     # 1
    raise GuestCannotJoinError                  # 2
user_id, now, tries = ...                       # 3
while tries and now - tries[0] > TRY_WINDOW_S:  # 4, 5
    tries.popleft()                             # 6
if len(tries) >= TRIES:                         # 7
    raise InviteRateLimitedError(...)           # 8
if invited_home:                                # 9
    ...  # khóa theo nhà                        # 10
if closing:                                     # 11
    raise HomeClosingError                      # 12
if home_id is None:  # UPDATE mã thất bại       # 13
    raise InviteInvalidError                    # 14
if joined is None:  # INSERT thất bại           # 15
    raise AlreadyHasHomeError                   # 16
await db.commit()                               # 17
```

### b. Đồ thị dòng và độ phức tạp chu trình

Các lệnh chạy liền nhau gộp thành một nút. Điều kiện ghép của vòng while tách thành hai nút 4 và 5, lệnh khởi tạo là nút 3 để cung quay lại chỉ về nút 4. Nút 18 là điểm kết thúc chung.

Đồ thị ở Hình 4.1 có 18 nút, 25 cung và 8 nút quyết định (1, 4, 5, 7, 9, 11, 13, 15). Hai cách tính cho cùng kết quả:

- V(G) = E - N + 2 = 25 - 18 + 2 = 9.
- V(G) = P + 1 = 8 + 1 = 9, nên cần 9 đường cơ sở.

![Hình 4.1. Đồ thị dòng của hàm accept_invite (T: đúng, F: sai).](hinh-4-1-do-thi-dong.jpg)

### c. Kỹ thuật và Test Case

Kỹ thuật áp dụng là kiểm thử đường cơ sở. P1 là luồng chính (gia nhập thành công), mỗi đường sau đổi cung ra của một nút quyết định so với P1. Riêng P4, P5 đổi trên P3 vì nút 5 và 7 chỉ đổi được khi đã có lượt thử.

| Đường | Các nút đi qua | Dữ liệu kiểm thử | Kết quả mong đợi | Kết quả thực tế |
|---|---|---|---|---|
| P1 | 1-3-4-7-9-10-11-13-15-17-18 | Chưa có nhà, chưa thử lần nào, mã HOPLE | 200, vai trò member | 200. Pass |
| P2 | 1-2-18 | Khách demo, mã HOPLE | 403 guest_cannot_join | 403. Pass |
| P3 | 1-3-4-5-7-9-10-11-13-15-17-18 | Vừa đoán sai 1 lần, rồi gửi HOPLE | 200, vai trò member | 200. Pass |
| P4 | 1-3-4-5-6-4-7-9-10-11-13-15-17-18 | 10 lượt thử cũ hơn 15 phút, mã HOPLE | 200, lượt cũ bị bỏ | 200. Pass |
| P5 | 1-3-4-5-7-8-18 | Đã có 10 lượt thử trong 15 phút | 429 invite_rate_limited | 429. Pass |
| P6 | 1-3-4-7-9-10-11-13-14-18 | Mã HOPLE đã quá 7 ngày | 404 invite_invalid | 404. Pass |
| P7 | 1-3-4-7-9-11-13-14-18 | Mã KHONGCO | 404 invite_invalid | 404. Pass |
| P8 | 1-3-4-7-9-10-11-12-18 | Mã DANGXOA của nhà đang xóa | 409 home_closing | 409. Pass |
| P9 | 1-3-4-7-9-10-11-13-15-16-18 | Tài khoản đã có nhà, mã HOPLE | 409 already_has_home, mã chưa dùng | 409. Pass |

Bảng 4.3. Chín đường cơ sở và kết quả chạy.

### d. Nhận xét

- Bao phủ: 9 đường đi qua mọi cung, mọi nút quyết định được xét cả nhánh T và F. Bộ test cũ chưa đi qua P3 và P4, nên em viết thêm hai test.
- Chưa kiểm tra: nút 13 và 15 dựa vào câu lệnh SQL khi hai người gửi cùng một mã cùng lúc. Đồ thị dòng không thể hiện tình huống này.
- Nguy cơ lỗi: nếu đổi >= thành > ở nút 7, tài khoản được thử 11 lần. P5 sẽ phát hiện lỗi này.

## 4.3. Tổng hợp và nhận xét kết quả kiểm thử

- Đã xem xét: API gia nhập bằng mã mời và hàm accept_invite.
- Đã thiết kế và thực thi: 5 Test Case hộp đen và 9 Test Case đường cơ sở, ứng với 8 test tự động. Test thứ 9 kiểm việc gia nhập cùng lúc chủ nhà xóa tài khoản. Cả 9 test Pass ngày 18/12/2026, ba test do em viết thêm.
- Lỗi hoặc nguy cơ lỗi: không có test Fail. Nguy cơ lớn nhất là giới hạn 10 lần thử chỉ đúng khi dịch vụ chạy một tiến trình.
- Chưa thể kiểm thử: hai tài khoản gửi cùng một mã cùng lúc, vì khó dựng lại ổn định.
- Hạn chế: chưa đo độ bao phủ bằng công cụ, mức bao phủ ở trên đếm tay từ đồ thị dòng.
