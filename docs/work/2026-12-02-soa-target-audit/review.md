# Review: áp dụng đúng vào ca dùng thật
Lane L. Ngân sách: R1 opus + tối đa 2 vòng scoped. Base: 4d31d8e. Snapshot R1: 860aef746c058c1f53fc3f80b8a8532965dc046a

## R1 (opus), verdict: fix 1-6
| # | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| 1 | Must | Bản đọc text2sql không bao giờ xóa dữ liệu nhà đã bị energy xóa | `tb_erased_home` + `GET /internal/export/erased`; text2sql xóa `analytics` của nhà đó; retention dùng chung cấu hình |
| 2 | Must | Kéo theo watermark bỏ sót dòng đổi tại chỗ (giờ đang mở, hóa đơn) | `lookback` bằng cửa sổ làm mới mỗi tập, watermark từ now-lookback, upsert |
| 3 | Should | Giới hạn IP cho /demo vô nghĩa sau BFF; lý do "header giả được" sai; "đăng nhập" không có route | Viết lại hàng: chỉ IP ở route Expo trực tiếp và route công khai; khách demo ở account; bỏ đăng nhập |
| 4 | Should | Idempotency-Key trùng giữa các vòng chat | `<reply_id>:<vòng>:<i>` hoặc id lời gọi LLM |
| 5a | Should | `sub` Keycloak không chọn trước được | Khóa theo username, dọn theo `GET /users?username=&exact=true` |
| 5b | Should | Kiểm nhà demo đặt sau tác dụng phụ; energy không phải bên tham gia thật | Kiểm ở bước 0 như hôm nay; nói rõ luồng khách demo là account↔Keycloak, luồng nhiều service của đề là xóa tài khoản |
| 6 | Should | Dòng 103 và 119 mâu thuẫn về đường dọn khách hết hạn | Khách hết hạn đi qua sự kiện; consumer gọi cùng hàm erase |
| 7 | Minor | 120 s là giữa hai gói tin, không phải tổng | Ghi rõ |
| 8 | Minor | erase retry không có Idempotency-Key | Thêm `<saga_id>:<service>` |

Ruling: không bác phát hiện nào.

## R2 (sonnet, scoped), verdict: fix 3 (N1)
Snapshot R2: 987273e7c33731cda299850ebc08f95379ec4e5e
| # | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| N1 | Should | Giới hạn theo IP vẫn sai với web (BFF) cho /demo/homes, /homes/provinces; Expo chỉ gọi /users/me | Bỏ giới hạn theo IP; gateway chỉ đặt trần tải tổng; hạn mức theo người ở service; sơ đồ đổi chữ |
| N2 | Minor | design.md:111 không nói về hóa đơn; thiếu lookback cho device_estimate | Dẫn `insight/jobs.py:44-57`; thêm lookback device_estimate; ghi chưa kiểm mã billing |
 Không kiểm được: Keycloak 26.2 có nhận `id` client gửi không (5a): thiết kế không còn phụ thuộc vào điều đó.

## R3 (sonnet, scoped), verdict: ship
Cả N1 và N2 đã sửa, không có mâu thuẫn mới. Minor còn lại (dẫn `insight/worker.py:30` cho chu kỳ hằng giờ) đã sửa. Đã tự kiểm: Expo chỉ gọi `/users/me` (`src/features/profile/api.ts:6`).
Ngân sách: R1 opus + R2 + R3 sonnet = 3/3. Không còn phát hiện mở, không có nợ mới.
Ngoài phạm vi, chưa đồng bộ: `docs/course/soa/report/07-gateway-envoy.md`, `08-kien-truc-muc-tieu.md` và `envoy-gateway-design.md` (báo cáo cũ, chưa cập nhật theo target.md).
