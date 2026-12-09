# Đối chiếu kiểm kê nghiệp vụ

Đọc mã nguồn ngày 2026-12-05. Bảng tổng hợp và các tài liệu đã cập nhật ở [00. Tổng quan](../00-tong-quan/README.md).

## Phạm vi đã đối chiếu

- FastAPI có 145 decorator, theo nhóm 01–09 lần lượt là 15, 14, 13, 4, 16, 7, 12, 64 và 0. Đối chiếu phương thức, đường dẫn sau khi ghép tiền tố router và dòng bảng trong từng nhóm. Tính `api_route` authz một lần với 7 phương thức.
- Dashboard có 17 page, 5 layout, 7 handler và 1 file 404. Web có 4 page, 1 layout, 1 file 404 và 2 route metadata. Đối chiếu file nguồn với tài liệu có liên kết tới file.
- Rà các vị trí dùng dialog, sheet, tabs, xác nhận, popover, bộ chọn và DatePicker trong Dashboard features. Rà tabs của landing và ba trang theme Keycloak, phần chuyển ngôn ngữ, form mặc định và email tiếng Việt.
- Xuất 13 PNG ở tỷ lệ 1 và mở từng sơ đồ. Hai kiểm tra Diagram Design qua cả 13 HTML. Kiểm tra đường dẫn tương đối trong Markdown không tìm thấy file đích bị thiếu.

## Quy tắc chọn mẫu

Mỗi dòng ghi ít nhất năm quy tắc đối chiếu với mã được dẫn trong README của nhóm.

| Nhóm | Quy tắc đối chiếu | Sai hoặc thiếu đã sửa |
|---|---|---|
| 01 | PKCE và lựa chọn Google trên Expo, thời hạn access token 900 giây, refresh token chỉ dùng một lần, mật khẩu từ 12 ký tự, xác minh email, quota khách demo, điều kiện form đăng ký tùy chỉnh. | Sửa mô tả đăng ký và đặt lại mật khẩu trên Expo. Thêm 3 route demo mobile với hiện trạng chưa có caller, gỡ 2 dòng tra cứu hộ bị lặp, bổ sung gốc và 404 Dashboard, layout locale và điều kiện theme chuyển về form mặc định. |
| 02 | Một membership mỗi người, ngày chốt 1–28, diện tích tối đa 10.000 m², mã mời 7 ngày, giới hạn 10 lần trong 15 phút, quyền chủ hộ ngoài demo khi xóa lịch sử và mốc ngày ICT. | Bổ sung dialog/sheet xác nhận và sơ đồ xóa lịch sử. Thêm chú giải sơ đồ gia nhập. |
| 03 | Chuỗi công tơ tối đa 90 ngày, 600 điểm theo mặc định, trần 2.000, SSE poll 3 giây, nối lượt chạy qua khoảng nghỉ 2 phút, ngưỡng 5 Wh, cache thời tiết 600 giây. | Bổ sung healthcheck Core, popover thời tiết và các bộ chọn điện thiết bị, tuần/tháng. Thêm chú giải sơ đồ replay/NILM. |
| 04 | Múi giờ ICT, áp ngưỡng 95% độ phủ, tối đa 25 kỳ tính lại, lịch sử cũ trước, dự báo tuần dùng 28 ngày và cần 7 ngày đủ dữ liệu, dự báo thiết bị 7 ngày. | Bổ sung popover giải thích dự báo tại Thống kê. |
| 05 | Mỗi ngày cần 20 giờ đo cho kế hoạch, ngưỡng 14 mẫu sai số, cửa sổ bổ sung 7 ngày, lịch sử tối đa 12, hạn watch một lần 90 ngày, hạn watch lặp 365 ngày, nhóm so sánh yêu cầu 90% độ phủ. | Bổ sung tabs tuần, DatePicker và bộ chọn biểu đồ bất thường. Thu hẹp vùng trống phía trên sơ đồ watch. |
| 06 | Ba tùy chọn email mặc định tắt, khử trùng cảnh báo theo hộ/nguyên nhân/ngày ICT, độ tươi tối đa 1 ngày, watch gửi cho người tạo, lease 60 giây, tối đa 5 lần lỗi, Telegram giới hạn 3.500 ký tự. | Sửa thời điểm kiểm tra trạng thái cảnh báo và điều kiện kiểm tra người nhận trước SMTP. Đồng bộ chữ ở sơ đồ. |
| 07 | Câu hỏi tối đa 2.000 ký tự, chat tối đa 4 vòng công cụ, lịch sử tối đa 100 hội thoại, nội dung phản hồi chỉ chia sẻ khi chọn, audio tối đa 10 MiB, Voice tạm ngưng. | Gắn nguồn sheet lịch sử và dialog đồng ý. Dời nhãn sơ đồ để đọc được đường nối. |
| 08 | Phân trang kết nối 1–100, biểu thức metric tối đa 10.000 ký tự, tối đa 50 miền cho metric, retrieve `k` từ 1–10, tối đa 50 lượt lịch sử, validate tối đa 100 field và 1.000 hàng, thứ tự ưu tiên khi job lỗi. | Làm rõ điều kiện job được thử lại, thất bại hoặc bị thay thế. Sửa đường nối và khoảng cách nhãn ở hai sơ đồ. |
| 09 | Ba câu mẫu, thời gian đọc 700 ms, xử lý 1.100 ms, tự chạy sau 1.200 ms, locale tắt tự phát hiện, giữ query khi đổi locale, robots và sitemap khi thiếu URL production. | Sửa mô tả điều kiện bắt đầu bản thử. Nới khoảng cách nhãn phần thời gian. |

Kiểm kê đọc mã nguồn và kiểm hình SVG qua Chromium. Chưa chạy các luồng HTTP, Keycloak, email, Voice, Text2SQL hoặc Expo trên thiết bị. Các quy tắc ngoài mẫu chưa được tái kiểm từng dòng.

