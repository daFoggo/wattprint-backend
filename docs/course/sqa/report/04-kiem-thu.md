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

Em chọn 5 Test Case tiêu biểu phủ đủ 6 luật, đều gửi mã qua POST /api/v1/homes/invites/accept. HOPLE, DANGXOA, KHONGCO là tên gọi thay cho mã thật 10 ký tự: HOPLE còn dùng được, DANGXOA thuộc nhà đang bị xóa, KHONGCO không tồn tại.

| ID | Chức năng | Điều kiện trước | Dữ liệu đầu vào hoặc thao tác | Kết quả mong đợi | Kỹ thuật áp dụng | Kết quả thực tế |
|---|---|---|---|---|---|---|
| TC-HD-01 | Mã mời | A là chủ một nhà khác. B chỉ đang xem nhà demo | A gửi HOPLE, sau đó B gửi HOPLE | A: 409 already_has_home, mã chưa bị dùng. B: 200, vào nhà với vai trò member, xem theo ngày | Luật 5, 6 | A: 409, B: 200. Pass |
| TC-HD-02 | Mã mời | Tài khoản khách demo | Gửi HOPLE | 403 guest_cannot_join | Luật 1 | 403. Pass |
| TC-HD-03 | Mã mời | Tài khoản đã có nhà. Nhà của mã DANGXOA đang xóa | Gửi DANGXOA | 409 home_closing, không phải 409 already_has_home | Luật 3 | 409. Pass |
| TC-HD-04 | Mã mời | Đã thử sai 10 lần trong 15 phút | Gửi thêm một mã | 429 invite_rate_limited | Luật 2 | 429. Pass |
| TC-HD-05 | Mã mời | Mã HOPLE đã quá 7 ngày | Gửi HOPLE | 404 invite_invalid | Luật 4 | 404. Pass |

Bảng 4.2. Test Case hộp đen tiêu biểu, thiết kế bằng bảng quyết định.

Kết quả thực tế lấy từ lần chạy test ngày 18/12/2026, TC-HD-03 dùng test em viết thêm.

### d. Nhận xét

- Phạm vi: 5 Test Case phủ đủ 6 luật. TC-HD-01 chỉ đổi điều kiện C5 mà kết quả đổi từ 409 sang 200, đồng thời kiểm mã không bị dùng mất khi bị từ chối.
- Trường hợp quan trọng: TC-HD-02 kiểm khách demo bị chặn trước khi xét mã, dù mã hợp lệ. TC-HD-03 kiểm nhà đang xóa được xét trước việc đã thuộc nhà khác.
- Bộ test hiện có: gọi API thật trên cơ sở dữ liệu thật và chạy mỗi lần đẩy code. Bộ test cũ chưa có trường hợp nhà đang xóa mà người gửi đã có nhà, nên em viết thêm test cho TC-HD-03.
- Ngoài bảng: gửi lại một mã đã dùng chưa có Test Case riêng, nhưng test có sẵn của P1 đã kiểm và nhận 404 invite_invalid.

## 4.2. Kiểm thử hộp trắng

### a. Hàm được chọn

- Tệp: services/account/account_service/services/members.py.
- Hàm: accept_invite (dòng 57-114), hàm độc lập, không thuộc lớp nào.

Hàm có vòng while với điều kiện ghép và 6 lệnh if. Đoạn dưới giữ các dòng ứng với nút của đồ thị, phần còn lại thay bằng "...". Số ở cuối dòng là số nút trên Hình 4.1:

```python
if user.email.endswith(f"@{GUEST_DOMAIN}"):     # 1
    raise GuestCannotJoinError                  # 2
user_id = user.id  # cùng 2 lệnh gán sau         # 3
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

Kỹ thuật áp dụng là kiểm thử đường cơ sở. P1 là luồng chính (gia nhập thành công), mỗi đường sau đổi cung ra của một nút quyết định so với P1. Riêng P4, P5 đổi trên P3 vì nút 5 và 7 chỉ đổi được khi đã có lượt thử. P7 đổi cả nút 9 và nút 13, vì mã không tồn tại thì lệnh cập nhật mã chắc chắn thất bại.

| Đường | Các nút đi qua | Dữ liệu kiểm thử | Kết quả mong đợi | Kết quả thực tế |
|---|---|---|---|---|
| P1 | 1-3-4-7-9-10-11-13-15-17-18 | Chưa có nhà, chưa thử lần nào, mã HOPLE | 200, vai trò member | 200. Pass |
| P2 | 1-2-18 | Khách demo, mã HOPLE | 403 guest_cannot_join | 403. Pass |
| P3 | 1-3-4-5-7-9-10-11-13-15-17-18 | Vừa đoán sai 1 lần, rồi gửi HOPLE | 200, vai trò member | 200. Pass |
| P4 | 1-3-4-5-6-4-7-9-10-11-13-15-17-18 | 10 lượt thử cũ hơn 15 phút (vòng 4-5-6 lặp đến hết lượt cũ), mã HOPLE | 200, lượt cũ bị bỏ | 200. Pass |
| P5 | 1-3-4-5-7-8-18 | Đã có 10 lượt thử trong 15 phút | 429 invite_rate_limited | 429. Pass |
| P6 | 1-3-4-7-9-10-11-13-14-18 | Mã HOPLE đã quá 7 ngày | 404 invite_invalid | 404. Pass |
| P7 | 1-3-4-7-9-11-13-14-18 | Mã KHONGCO | 404 invite_invalid | 404. Pass |
| P8 | 1-3-4-7-9-10-11-12-18 | Mã DANGXOA của nhà đang xóa | 409 home_closing | 409. Pass |
| P9 | 1-3-4-7-9-10-11-13-15-16-18 | Tài khoản đã có nhà, mã HOPLE | 409 already_has_home, mã chưa dùng | 409. Pass |

Bảng 4.3. Chín đường cơ sở và kết quả chạy.

### d. Nhận xét

- Bao phủ: 9 đường đi qua mọi cung, mọi nút quyết định được xét cả nhánh T và F. Bộ test cũ chưa đi qua P3 và P4, nên em viết thêm hai test.
- Chưa kiểm tra: khi hai người gửi cùng một mã cùng lúc, việc chỉ một người vào được do cơ sở dữ liệu bảo đảm ở nút 13 và 15. Đồ thị dòng không thấy được trường hợp này.
- Nguy cơ lỗi: nếu đổi >= thành > ở nút 7, tài khoản được thử 11 lần. P5 sẽ phát hiện lỗi này.

## 4.3. Tổng hợp và nhận xét kết quả kiểm thử

- Đã xem xét: API gia nhập bằng mã mời và hàm accept_invite.
- Đã thiết kế và thực thi: 5 Test Case hộp đen và 9 Test Case đường cơ sở, chạy bằng 9 test tự động ở Bảng 4.4. Cả 9 test Pass ngày 18/12/2026, ba test do em viết thêm.
- Lỗi hoặc nguy cơ lỗi: không có test Fail. Nguy cơ còn lại là giới hạn số lần thử (mục 3.2).
- Chưa thể kiểm thử: hai tài khoản gửi cùng một mã cùng lúc (mục 4.2.d), vì khó dựng lại ổn định.
- Hạn chế: chưa đo độ bao phủ bằng công cụ, mức bao phủ ở trên đếm tay từ đồ thị dòng.

Bảng 4.4 cho biết mỗi test tự động chạy Test Case và đường cơ sở nào:

| STT | Hàm test (tệp) | Test Case và đường |
|---|---|---|
| 1 | test_​an_​invited_​person_​joins_​seeing_​days_​only_​and_​the_​code_​works_​once (test_members.py) | P1, gửi lại mã đã dùng |
| 2 | test_​a_​demo_​guest_​cannot_​join_​a_​household (test_members.py) | TC-HD-02, P2 |
| 3 | test_​a_​wrong_​code_​then_​the_​right_​one_​joins (test_members.py) | P3, P7 |
| 4 | test_​tries_​older_​than_​the_​window_​no_​longer_​count (test_members.py) | P4 |
| 5 | test_​an_​expired_​or_​wrong_​code_​is_​refused_​and_​guessing_​stops (test_members.py) | TC-HD-04, TC-HD-05, P5, P6 |
| 6 | test_​accepting_​an_​invite_​during_​the_​deletion_​is_​409_​home_​closing (test_deletion_saga.py) | P8 |
| 7 | test_​a_​closing_​home_​is_​checked_​before_​the_​joiners_​own_​home (test_deletion_saga.py) | TC-HD-03 |
| 8 | test_​a_​member_​of_​a_​home_​cannot_​take_​an_​invite_​but_​a_​demo_​viewer_​can (test_members.py) | TC-HD-01, P9 |
| 9 | test_​a_​join_​and_​the_​owners_​delete_​never_​both_​succeed (test_delete_account.py) | Gia nhập cùng lúc chủ nhà xóa tài khoản |

Bảng 4.4. Test tự động ứng với từng Test Case và đường cơ sở.
