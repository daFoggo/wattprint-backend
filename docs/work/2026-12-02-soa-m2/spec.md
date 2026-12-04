# Spec M2: thông báo và RabbitMQ

Lane L (alembic, auth). Nguồn quyết định: [target.md](../../system/architecture/target.md) mục 5, 7.1, 10 (M2); user giao quyền quyết. Base: d33a8a2.

## Yêu cầu
1. `app/common/events.py`: outbox cùng giao dịch, vòng phát với publisher confirm và `SKIP LOCKED`, inbox `tb_processed_message`, queue quorum + DLQ, `replay_dlq`.
2. Service notification là tiến trình riêng, có database riêng (`notification-db`), cây alembic riêng, Dockerfile riêng; 4 route công khai (preferences GET/PATCH, GET /notifications, POST /notifications/test) qua Envoy; nhận danh tính từ header gateway, không đọc `tb_users`.
3. Hàng gửi hai pha (mục 7.1): pha 1 chỉ ghi inbox và một hàng chờ theo nhà; pha 2 gọi account `recipients` ngay lúc gửi, kiểm cảnh báo còn mở và còn mới, áp quy tắc cũ (viewer, đồng ý email, chủ theo dõi, `notify_tier`/`notify_anomaly`, mức `daily` nhận bản chung), thuê hàng 60 s, commit rồi mới gọi SMTP, thử lại 1/5/30 phút rồi DEAD; account/energy lỗi thì hẹn lại không tính lần thử.
4. Bên phát: insight ghi `tb_outbox` cùng giao dịch với `tb_alert` đúng một lần khi alert đủ điều kiện gửi lần đầu (cột `notified_at`); NILM lag và phản hồi xấu của copilot cũng đi qua outbox; monolith không còn gửi thư hay Telegram.
5. Route nội bộ (`X-Service-Key`, Envoy 404 `/internal`): account `recipients`, `recipient`; energy `weekly-summary`, `alerts/{id}/status`; notification `outbound`; `GET /users/me/outbound` ghép từ notification, vắng thì kèm `X-Missing-Services`.

## Areas of concern
- Gửi trùng: sự kiện giao hai lần, hai worker, chết giữa SMTP và `SENT` (khe còn lại hẹp hơn hôm nay).
- Đồng ý bị rút giữa sự kiện và lúc gửi.
- Một lần `alert` đi info → warning phải phát đúng một sự kiện.
- Dữ liệu cũ (`tb_user_preference`, `tb_notification_log`) sao chép sang notification-db; bảng cũ chỉ bỏ ở M5.4.
- Hai tiến trình (api, insight) cùng chạy vòng outbox.
