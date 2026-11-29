# Hỏi đáp với ban giám khảo: Bảo vệ dữ liệu nếp sinh hoạt

Soạn ngày 28/11/2026 theo [minh chứng](../../evidence/privacy.md). Câu trả lời viết để nói miệng.

## Vấn đề và cách tiếp cận

**1. Dữ liệu điện thì lộ được gì? Nhóm có đo không hay chỉ nói?**
Nhóm có đo trên bốn nhà của bộ REFIT bằng một quy tắc đơn giản. Số liệu theo phút và theo giờ gợi ý được giờ thức
dậy, giờ đi ngủ, ngày vắng nhà. Số liệu theo ngày không cho giờ nào, nhưng vẫn có thể lộ ngày vắng nhà. Mốc so sánh
cũng suy từ công tơ, không phải ghi chép thật về người trong nhà.
Mở: [granularity-risk](../../evidence/privacy/granularity-risk.md).

**2. Nhóm đã cải thiện những gì?**
Bốn việc theo đúng góp ý: giảm độ chi tiết lưu và chia sẻ, giới hạn người xem, cho xóa lịch sử, nói rõ khi gọi dịch
vụ ngoài. Kèm ba minh chứng: sơ đồ luồng dữ liệu, màn hình quyền riêng tư, bảng thử quyền.

## Giảm độ chi tiết

**3. Vì sao vẫn thu số đo 10 giây?**
Nhận ra từng thiết bị từ công tơ tổng cần số đo dày. Nhóm giữ nó 30 ngày, không đưa cho AI, và người xem theo ngày
không thấy.

**4. Thời hạn lưu là bao lâu, vì sao chọn vậy?**
10 giây: 30 ngày. Theo phút và lượt bật tắt: 90 ngày. Theo giờ: 400 ngày. Theo ngày: 800 ngày. Mỗi mốc theo nhu cầu
tính toán: dựng lại và phát hiện bất thường đọc khoảng 60 đến 65 ngày, mô hình dự đoán học 365 ngày, hóa đơn giữ 25 kỳ.
Đây là lựa chọn thiết kế, không phải con số luật định.

**5. Rút ngắn lưu trữ có làm hỏng chức năng không?**
Nhóm so trước và sau khi áp: hóa đơn và tổng theo giờ, theo ngày không đổi, database từ 3161 MB còn 1165 MB.

**6. AI chỉ xem theo ngày thì trả lời có kém đi không?**
Nhóm chạy 64 kịch bản trên một nhà, mỗi mức một lượt, ba giám khảo mù: theo giờ đạt 45, theo ngày đạt 47. Chênh vài
câu là nhiễu, không kết luận mức nào tốt hơn. Khác biệt do mức chi tiết nằm ở hai câu về điện chờ: ở mức ngày Wappi
nói rõ không xem được do cài đặt riêng tư. Mở: [d2-ai-detail](../../eval/d2-ai-detail-2026-11-28.md).

## Giới hạn truy cập

**7. Trong một nhà, ai xem được gì?**
Chủ nhà mời người thân bằng mã dùng một lần, hết hạn sau 7 ngày. Người mới mặc định chỉ xem theo ngày. Người đó không
thấy công suất đang dùng, thiết bị đang bật, biểu đồ theo giờ. Máy chủ chặn, không chỉ ẩn trên giao diện.

**8. Làm sao biết phân quyền chặn thật?**
Bảng thử gọi 57 thao tác API với bảy chủ thể và ghi mã trả về thật; thêm API mà thiếu dòng trong bảng thì test đỏ.
Mở: [bảng sau khi sửa](../../evidence/privacy/permission-matrix-after.md).

**9. Trong bảng, chủ nhà khác nhận mã 200 ở hóa đơn, sao gọi là chặn?**
API đó không nhận mã nhà từ người gọi, nên mỗi người nhận hóa đơn của chính nhà mình. Gọi vào đối tượng cụ thể của nhà
khác thì nhận 404.

**10. Nhóm có thử tấn công không?**
Có, nhóm tự thử, chưa có bên độc lập. Tìm ra năm lỗ và đã vá, ví dụ mã cảnh báo làm lộ thời điểm, email cảnh báo ghi
giờ. Còn một chỗ mở: người xem theo ngày vẫn thấy tiền điện và số theo thiết bị hôm nay cập nhật liên tục.
Mở: [attacks](../../evidence/privacy/attacks.md).

**11. Quản trị viên và nhóm phát triển có đọc được không?**
Tài khoản admin chỉ xem danh sách tài khoản, không có API đọc dữ liệu một nhà. Người vận hành có quyền máy chủ và
database thì đọc được tất cả, và hiện chưa có nhật ký truy cập. Đây là giới hạn nhóm nói thẳng.

**12. AI có thể bị dụ đọc dữ liệu nhà khác không?**
Quyền nằm ở database, không nằm ở lời nhắc. Vai database của AI chỉ thấy nhà ghi trong mã phiên, không đọc bảng gốc,
không ghi được.

## Xóa dữ liệu

**13. Xóa là xóa thật hay chỉ ẩn?**
Xóa thật trong database đang chạy, ở mọi tầng lưu; hóa đơn tính lại theo số còn giữ. Công tơ gửi lại lô cũ hay tác vụ
hằng đêm không dựng lại phần đã xóa. Bản sao lưu trên máy chủ nhóm chưa kiểm.

**14. Xóa lịch sử thì trò chuyện cũ còn không?**
Còn, đó là nút riêng, vì câu trả lời cũ có thể chứa số liệu. Người dùng xóa hết trò chuyện bằng một thao tác. Dữ liệu
đã gửi cho dịch vụ ngoài thì không thu hồi được, và hộp xác nhận ghi rõ điều đó.

## Dịch vụ ngoài

**15. Dữ liệu đi ra những đâu?**
Dịch vụ AI qua OpenRouter, đặt ngoài Việt Nam; AstralX cho giọng nói và làm dự phòng, chưa rõ nơi đặt máy chủ;
OpenWeather chỉ nhận tọa độ tỉnh; Telegram nhận đánh giá; máy chủ email. Đăng nhập qua Google và email tài khoản đi
đường riêng, không ghi trong nhật ký.

**16. Người dùng biết bằng cách nào?**
Trước khi gửi, Wappi và giọng nói hỏi đồng ý theo từng mục đích; chưa đồng ý thì máy chủ từ chối. Mỗi câu trả lời kèm
danh sách đã gửi, và có nhật ký 30 ngày. Nhật ký ghi loại dữ liệu, không ghi nội dung.

**17. Bên nhận có lưu hay dùng dữ liệu để huấn luyện không?**
Mỗi lần gọi OpenRouter nhóm gửi kèm yêu cầu không lưu, không huấn luyện. Nhóm không kiểm chứng được phía họ. Với
AstralX nhóm chưa biết thời gian giữ.

**18. Che dữ liệu cá nhân thế nào?**
Email, số điện thoại, số giấy tờ trong câu hỏi bị che trước khi lưu và gửi. Che theo mẫu, chưa nhận ra tên người, địa
chỉ; âm thanh gốc không che được.

## Pháp lý và hướng tiếp

**19. Nhóm đối chiếu quy định nào?**
Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Nhóm đã đối chiếu thiết kế với các điều về đồng
ý, xóa, thời hạn, chuyển dữ liệu ra nước ngoài. Hồ sơ đánh giá tác động chưa nộp; nhóm không nhận là đã tuân thủ đầy đủ.
**Đối chiếu bản Công báo trước khi nói số điều.**

**20. Bị lộ dữ liệu thì làm gì?**
Nhóm có bản nháp quy trình báo cáo trong 72 giờ. Chưa diễn tập.
Mở: [incident-72h](../../evidence/privacy/incident-72h.md).

**21. Sao không xử lý ngay tại nhà để khỏi gửi dữ liệu lên?**
Đó là hướng tốt nhất về riêng tư: tách thiết bị trên thiết bị biên, chỉ gửi tổng hợp. Cần phần cứng và triển khai mô
hình xuống thiết bị, nhóm chưa làm.

**22. Hạn chế lớn nhất hiện nay?**
Ba điểm: người vận hành vẫn đọc được mọi dữ liệu; dữ liệu gửi cho dịch vụ ngoài không kiểm soát được nữa; mới thử trên
dữ liệu công khai, chưa trên hộ Việt Nam.

## Câu không nên nói

- "Dữ liệu được mã hóa" (mã hóa ổ đĩa, sao lưu chưa kiểm).
- "Hệ thống không biết nếp sinh hoạt" (máy chủ vẫn xử lý số đo chi tiết).
- "Đã tuân thủ luật" (hồ sơ chưa nộp, văn bản chưa đối chiếu Công báo).
- "Dữ liệu không rời Việt Nam" (OpenRouter ở ngoài Việt Nam).

## Khi demo

- Nhà demo không mời được người và không xóa được lịch sử. Muốn diễn mã mời hoặc xóa thì chuẩn bị một nhà thật.
- Chuyển người sang "Theo ngày" xóa trò chuyện của họ ngay, không có hộp hỏi lại.
