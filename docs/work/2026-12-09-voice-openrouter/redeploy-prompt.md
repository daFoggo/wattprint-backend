# Prompt redeploy server (bản voice OpenRouter, 2026-12-09)

Dán nguyên khối dưới đây cho agent trên server (thư mục `wattprint-fastapi`). Chạy sau khi đã push `main` của backend. Push web (Vercel tự build) sau khi bước 6 đạt.

```text
Nhiệm vụ: cập nhật server WattPrint lên commit mới nhất của main. Làm đúng thứ tự, dừng và báo nếu một bước lỗi. Không in giá trị bí mật. Không chạy lệnh phá dữ liệu (down -v, rm volume).

Thay đổi của bản này (đã xác nhận từ git, không cần làm thêm gì ngoài các bước dưới):
- Chỉ đổi mã service `copilot` (giọng nói: STT/TTS qua OpenRouter, route mới POST /copilot/voice/speak, consent `wappi` dùng chung cho chat và giọng).
- Không có migration alembic mới. Không có biến môi trường bắt buộc mới: giọng dùng OPENROUTER_API_KEY sẵn có. Mặc định mô hình nằm trong settings.py (microsoft/mai-transcribe-2.5, microsoft/mai-voice-2.1-flash).
- CONSENT_VERSION giữ 2026-12-02, nên người dùng không bị hỏi lại đồng ý.
- Envoy và Keycloak không đổi, không cần tạo lại.

Các bước:
1. Ghi lại `git rev-parse HEAD`, `git status --short` (phải sạch) và `docker compose ps`.
2. Sao lưu: `bash deploy/backup.sh`. Kiểm cả sáu `backups/<giờ>/*.dump` khác rỗng và không còn thư mục `.partial`.
3. `git pull --ff-only`. Nếu bị từ chối vì main đã bị viết lại: `git cherry origin/main HEAD` không có dòng `+` thì `git reset --keep origin/main`, ngược lại dừng và báo.
4. Kiểm .env có OPENROUTER_API_KEY không rỗng (chỉ in "set" hoặc "empty"). Rỗng thì dừng và báo, vì chat và giọng đều trả 503.
5. `docker compose config -q && docker compose up -d --build copilot`, rồi `docker compose ps` (copilot phải healthy).
6. Kiểm qua miền api:
   - GET https://api-wattprint.ript.vn/api/v1/health trả 200.
   - POST https://api-wattprint.ript.vn/api/v1/copilot/voice/speak không token trả 401 (route tồn tại, bị chặn đúng).
   - /docs, /redoc, /openapi.json trả 404.
   - `docker compose logs --tail=50 copilot` không có traceback.
7. Báo lại: commit trước và sau, kết quả từng bước 2, 4, 5, 6, và bước nào chưa kiểm được.

Quay lại nếu bước 5 hoặc 6 lỗi: `git checkout --detach <commit cũ>` rồi `docker compose up -d --build copilot`. Không cần khôi phục database (không có migration).
```

Sau khi server xong, kiểm tay một lần trên web thật: bật Wappi bằng một tài khoản đã đồng ý, mở chế độ giọng, nói một câu, nghe trả lời (cần micro).
