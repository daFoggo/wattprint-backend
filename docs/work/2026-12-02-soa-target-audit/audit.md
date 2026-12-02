# Audit: ca dùng thật (2026-12-02)
Ba lượt đọc mã (backend, agent, web, expo), chỉ ghi điều có file:line. Nguồn của các quyết định trong target.md §3, §5.

## Saga: lỗi nửa chừng thật
1. Xóa tài khoản: commit ở `auth/services/account.py:63`, Keycloak sau đó (`:65-73`); Keycloak lỗi thì dữ liệu đã mất, trả 503, đăng nhập lại tạo hồ sơ rỗng (`auth/services/user.py:11-43`). Web gọi một lần, chờ 204 (`features/auth/server.ts:23-25`).
2. Khách demo: `demo.py:228-260`; `kc.delete` lỗi chỉ log (`:183-189`); `_purge` chỉ quét `tb_users` (`:209-225`) nên tài khoản Keycloak mồ côi không bao giờ dọn; lỗi trong `except` thay lỗi gốc (`:255-259`).
3. Chat có công cụ ghi: `copilot/services/chat.py:360,396,431-436,297`: bản ghi tạo ở vòng trước còn, câu trả lời không lưu. Chưa kiểm `create_watch` có chống trùng.
4. Thư cảnh báo: claim + `notified_at` + thử lại theo lượt đã đúng (`insight/services/mail.py:191-259`); khe hở: SMTP xong mà commit lỗi thì gửi lại.
5. Gỡ thành viên, nhận mời, tạo nhà: hôm nay một giao dịch, nguyên tử; chỉ thành vấn đề sau khi tách service.

## Bất đồng bộ
Không có broker nào. Mọi thứ là poll DB: insight (`insight/worker.py:29-68`, 60-300 s), NILM (`nilm/worker.py:20-55`), SSE dashboard poll 3 s (`energy/routes/dashboard.py:76,96`, đã có `shortcut:` LISTEN/NOTIFY), agent có hàng đợi Postgres cho ingestion (`text2sql/worker.py:60-90`). Gỡ thành viên và đồng ý: đồng bộ trong một request (`members.py:137-150`). Telegram một lần không thử lại, chỉ cho phản hồi (`common/notify.py:15-40`). Không có push điện thoại.

## Gateway
Web là BFF (`copilot/server.ts:100-107`, `lib/http.ts:51-70`); Expo gọi thẳng API (`src/env.ts:10`). JWT kiểm trong FastAPI (`token.py:9-27`, issuer/JWKS tách đôi `config.py:15-22`). Chưa có: request id, `--proxy-headers`, giới hạn theo IP (khách demo giới hạn theo `X-Demo-Visitor` do máy chủ Next gửi kèm `x-demo-secret`, `auth/routes/demo.py:38-41`). Hạn mức theo người ở service (`conversations.py:14`, `copilot.py:131-149`, `demo.py:44-67`). Text2SQL timeout 120 s (`tools.py:828`), SSE energy 10 phút (`dashboard.py:21`).
