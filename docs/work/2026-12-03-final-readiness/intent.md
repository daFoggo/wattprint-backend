# Bản final: chạy chuẩn ở local, sẵn sàng đưa lên server

## Yêu cầu (chủ repo, 03/12/2026)
"Giờ chưa deploy nên được nhưng cần đảm bảo mọi thứ chạy chuẩn local và ready để push lên 1 server nào đó."
Trả nợ trong `debt.md` của các repo, trừ bài toán NILM.

## Xong khi
1. Từ bản clone sạch, volume trống: theo README, dựng được cả hệ (gồm agent) và seed được dữ liệu mẫu.
2. Mọi container healthy; full test, newman và build web đạt; CI xanh.
3. Cấu hình cho server nằm ở env, `.env.example` đủ biến; không còn mật khẩu hay URL dev gắn cứng.
4. `debt.md` chỉ còn giới hạn cố ý, mỗi mục có điều kiện trả.

## Thứ tự
| Đợt | Việc |
|---|---|
| 0 | Đối chiếu từng mục debt với mã, xóa mục đã xong |
| 1 | Chạy thử từ clone sạch (project compose riêng, không đụng volume dev), ghi mọi chỗ gãy và sửa |
| 2 | Sẵn sàng server: tách role account-db, copilot-db; backup; tách khóa export khỏi khóa ký claim; guest `amqp` và các giá trị dev ra env; cổng chỉ mở qua gateway; tài liệu deploy |
| 3 | Lỗi chức năng: web nhận 202 khi xóa tài khoản; định dạng lỗi Envoy; từ điển 12 view của agent; text2sql khai 4xx; một lệnh dựng cả hệ; newman trong CI với seed nhỏ |
| 4 | Nợ nhỏ: dọn `tb_outbox`, truy vấn thừa ở authz, CORS `X-Missing-Services`, test retention chập chờn, test đồng thời join/delete, downgrade notification, mốc 6 giờ cho người xem theo ngày |
| 5 | Viết lại báo cáo, slide, DOCX/PDF theo mã cuối |

## Giả định (chưa được xác nhận)
- Dự báo (House 2) và các `shortcut:` về quy mô để lại như giới hạn đã biết.
- Chưa được phép push; "CI xanh" chờ phép đó.
- Chưa deploy; bảng account, copilot cũ trong `db` chỉ xóa sau khi chạy ổn một tuần.
- Server đích chưa chọn: giả định một máy Linux có Docker và nginx kết thúc TLS.

## Thêm (chủ repo, 03/12/2026): xóa hết những gì dư thừa, cũ
Làm ở đợt 0, mọi repo: mã chết, shim và đường tạm của migration, script một lần, tài liệu và sơ đồ lỗi thời, tệp xuất cũ, biến env không dùng, image và container bỏ.

| Loại | Cách xử lý |
|---|---|
| Tệp được git theo dõi | kiểm không còn nơi tham chiếu, xóa, commit theo nhóm (lấy lại được từ lịch sử) |
| Không lấy lại được: tệp ngoài git, dataset, `backups/`, volume Docker, bảng và database, stash, nhánh | liệt kê kèm kích thước, hỏi chủ repo trước khi xóa |
| NILM (mã, dataset, hồ sơ) | không đụng |
| `docs/work/` | hỏi: giữ làm hồ sơ hay xóa |
