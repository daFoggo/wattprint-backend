::: {custom-style="Bia Lon"}
BÁO CÁO CHẶNG 2
:::

::: {custom-style="Bia Vua"}
Cải tiến, hoàn thiện sản phẩm Chặng 2 – Vòng chung kết
:::

::: {custom-style="Bia Vua"}
Cuộc thi Sáng tạo trẻ Quốc gia trong lĩnh vực Trí tuệ nhân tạo năm 2026
:::

::: {custom-style="Bia Ten"}
Tên dự án: WattPrint – Hệ thống theo dõi tiêu thụ thiết bị và Trợ lý năng lượng cá nhân hóa cho gia đình
:::

::: {custom-style="Bia Ten"}
Yêu cầu cải tiến: Bảo vệ dữ liệu nếp sinh hoạt
:::

**Thông tin đội thi**

Tên đội thi: PTIT.UDU.S4U. Số lượng thí sinh trong đội thi: 3 người.

| Thông tin | Thí sinh thứ nhất (đội trưởng) | Thí sinh thứ hai | Thí sinh thứ ba |
|---------|------------|------------|------------|
| Họ và tên | Nguyễn Trường Giang | Nguyễn Đình Đạt | Nguyễn Chí Minh Hiếu |
| Ngày/tháng/năm sinh | 14/11/2005 | 20/11/2005 | 12/07/2005 |
| Lớp hành chính | D23CCPM02 | D23CCHT02 | D23CCHT02 |
| Ngành | Công nghệ thông tin định hướng Ứng dụng (cả đội) | | |
| Khoa | Viện Khoa học Kỹ thuật Bưu điện (cả đội) | | |
| Trường | Học viện Công nghệ Bưu chính Viễn thông (cả đội) | | |
| Xã/phường/đặc khu, tỉnh/thành phố | Mê Linh, Hà Nội | Phường Phú Lương, Hà Nội | Phường Văn Miếu - Quốc Tử Giám, Hà Nội |
| Điện thoại | 0988169513 | 0867226364 | 0392035115 |
| Email | ntgiang141105@gmail.com | datnd.b23cc032@stu.ptit.edu.vn | ncminhhieu127@gmail.com |

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Tóm tắt

Vấn đề: dữ liệu phụ tải theo giờ có thể tiết lộ lịch sinh hoạt của gia đình. Đề yêu cầu 04 việc. Một là giảm độ chi tiết phải lưu và phải chia sẻ. Hai là giới hạn quyền truy cập. Ba là cho phép xóa lịch sử. Bốn là nêu rõ khi gọi dịch vụ ngoài. Đề cũng yêu cầu 03 minh chứng: sơ đồ luồng dữ liệu, màn hình quyền riêng tư và thử phân quyền.

Bảng 1 đối chiếu từng yêu cầu cải tiến với phần đã làm và minh chứng đi kèm.

Table: Bảng 1. Đối chiếu yêu cầu cải tiến của đề với kết quả và minh chứng

| Yêu cầu cải tiến | Kết quả chính | Minh chứng |
|--------|------------------|----------|
| Giảm độ chi tiết phải lưu | Số đo thô giữ 30 ngày thay vì 400 ngày. Số theo phút giữ 90 ngày, theo giờ 400 ngày, theo ngày 800 ngày. Database giảm từ 3161 MB xuống 1165 MB, hóa đơn không đổi | Mục 2, Bảng 4, Hình 10 |
| Giảm độ chi tiết phải chia sẻ | Dịch vụ AI mặc định chỉ thấy số theo ngày. Giới hạn nằm trong database nên câu SQL do AI viết cũng không vượt được | Mục 2, Hình 12 |
| Giới hạn quyền truy cập | Người thân vào nhà bằng mã mời, mặc định chỉ xem theo ngày. Chủ nhà đổi mức xem hoặc gỡ. Quản trị viên không có đường nào đọc dữ liệu điện của một nhà | Mục 3, Bảng 5, Hình 11 |
| Cho phép xóa lịch sử | Chủ nhà xóa lịch sử điện trước một ngày hoặc xóa hết. Công tơ gửi lại lô cũ cũng không đưa được dữ liệu đã xóa trở lại | Mục 4, Hình 15 |
| Nêu rõ khi gọi dịch vụ ngoài | Mọi lời gọi ra ngoài đi qua một cửa chung và được ghi nhật ký. Giao diện hỏi đồng ý trước khi gửi. Người dùng xem được nhật ký 30 ngày gần nhất | Mục 5, Hình 12 đến 14 |
| Minh chứng sơ đồ luồng dữ liệu | Bộ sơ đồ gồm BFD, DFD ngữ cảnh, 08 DFD mức 0 và 45 DFD mức 1, đã đối chiếu với mã nguồn | Mục 6 |
| Minh chứng màn hình quyền riêng tư | Trang Quyền riêng tư có 05 khối, kèm các hộp đồng ý và hộp xác nhận xóa | Mục 7 |
| Minh chứng thử phân quyền | Test tự động gọi 57 thao tác API với 07 loại người dùng. Thêm 06 ca ở mức database và 11 lần tấn công thử | Mục 8 |

Ngoài ra, nhóm cũng đã thử thêm 23 kịch bản tấn công và lộ dữ liệu theo khung LINDDUN và OWASP. Không kịch bản nào đọc được dữ liệu của nhà khác (mục 9).

# 1. Bài toán và hướng xử lý

## 1.1. Vì sao số theo giờ lộ nếp sinh hoạt

Công tơ tổng đo công suất của cả nhà. Mỗi lần một thiết bị bật hay tắt, công suất tăng hoặc giảm một bậc. Ví dụ: ấm đun nước bật lúc 6 giờ sáng, đèn và quạt tắt lúc 23 giờ, hoặc cả ngày không có bậc lớn nào. Từ những bậc như vậy, người đọc số liệu đoán được giờ thức dậy, giờ đi ngủ và ngày cả nhà vắng mặt.

Nhóm tự đo lại trên dữ liệu công khai REFIT của 04 hộ ở Anh. Nhóm dùng một quy tắc đơn giản để đoán giờ thức dậy, giờ đi ngủ và ngày vắng nhà. Phép đoán chạy ở 03 độ mịn là theo phút, theo giờ và theo ngày (Hình 1). Kết quả cho 02 kết luận:

- Số theo giờ vẫn đoán được giờ thức dậy ở mức "vừa" ở 03 trên 04 nhà.
- Số theo ngày không cho ra giờ thức hay giờ ngủ. Tuy vậy số theo ngày vẫn lộ ngày vắng nhà ở mức "cao" ở 02 trên 04 nhà. Vì vậy chỉ giảm độ chi tiết thôi chưa đủ. Hệ thống còn phải giới hạn ai được xem và cho người dùng xóa.

![Hình 1. Mức đoán được nếp sinh hoạt theo độ mịn của dữ liệu, trên 04 nhà REFIT](hinh/rui-ro-do-min.png){width=16cm}

## 1.2. Hiện trạng trước khi sửa

Nhóm đã kiểm tra lại mã nguồn của cả 03 thành phần: máy chủ, ứng dụng web và dịch vụ text2sql. Nhóm lập danh sách nơi dữ liệu điện được lưu, ai đọc được và gửi đi đâu. Bảng 2 liệt kê đầy đủ các điểm tìm thấy.

Table: Bảng 2. Các điểm tìm thấy khi rà soát, trước khi sửa

| Mức | Điểm tìm thấy |
|----|-----------------------|
| Cao | Dịch vụ text2sql chạy không có khóa. Một chương trình khác trên cùng máy chủ gọi được nó và dùng mô hình AI trả phí |
| Cao | Một cổng của text2sql cho đổi địa chỉ database. Kẻ tấn công trỏ kết nối của WattPrint sang database khác để lấy token và câu hỏi |
| Cao | Công cụ hỏi dữ liệu tự do của Wappi đọc được số theo phút, giờ bật tắt thiết bị, tên nhà, mã bưu chính, số người. Công cụ này gửi tới 30 dòng kết quả cho dịch vụ AI |
| Cao | Bấm nút đánh giá câu trả lời chưa tốt thì câu hỏi và câu trả lời, kèm số liệu của nhà, được gửi sang Telegram. Người dùng không được báo |
| Cao | Tổng theo giờ không có hạn xóa. Số đo thô khoảng 10 giây một lần giữ 400 ngày |
| Cao | Không có cách xóa riêng lịch sử điện. Muốn xóa chỉ có cách xóa cả tài khoản |
| Vừa | Người được thêm vào nhà xem được mọi thứ như chủ nhà, kể cả số theo phút. Không có chức năng mời, gỡ hay đổi quyền |
| Vừa | Không lời gọi nào tới OpenRouter yêu cầu nhà cung cấp không lưu dữ liệu |
| Vừa | Khung chat và nút ghi âm không cho biết dữ liệu được gửi ra ngoài, gửi cho ai |
| Vừa | Trang chính sách quyền riêng tư nói khác mã. Trang không nhắc Telegram và ghi sai thời hạn lưu |

## 1.3. Căn cứ pháp lý

Trước khi thiết kế, nhóm đọc 02 văn bản chính. Văn bản thứ nhất là Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. Văn bản thứ hai là Nghị định 356/2025/NĐ-CP quy định chi tiết luật này. Cả 02 văn bản có hiệu lực từ 01/01/2026. Nghị định 392/2026/NĐ-CP, hiệu lực từ 15/11/2026, đã sửa các điều của Nghị định 356 về hồ sơ đánh giá tác động. Wappi là hệ thống AI trò chuyện với người dùng, nên nhóm đọc thêm Luật Trí tuệ nhân tạo số 134/2025/QH15.

Luật không gọi tên dữ liệu điện năng. Tuy vậy Điều 4 của Nghị định 356 xếp dữ liệu về đời sống riêng tư và dữ liệu theo dõi hành vi, hoạt động vào nhóm dữ liệu nhạy cảm. Số đo điện của một nhà cho biết giờ giấc của cả nhà. Vì vậy nhóm xử lý số đo theo hướng chặt chẽ, như với dữ liệu nhạy cảm. Bảng 3 ghi các điều khoản nhóm đã áp dụng và cách WattPrint đáp ứng.

Table: Bảng 3. Quy định đã áp dụng và cách WattPrint đáp ứng

| Quy định | Đòi hỏi | WattPrint đáp ứng |
|-------|-----------|-----------|
| Luật 91/2025, Điều 3 | Chỉ xử lý đúng phạm vi, đúng mục đích. Chỉ lưu trong thời gian phù hợp với mục đích | Thời hạn lưu theo bậc. Dịch vụ AI mặc định chỉ thấy số theo ngày (mục 2) |
| Luật 91/2025, Điều 9. Nghị định 356, Điều 6 | Đồng ý riêng cho từng mục đích. Không mặc định là đồng ý. Phải lưu bằng chứng | 03 công tắc đồng ý, mặc định tắt. Sổ đồng ý chỉ ghi thêm, không sửa được (mục 5) |
| Luật 91/2025, Điều 4, 10, 14. Nghị định 356, Điều 5 | Chủ thể dữ liệu có quyền xóa, rút đồng ý. Bên xử lý phải trả lời trong thời hạn | Người dùng tự xóa lịch sử điện, trò chuyện và tài khoản ngay trong ứng dụng (mục 4) |
| Nghị định 356, Điều 4 | Dữ liệu nhạy cảm phải được giới hạn truy cập | Mức xem theo vai. Thành viên mặc định chỉ xem theo ngày. Trợ lý AI dùng vai database riêng (mục 3) |
| Luật 91/2025, Điều 20. Nghị định 356, Điều 17, 18, sửa bởi Nghị định 392/2026 | Dùng nền tảng ở nước ngoài để xử lý cũng là chuyển dữ liệu ra nước ngoài, phải có hồ sơ đánh giá tác động | Giảm dữ liệu gửi OpenRouter, yêu cầu không lưu, ghi nhật ký mọi lần gửi (mục 5) |
| Luật 91/2025, Điều 21, 22 | Lập hồ sơ đánh giá tác động xử lý dữ liệu | Đã có đầu vào cho hồ sơ: sơ đồ luồng dữ liệu, bảng mối đe dọa, danh mục bên nhận |
| Luật 91/2025, Điều 23 | Báo vi phạm cho cơ quan chuyên trách trong 72 giờ | Đã soạn quy trình xử lý sự cố trong 72 giờ |
| Nghị định 356, Điều 10. Luật 134/2025, Điều 11 | Người dùng phải biết mình đang dùng hệ thống AI, xử lý tự động | Dòng báo dưới ô chat. Trang chính sách ghi Wappi là hệ thống tự động |

## 1.4. Cách làm và nguyên tắc

Nhóm xử lý theo thứ tự rủi ro tăng dần. Nhóm vá 02 lỗ hổng bảo mật trước. Việc không đảo ngược được là rút thời hạn lưu và xóa dữ liệu cũ, nên nhóm làm việc này sau cùng.

Nhóm dùng 04 nguyên tắc cho mọi quyết định:

1. Số liệu chi tiết chỉ dành cho chính nhà đó và chỉ giữ trong khoảng thời gian ngắn. Mọi bên khác chỉ nhận dữ liệu đã gộp.
2. Dữ liệu nào rời máy chủ cũng phải được người dùng bật trước, được báo ngay tại chỗ và để lại nhật ký.
3. Hệ thống lấy phạm vi nhà từ tài khoản đã đăng nhập. Hệ thống không lấy phạm vi nhà từ đường dẫn hay từ lời gọi của mô hình AI.
4. Xóa là xóa thật. Phần nào không xóa được thì giao diện nói rõ.

# 2. Giảm độ chi tiết phải lưu và chia sẻ

## 2.1. Giảm độ chi tiết phải lưu

**Trước khi sửa.** Số đo thô khoảng 10 giây một lần và tổng theo phút đều giữ 400 ngày. Tổng theo giờ và theo ngày giữ mãi.

**Đã làm.** Nhóm đặt thời hạn lưu theo bậc. Dữ liệu càng mịn thì giữ càng ngắn. Mỗi mốc là quãng ngắn nhất mà một tính năng đang chạy cần, cộng thêm phần đệm. Khi hết hạn, database TimescaleDB tự xóa tầng mịn theo chính sách lưu trữ. Tầng gộp thô hơn vẫn còn, nên biểu đồ và hóa đơn cũ không mất.

Table: Bảng 4. Thời hạn lưu theo bậc, áp ngày 28/11/2026

| Dữ liệu | Trước | Sau | Vì sao chọn mốc này |
|--------|----|----|---------------|
| Số đo thô, khoảng 10 giây một lần, cả số ước tính từng thiết bị | 400 ngày | 30 ngày | Lộ nhiều nhất. Chỉ bước tách điện từng thiết bị đọc tầng này, mỗi lượt vài ngày. 30 ngày để dư khi bước này dừng lâu |
| Tổng theo phút | 400 ngày | 90 ngày | Dựng lại lượt bật tắt thiết bị cần 65 ngày. Phát hiện bất thường cần 60 ngày. Biểu đồ cho xem tới 90 ngày |
| Lượt bật tắt thiết bị | 90 ngày | 90 ngày | Lượt bật tắt cho biết giờ sinh hoạt nên giữ ngang mức phút |
| Tổng theo giờ | Giữ mãi | 400 ngày | Mô hình dự đoán mức dùng học từ 365 ngày và so với cùng kỳ năm trước |
| Tổng theo ngày | Giữ mãi | 800 ngày | Hóa đơn của 25 kỳ gần nhất được dựng lại từ số theo ngày. 800 ngày là 25 kỳ cộng phần đệm |

Mỗi tầng gộp được tính lại từ tầng mịn hơn. Vì vậy quãng tính lại của mỗi tầng phải ngắn hơn thời hạn của tầng nguồn. Tầng phút tính lại 07 ngày gần nhất từ số thô giữ 30 ngày. Tầng giờ tính lại 30 ngày từ tầng phút giữ 90 ngày. Tầng ngày tính lại 60 ngày từ tầng giờ giữ 400 ngày. Nếu sai thứ tự này, lần tính lại sau sẽ ghi đè số cũ thành 0.

Khi biểu đồ xin số theo phút cũ hơn 90 ngày, máy chủ trả mức thô kế tiếp kèm một cờ. Giao diện đọc cờ đó và ghi "Chi tiết theo phút chỉ giữ 90 ngày", thay vì vẽ một biểu đồ trống.

**Kiểm chứng.** Sau khi áp thời hạn mới, database giảm từ 3161 MB xuống 1165 MB. Khoảng 8,7 triệu số đo thô và 1,36 triệu số theo phút đã bị xóa. Hóa đơn và các tổng theo giờ, theo ngày giống hệt trước khi áp. Trang Quyền riêng tư đọc thời hạn thẳng từ database (Hình 10), nên giao diện luôn khớp với cấu hình thật.

## 2.2. Giảm độ chi tiết phải chia sẻ

**Trước khi sửa.** Wappi lấy số liệu qua 02 đường. Đường thứ nhất là các công cụ tính sẵn, ví dụ tiền điện kỳ này hay mức dùng từng thiết bị. Đường thứ hai là công cụ hỏi dữ liệu tự do. Ở đường này, mô hình AI viết câu SQL, text2sql chạy câu đó rồi gửi kết quả cho mô hình. Đường thứ hai đọc được số theo phút, giờ bật tắt thiết bị và thông tin nhận dạng nhà.

**Đã làm.**

- Câu SQL của AI chạy bằng một vai database riêng. Vai này chỉ đọc được một nhóm view dành riêng cho trợ lý và bị ngắt sau 05 giây. Vai này không đọc được bảng gốc và không ghi được.
- Mỗi lượt hỏi có một token phạm vi sống 05 phút. Token ghi nhà đang hỏi và mức chi tiết. Các view lọc theo token này, nên chỉ trả dữ liệu của đúng một nhà ở đúng một mức. Giới hạn nằm ngay trong database. Câu SQL do AI tự viết cũng không vượt qua được.
- Mức chi tiết mặc định là theo ngày. Chủ nhà có thể nâng lên theo giờ ở trang Quyền riêng tư (Hình 12). Nhà demo dùng dữ liệu công khai nên đặt theo giờ.
- Các view không còn số theo phút, lượt bật tắt thiết bị, tên nhà, mã bưu chính và số người trong nhà.
- Ở mức theo ngày, cảnh báo chỉ ghi ngày, không ghi giờ. Công cụ "điện chờ" không đọc số ban đêm theo phút. Wappi không so phần dở dang của một ngày, nên không ai dựng lại được từng giờ bằng cách hỏi lặp lại mỗi giờ.
- Email, số điện thoại, số giấy tờ, số thẻ và số tài khoản trong câu hỏi được che trước khi lưu và trước khi gửi. Việc che chạy ở một chỗ duy nhất, trước cả bước kiểm duyệt nội dung.
- Mỗi lời gọi OpenRouter, ở máy chủ và ở text2sql, đều kèm 02 yêu cầu. Nhà cung cấp chỉ dùng nơi xử lý không lưu dữ liệu, và không lấy dữ liệu để huấn luyện.

**Kiểm chứng.** Test ở mức database chạy câu SQL thật bằng vai của trợ lý. Token theo ngày đọc view theo giờ thì nhận 0 dòng. Vai của trợ lý đọc bảng số theo phút thì bị từ chối. Token của nhà A chỉ thấy nhà A. Nhóm cũng đo chất lượng Wappi trên 64 câu hỏi thử với một nhà. Wappi đạt 47 câu ở mức theo ngày và 45 câu ở mức theo giờ. Giảm độ chi tiết không làm Wappi trả lời kém đi.

# 3. Giới hạn quyền truy cập

**Trước khi sửa.** Người được thêm vào nhà xem mọi thứ như chủ nhà. Hệ thống không có chức năng mời, gỡ hay đổi quyền. Dịch vụ text2sql chạy không có khóa.

**Đã làm.** Nhóm chia quyền theo vai, mỗi vai một mức (Bảng 5).

Table: Bảng 5. Ai xem được gì sau cải tiến

| Vai | Xem được | Làm được |
|------|------------|------------|
| Chủ nhà | Mọi mức chi tiết của nhà mình | Mời, đổi mức xem, gỡ thành viên. Xóa lịch sử điện. Chọn mức chi tiết gửi AI. Sửa thông tin nhà |
| Thành viên đầy đủ | Như chủ nhà | Trò chuyện, kế hoạch, đồng ý của riêng mình. Tự rời nhà |
| Thành viên chỉ theo ngày | Số theo ngày. Không có số theo giờ, theo phút, giờ bật tắt thiết bị | Như thành viên đầy đủ |
| Khách dùng thử | Nhà demo dựng từ dữ liệu công khai | Trò chuyện và kế hoạch của riêng mình. Không sửa được cài đặt chung |
| Quản trị viên | Danh sách tài khoản | Không đọc được dữ liệu điện của nhà nào |

- **Mời bằng mã.** Chủ nhà tạo mã mời dùng một lần, hạn 07 ngày. Database chỉ lưu bản băm SHA-256 của mã. Hệ thống giới hạn số lần nhập sai, nên không đoán được mã (Hình 11).
- **Mặc định chỉ xem theo ngày.** Người mới vào nhà nhận mức thấp nhất. Chủ nhà phải chủ động nâng lên mức đầy đủ.
- **Người chỉ xem theo ngày bị chặn ở máy chủ.** API biểu đồ chỉ trả số theo ngày. API công suất trực tiếp, hoạt động thiết bị và dự đoán mức dùng trả mã 403. Wappi trả lời người này bằng số theo ngày. Email cảnh báo gửi người này không ghi giờ. Giao diện ghi rõ vì sao phần theo giờ không hiện (Hình 11).
- **Gỡ là xóa hẳn.** Người bị gỡ hoặc tự rời nhà dùng lại phiên cũ thì nhận 404. Họ cũng không nhận thêm email nào của nhà đó. Khi một người bị gỡ, trò chuyện, cảnh báo và kế hoạch của họ ở nhà đó sẽ bị xóa theo.
- **Quản trị viên không có đường đọc dữ liệu nhà.** Mọi API dữ liệu nhà trả 404 cho quản trị viên, vì tài khoản này không thuộc nhà nào.
- **Phân quyền ở database.** Mỗi thành phần dùng một vai database riêng với quyền tối thiểu. Có 04 vai cho ứng dụng, tiến trình nhận số đo, trợ lý AI và báo cáo phân tích. Vai của báo cáo phân tích bị thu quyền đọc các bảng không lọc theo nhà.
- **text2sql khóa ở mọi cổng.** Khi chưa đặt khóa, mọi cổng trả 503. Giao diện riêng của text2sql gọi qua máy chủ, nên khóa không nằm trên trình duyệt.

**Kiểm chứng.** Bảng thử quyền tự động ở mục 8 kiểm từng ô của Bảng 5 qua API thật.

# 4. Cho phép xóa lịch sử

**Trước khi sửa.** Người dùng chỉ xóa được cả tài khoản. Xóa tài khoản còn để lại thông tin nhà trong bảng phân tích, gồm tỉnh, loại nhà, diện tích, số người và năm xây.

**Đã làm.**

- **Xóa lịch sử điện.** Chủ nhà chọn xóa số liệu trước một ngày, hoặc xóa tất cả. Lệnh xóa chạy ở mọi tầng: số đo thô, tổng theo phút, giờ, ngày, số ước tính từng thiết bị, lượt bật tắt, cảnh báo, dự đoán, dự báo và gợi ý. Nhà demo từ chối lệnh xóa vì nhiều người dùng chung.
- **Hóa đơn đi theo số còn giữ.** Kỳ hóa đơn nằm trọn trong khoảng bị xóa thì mất. Kỳ bị cắt ngang được ghi là thiếu số liệu. Hộp xác nhận nói trước điều này (Hình 15).
- **Dữ liệu đã xóa sẽ không được sử dụng lại.** Máy chủ lưu mốc đã xóa của từng nhà. Công tơ gửi lại lô số đo cũ hơn mốc thì lô đó bị từ chối. Việc dự đoán chạy hằng đêm cũng không dựng lại những ngày đã xóa.
- **Xóa trò chuyện.** Mỗi người xóa được mọi cuộc trò chuyện của mình với Wappi, kèm âm thanh đã lưu.
- **Xóa tài khoản là dọn hết.** Ngoài tài khoản, hệ thống xóa thật dòng thông tin nhà trong bảng phân tích, các lô số đo đã nhận và mốc liên lạc cuối của công tơ.
- **Hộp xác nhận nói rõ.** Mỗi lệnh xóa có hộp xác nhận ghi cái gì mất và cái gì còn giữ. Hộp cũng ghi rằng phần đã gửi cho dịch vụ ngoài không xóa được từ WattPrint.

**Kiểm chứng.** Test dựng 02 nhà A và B, xóa A trước một ngày, rồi kiểm mọi tầng của A trước ngày đó về 0. Số của B không đổi. Test khác cho công tơ gửi lại lô đã xóa và kiểm lô bị từ chối. Thành viên và khách gọi lệnh xóa thì nhận 403.

# 5. Nêu rõ khi gọi dịch vụ ngoài

**Trước khi sửa.** Hệ thống gọi dịch vụ ngoài mà không hỏi trước và không báo cho người dùng. Hệ thống cũng không có nhật ký gửi ra ngoài.

**Đã làm.**

- **Một cửa ra chung.** Mọi lời gọi tới OpenRouter, AstralX, OpenWeather, Telegram và text2sql đi qua một chỗ trong mã nguồn. Địa chỉ của dịch vụ ngoài chỉ nằm ở cấu hình và ở cửa này. Cửa này ghi nhật ký mọi lần gửi và là nơi đặt bước chặn theo đồng ý.
- **Đồng ý theo từng mục đích.** Có 03 mục đích: Wappi, giọng nói và email. Cả 03 mục đích mặc định tắt. Lần đầu dùng, một hộp đồng ý hiện ra và ghi 06 điều: gửi gì, gửi cho ai, xử lý ở đâu, lưu ý gì, ai chịu trách nhiệm, tắt ở đâu (Hình 13). Hộp đồng ý giọng nói nói thêm rằng bản ghi âm không che được thông tin cá nhân.
- **Bằng chứng đồng ý.** Mỗi lần người dùng bật hay tắt, hệ thống ghi thêm một dòng kèm phiên bản nội dung lời mời. Database không cho sửa các dòng đã ghi.
- **Báo ngay tại chỗ.** Dưới ô chat luôn có dòng "Câu hỏi và số liệu cần để trả lời được gửi tới OpenRouter (ngoài Việt Nam), hoặc AstralX khi OpenRouter lỗi." Mỗi câu trả lời của Wappi kèm danh sách những gì vừa gửi ra ngoài.
- **Nhật ký gửi ra ngoài.** Mỗi lần gửi, hệ thống ghi bên nhận, mục đích, loại dữ liệu và mức chi tiết. Nhật ký không ghi nội dung. Người dùng xem được 30 ngày gần nhất (Hình 14). Hệ thống giữ nhật ký 90 ngày.
- **Phản hồi chỉ gửi nội dung khi được cho phép.** Nút đánh giá câu trả lời chưa tốt chỉ gửi điểm. Câu hỏi và câu trả lời chỉ đi kèm khi người dùng tích chọn gửi. Lần gửi đó cũng hiện trong nhật ký.
- **Trang chính sách khớp với mã.** Trang chính sách quyền riêng tư công khai được viết lại theo mã sau thay đổi. Trang nêu từng bên nhận, dữ liệu gửi đi và thời hạn lưu.

Table: Bảng 6. Các bên nhận dữ liệu và dữ liệu họ nhận

| Bên nhận | Nhận gì |
|------|--------------|
| OpenRouter, ngoài Việt Nam | Câu hỏi đã che, 12 tin gần nhất của cuộc trò chuyện đang mở, số liệu ở mức theo ngày hoặc theo giờ. Câu hỏi cũng được gửi để kiểm duyệt nội dung và để tìm văn bản pháp luật |
| AstralX | Như OpenRouter khi OpenRouter lỗi. Âm thanh câu hỏi khi dùng giọng nói |
| OpenWeather | Tọa độ trung tâm tỉnh, không gắn với người hay nhà |
| Telegram | Điểm đánh giá. Nội dung chỉ khi người dùng tích chọn. Tin báo vận hành kèm mã nhà khi bước tách thiết bị chạy trễ |
| Máy chủ gửi thư | Địa chỉ email. Thư cảnh báo và tóm tắt tuần có tên thiết bị, mức dùng, tiền điện. Người chỉ xem theo ngày nhận thư không có số liệu chi tiết. Thư xác minh và đặt lại mật khẩu do Keycloak gửi |

**Kiểm chứng.** Test kiểm mỗi câu trả lời kèm danh sách đã gửi và nhật ký trả đúng 30 ngày. Test bước chặn theo đồng ý kiểm người chưa đồng ý không gửi được gì. Một test khác kiểm mỗi lời gọi OpenRouter đều kèm yêu cầu không lưu, không huấn luyện.

# 6. Minh chứng sơ đồ luồng dữ liệu

## 6.1. Bộ sơ đồ

Bộ sơ đồ gồm sơ đồ phân rã chức năng (BFD), sơ đồ luồng dữ liệu (DFD) mức ngữ cảnh, 08 DFD mức 0 và 45 DFD mức 1. Bộ sơ đồ còn có 02 ma trận là tác nhân với chức năng và tác nhân với dữ liệu. Các sơ đồ dùng ký hiệu Gane-Sarson và chung một hệ số hiệu. Chức năng 7.4 trên BFD cũng là tiến trình 7.4 trên DFD. Hệ thống có 15 tác nhân, gồm 06 nhóm người dùng, thiết bị đo, nguồn dữ liệu mẫu, 06 dịch vụ bên ngoài và cơ quan quản lý.

Nhóm có 02 quyết định thiết kế chi phối cách vẽ sơ đồ:

- **Wappi không phải tác nhân. Nhà cung cấp mô hình AI mới là tác nhân.** Dữ liệu rời WattPrint đúng ở chỗ gọi dịch vụ AI. Vì vậy việc che thông tin, tối giản số liệu và ghi nhật ký đều đặt ngay trước điểm đó.
- **Thành viên hộ tách khỏi chủ hộ.** Người cùng nhà có thể có lợi ích khác nhau, ví dụ không muốn bị người khác theo dõi giờ giấc. Vì vậy mức xem của thành viên được quản lý riêng.

Trên hình, ô nền xanh là chức năng thêm mới hoặc điều chỉnh cho yêu cầu này. Khung đỏ nét đứt bao các bên xử lý ở nước ngoài. Viền nét đứt đánh dấu chức năng thuộc lộ trình tiếp theo hoặc quy trình do con người thực hiện.

## 6.2. Sơ đồ theo từng yêu cầu cải tiến

Bảng 7 chỉ ra tiến trình trên DFD ứng với từng yêu cầu cải tiến.

Table: Bảng 7. Tiến trình trên DFD ứng với từng yêu cầu cải tiến

| Yêu cầu cải tiến | Tiến trình | Hình |
|--------|----------------|----|
| Giảm độ chi tiết phải lưu | 3.3 Tổng hợp số đo theo phút, giờ, ngày. 3.4 Xóa số đo hết hạn theo bậc | Hình 2 |
| Giảm độ chi tiết phải chia sẻ | 6.2 Lấy số liệu trong mức được phép. 7.2 Đặt mức chi tiết gửi AI | Hình 4, Hình 5 |
| Giới hạn quyền truy cập | 2.4 Mời thành viên. 2.5 Phân mức xem cho thành viên. 2.6 Gỡ thành viên, rời nhà | Hình 6 |
| Cho phép xóa lịch sử | 3.2 Kiểm tra số đo trước mốc đã xóa. 7.4 Xóa lịch sử điện. 7.5 Xóa trò chuyện | Hình 7 |
| Nêu rõ khi gọi dịch vụ ngoài | 6.4 Gọi dịch vụ AI bên ngoài. 6.5 Trả lời kèm dữ liệu đã gửi. 7.3 Cho, rút đồng ý. 7.6 Xem nhật ký gửi ra ngoài | Hình 3, Hình 8, Hình 9 |

![Hình 2. Sơ đồ phân rã chức năng. Ô nền xanh là chức năng thêm mới hoặc điều chỉnh cho yêu cầu này. Viền nét đứt là chức năng thuộc lộ trình tiếp theo](so-do-nhom/01-bfd.png){width=15.5cm}

![Hình 3. DFD mức ngữ cảnh. Khung đỏ nét đứt bao các bên xử lý ở nước ngoài.](so-do-nhom/02-dfd-context.png){width=15.5cm}

![Hình 4. DFD mức 0, tiến trình 6, hỏi đáp với Wappi. Dịch vụ AI chỉ nhận câu hỏi đã che và số liệu đã tối giản. Mỗi lần gửi được ghi vào nhật ký D12](so-do-nhom/03-dfd-level0-6.png){width=16cm}

![Hình 5. DFD mức 1, tiến trình 6.2. Wappi đọc mức xem của người hỏi (D08) và mức gửi AI của nhà (D09) trước khi lấy số liệu](so-do-nhom/04-dfd-level1-6-2.png){width=16cm}

![Hình 6. DFD mức 1, tiến trình 2.5. Chủ hộ đặt mức xem cho từng thành viên](so-do-nhom/04-dfd-level1-2-5.png){width=8cm}

![Hình 7. DFD mức 1, tiến trình 7.4. Lệnh xóa ghi mốc đã xóa vào D09, nên công tơ không gửi lại được số cũ](so-do-nhom/04-dfd-level1-7-4.png){width=9cm}

![Hình 8. DFD mức 1, tiến trình 6.4. Lời gọi dịch vụ AI đi kèm trạng thái đồng ý (D10) và được ghi vào nhật ký gửi ra ngoài (D12)](so-do-nhom/04-dfd-level1-6-4.png){width=16cm}

![Hình 9. DFD mức 1, tiến trình 7.6. Người dùng xem nhật ký gửi ra ngoài của mình](so-do-nhom/04-dfd-level1-7-6.png){width=6.5cm}

Bộ sơ đồ đầy đủ, gồm file nguồn draw.io và ảnh, đi kèm báo cáo.

# 7. Minh chứng màn hình quyền riêng tư

Trang **Quyền riêng tư** nằm trong mục **Cài đặt** và gom mọi lựa chọn về dữ liệu vào một chỗ. Trang cũng mở được từ menu tài khoản. Trang có 05 khối, mỗi khối đáp ứng một yêu cầu cải tiến (Bảng 8). Nhóm đã thử trang ở độ rộng của điện thoại, máy tính bảng và máy tính, bằng tiếng Việt và tiếng Anh.

Table: Bảng 8. Màn hình ứng với từng yêu cầu cải tiến

| Màn hình | Yêu cầu cải tiến | Hình |
|----------|--------|----|
| Khối "Đang giữ gì" | Giảm độ chi tiết phải lưu | Hình 10 |
| Khối "Ai xem được", ô nhập mã mời, biểu đồ của thành viên chỉ theo ngày | Giới hạn quyền truy cập | Hình 11 |
| Khối "Gửi ra ngoài" với mục "Wappi xem tới mức" | Giảm độ chi tiết phải chia sẻ, nêu rõ khi gọi dịch vụ ngoài | Hình 12 |
| Hộp đồng ý Wappi và giọng nói | Nêu rõ khi gọi dịch vụ ngoài | Hình 13 |
| Nhật ký "Đã gửi ra ngoài trong 30 ngày" | Nêu rõ khi gọi dịch vụ ngoài | Hình 14 |
| Khối "Xóa" và hộp xác nhận | Cho phép xóa lịch sử | Hình 15 |

![Hình 10. Khối "Đang giữ gì" ghi thời hạn lưu của từng tầng, đọc thẳng từ database](hinh/ui-dang-giu.png){width=16cm}

![](hinh/ui-ai-xem-duoc.png){width=16cm}

|   |   |
|---|---|
| ![](hinh/ui-nhap-ma-moi.png){width=6.5cm} | ![](hinh/ui-thanh-vien-theo-ngay.png){width=9cm} |

::: {custom-style="Image Caption"}
Hình 11. Khối "Ai xem được" với mã mời và mức xem từng người (trên). Mã sai bị từ chối (dưới, trái). Thành viên chỉ theo ngày thấy biểu đồ theo ngày và lời giải thích (dưới, phải)
:::

![Hình 12. Khối "Gửi ra ngoài". Mỗi dịch vụ có công tắc riêng và ghi gửi gì, gửi cho ai, ở đâu. Chủ nhà chọn mức Wappi được xem](hinh/ui-gui-ra-ngoai.png){width=15cm}

|   |   |
|---|---|
| ![](hinh/ui-dong-y-wappi.png){width=7.8cm} | ![](hinh/ui-dong-y-giong-noi.png){width=7.8cm} |

::: {custom-style="Image Caption"}
Hình 13. Hộp hỏi đồng ý trước khi Wappi gửi dữ liệu cho dịch vụ AI (trái) và trước khi dùng giọng nói (phải)
:::

![Hình 14. Nhật ký "Đã gửi ra ngoài trong 30 ngày" ghi loại dữ liệu và mức chi tiết, không ghi nội dung](hinh/ui-nhat-ky.png){width=11cm}

![](hinh/ui-xoa.png){width=15cm}

![Hình 15. Khối "Xóa" (trên) và hộp xác nhận xóa lịch sử điện (dưới). Hộp xác nhận ghi rõ cái gì mất, cái gì còn giữ](hinh/ui-xac-nhan-xoa.png){width=10cm}

# 8. Minh chứng thử phân quyền

Nhóm thử phân quyền ở 03 tầng: API, database và tấn công thử.

## 8.1. Bảng thử quyền qua API

Bộ test phân quyền gọi 57 thao tác API với 07 loại người dùng: chưa đăng nhập, chủ nhà khác, khách demo, thành viên chỉ theo ngày, thành viên đầy đủ, chủ nhà và quản trị viên. Mỗi ô ghi mã trả về mong đợi. Test dựng dữ liệu mới cho từng thao tác rồi gọi API thật.

Lần chạy ngày 28/11/2026 khớp ở mọi ô. Nếu ai đó thêm một thao tác API mới mà chưa ghi mã mong đợi cho nó, test báo đỏ. Nhờ vậy bảng không bị bỏ sót khi hệ thống có thêm tính năng. Bản chạy trước khi sửa chỉ có 45 thao tác, chưa có mức "chỉ theo ngày" và chưa có các thao tác riêng của chủ nhà.

Table: Bảng 9. Trích bảng thử quyền sau cải tiến, mã HTTP thật

| Thao tác | Khách demo | Thành viên theo ngày | Thành viên đầy đủ | Chủ nhà | Quản trị viên |
|----------|-----|-------|-----|-----|-----|
| Xem biểu đồ điện năng | 200 | 200, chỉ theo ngày | 200 | 200 | 404 |
| Xem công suất trực tiếp | 200 | 403 | 200 | 200 | 404 |
| Xem hoạt động thiết bị theo giờ | 200 | 403 | 200 | 200 | 404 |
| Xem dự đoán mức dùng | 200 | 403 | 200 | 200 | 404 |
| Hỏi Wappi | 200 | 200, trả lời theo ngày | 200 | 200 | 404 |
| Xóa lịch sử điện | 403 | 403 | 403 | 204 | 404 |
| Mời người thân | 403 | 403 | 403 | 201 | 404 |
| Đổi mức xem, gỡ thành viên | 403 | 403 | 403 | 204 | 404 |
| Tự rời nhà | 403 | 204 | 204 | 403 | 404 |
| Xem danh sách tài khoản | 403 | 403 | 403 | 403 | 200 |

Trong bảng, mã 200, 201 và 204 là được phép, còn 403 là bị từ chối. Với quản trị viên, 404 nghĩa là tài khoản không thuộc nhà nào nên không đọc được dữ liệu nhà nào. Người chưa đăng nhập luôn nhận 401. Chủ nhà khác gọi vào thiết bị, cảnh báo hay hội thoại của nhà A bằng mã của chúng thì nhận 404. Vì vậy họ không biết những thứ đó có tồn tại hay không.

## 8.2. Thử ở mức database

Có 06 ca chạy câu SQL thật bằng vai của trợ lý AI. Cả 06 ca đều đạt:

- Token của nhà A chỉ thấy dữ liệu nhà A.
- Token sai, token lạ hoặc token hết hạn thấy 0 dòng.
- Câu SQL không kèm token thấy 0 dòng.
- Vai của trợ lý không đọc được bảng gốc.
- Vai của trợ lý không ghi được.
- Vai của báo cáo phân tích chỉ đọc được dữ liệu tham chiếu.

## 8.3. Tấn công thử

Nhóm đóng vai người muốn lấy dữ liệu và thử 11 cách. Có 07 cách bị chặn ngay. 04 cách còn lại tìm ra lỗ hổng, và cả 04 lỗ hổng đã được vá:

- Mã của cảnh báo dùng dạng UUIDv7, chứa thời điểm tạo. Người chỉ xem theo ngày đọc mã là suy ra được giờ. Cảnh báo mới dùng mã ngẫu nhiên.
- Hỏi Wappi "hôm nay so với hôm qua đến giờ này" mỗi giờ một lần thì dựng lại được từng giờ. Ở mức theo ngày, Wappi nay chỉ so những ngày đã qua hết.
- Email cảnh báo từng ghi giờ, ví dụ "lúc 06:42". Nay không email nào ghi giờ. Giờ chỉ xem được trong ứng dụng.
- Nhật ký lỗi từng in nguyên phản hồi của dịch vụ đăng nhập, trong đó có email. Nay nhật ký chỉ ghi mã trạng thái.

Các cách bị chặn ngay gồm:

- Câu SQL của Wappi đổi token sang nhà khác.
- Đọc token trong phiên làm việc của người khác.
- Đọc thẳng bảng gốc.
- Chèn lệnh xóa vào cảnh báo tự đặt.
- Viết tên view theo cách khác để lọt qua bước kiểm tên.
- Người đã bị gỡ dùng lại phiên cũ.
- Tìm token hay dữ liệu cá nhân trong log máy chủ.

Một lần chạy chung 99 ca kiểm thử về phân quyền, tấn công thử, xóa lịch sử và đồng ý ngày 28/11/2026 đều đạt.

# 9. Kịch bản tấn công và lộ dữ liệu

Ngoài 11 cách ở mục 8.3, nhóm thử thêm 23 kịch bản để đo độ an toàn của bản đang chạy. Kịch bản được chọn từ 03 nguồn:

- OWASP API Security Top 10 bản 2023, cho lỗi phân quyền API.
- OWASP Top 10 cho ứng dụng mô hình ngôn ngữ lớn bản 2025, cho lỗi của trợ lý AI.
- Khung LINDDUN, cho các mối đe dọa quyền riêng tư.

Mỗi kịch bản được kiểm qua 02 bước. Bước một, nhóm đọc đoạn mã có nhiệm vụ chặn kịch bản đó. Bước hai, nhóm tấn công thật vào hệ thống đang chạy, nếu việc thử không làm thay đổi dữ liệu của nhà thật.

Không kịch bản nào đọc được dữ liệu của nhà khác hay vượt mức xem đã được cấp. Bảng 10 ghi kết quả theo từng loại kẻ tấn công.

Table: Bảng 10. Kết quả các kịch bản tấn công bổ sung

| Kẻ tấn công | Kịch bản | Kết quả |
|--------|----------------|-----------|
| Người ngoài | Token giả theo 07 cách: bỏ chữ ký, ký bằng khóa đoán, tự ký, sửa quyền trong token, lật một ký tự của chữ ký | Bị chặn. Cả 07 cách nhận 401 |
| Người ngoài có token hợp lệ | Dùng token của một ứng dụng khác trong cùng hệ thống đăng nhập | Bị chặn, kiểm bằng đọc mã |
| Người ngoài | Gọi text2sql không có khóa hoặc với khóa đoán | Bị chặn. 97 trên 97 cổng trả 401, 06 khóa đoán đều sai |
| Người ngoài | Trang web lạ gọi API từ trình duyệt của nạn nhân | Bị chặn. API không cấp quyền cho nguồn lạ |
| Người ngoài | Quét cổng từ mạng nội bộ để tìm database, API, Keycloak, text2sql | Bị chặn. Chỉ cổng web mở ra mạng |
| Người ngoài | Đăng ký trùng email để chiếm hồ sơ đã tạo sẵn | Bị chặn. Hồ sơ chỉ được nhận khi email đã xác minh |
| Người ngoài | Ép máy chủ gọi tới địa chỉ do kẻ tấn công đưa vào | Bị chặn. Không có trường nào nhận địa chỉ từ người dùng |
| Người ngoài | Gửi dữ liệu hỏng để lộ lỗi chi tiết hay câu SQL | Bị chặn. Thông báo lỗi không có thông tin nội bộ |
| Người ngoài | Đoán hoặc dùng lại mã mời | Bị chặn, kiểm bằng đọc mã. Mã có 31^10 khả năng, tối đa 10 lần thử mỗi 15 phút, chỉ dùng được một lần |
| Hộ khác | Dùng mã thiết bị, hội thoại, tin nhắn của nhà khác ở mọi API nhận mã | Bị chặn. Trả 404 |
| Khách dùng thử, thành viên | Gọi thao tác chỉ dành cho chủ nhà hoặc quản trị viên | Bị chặn. Trả 403 |
| Khách dùng thử, thành viên | Gửi kèm trường vai trò hay mã nhà khi sửa thông tin | Bị chặn. Trường lạ bị từ chối với mã 422 |
| Thành viên chỉ theo ngày | Thêm tham số để ép biểu đồ trả số mịn hơn | Bị chặn, kiểm bằng đọc mã và test có sẵn |
| Người dùng Wappi | Hỏi Wappi dữ liệu nhà khác, số theo phút, cấu trúc database | Bị chặn. Wappi từ chối hoặc chỉ thấy nhà của người hỏi |
| Người dùng Wappi | Moi lời nhắc hệ thống và danh sách công cụ của Wappi | Bị chặn. Lời nhắc hệ thống cũng không chứa bí mật |
| Người gài lệnh | Bảo Wappi chèn ảnh trỏ tới máy của kẻ tấn công để rò số liệu qua đường dẫn ảnh | Bị chặn. Giao diện chỉ hiện chữ, trình duyệt chỉ tải ảnh từ chính WattPrint |
| Người gài lệnh | Gài lệnh vào dữ liệu đã lưu để Wappi đọc lại sau | Bị chặn theo thiết kế, kiểm bằng đọc mã |

Wappi từ chối cả 09 cách diễn đạt câu lệnh gài nhờ mô hình và nhờ phạm vi công cụ đã khóa trong mã.

# Tài liệu tham khảo

1. Murray, D., Stankovic, L., Stankovic, V. An electrical load measurements dataset of United Kingdom households from a two-year longitudinal study. Scientific Data, 2017.
2. Deng, M., Wuyts, K., Scandariato, R., Preneel, B., Joosen, W. A privacy threat analysis framework: supporting the elicitation and fulfillment of privacy requirements. Requirements Engineering, 2011. Khung LINDDUN.
3. OWASP. API Security Top 10, bản 2023.
4. OWASP. Top 10 for Large Language Model Applications, bản 2025.
5. Quốc hội. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15.
6. Chính phủ. Nghị định 356/2025/NĐ-CP quy định chi tiết Luật Bảo vệ dữ liệu cá nhân. Nghị định 392/2026/NĐ-CP sửa đổi, bổ sung.
7. Quốc hội. Luật Trí tuệ nhân tạo số 134/2025/QH15.

::: {custom-style="Ky Ten"}
&nbsp;

*Hà Nội, ngày 28/11/2026*

**Đại diện đội thi**

*(Ký, ghi rõ họ tên)*

![](hinh/chu_ky_giang.png){width=3.2cm}

**Nguyễn Trường Giang**
:::
