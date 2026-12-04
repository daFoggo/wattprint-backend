# Đợt 0: dọn và đối chiếu debt (2026-12-03)

Làn M. Base: fastapi `9982a67`, nextjs `4410d19`, agent `4a44817`.

## Kiểm chứng
- Full test backend: 1270 passed, 7 skipped, 24 deselected (11 phút 24 giây).
- ruff check, format check, check_boundaries, check_ownership: đạt.
- `pnpm check` (nextjs): 17/17.
- Agent chỉ đổi `docs/debt.md`, không chạy verify. Không chạy `next build`.

## Review
R1 (full): ship, must=0, should=0, minor=3. Đã sửa cả ba: xóa `stack-icons.tsx`, sửa đường dẫn `_quota` trong debt web, cập nhật số test trong `AGENTS.md`. Không có R2.

## Chờ chủ repo duyệt trước khi xóa
Volume Docker, `backups/`, bảng và database cũ, stash, nhánh `feat/smarthome-ui-demo` (expo), tệp ngoài git, `docs/work/` ngoài hồ sơ SOA và final readiness, `docs/superpowers/` của expo (đang được tham chiếu), `simulation/` của agent (đang nằm trong compose).

## Chưa kiểm
Một số mục debt về mô hình dự báo cần chạy backtest mới xác nhận được, nên giữ nguyên. Chưa rà dependency npm, Python thừa.

# Đợt 1-4 và rà soát cuối (2026-12-04)

Làn M. Base: fastapi `5270e87`, agent `4a44817`, nextjs `4410d19`.

## Kiểm chứng
- Full test fastapi: 1276 passed, 7 skipped, 26 deselected (11 phút 1 giây), sau khi sửa xong mã. `-m migrations` của notification: 2 passed (vòng downgrade/upgrade và role chạy).
- ruff check, format check, check_boundaries, check_ownership: đạt.
- Agent `scripts/verify.sh`: 401 test, conventions 393 file, 82 test `test:charts`. `alembic check` đạt trên database tạm sau hai revision mới.
- Nextjs `pnpm check`: 17/17.
- Trình duyệt (dev server dashboard, built-in browser): trang đăng nhập, danh sách nhà demo, tạo khách và vào nhà REFIT House 2 qua Envoy, các trang thiết bị, cảnh báo, cài đặt; hộp đồng ý của Wappi hiện (không bấm Đồng ý: đó là chấp nhận điều khoản). Log account, copilot, notification, envoy: không có 4xx/5xx lạ, không `permission denied`. Dựng lại account, copilot, notification với role `*_app`, psql xác nhận role không tạo được bảng.
- Khôi phục bản dump energy vào database trống theo `docs/system/deploy.md`: 8,9 triệu dòng `tb_reading` trở lại.
- Dựng lại agent (`up --build backend ingestion-worker`) bắt được một lỗi của R1 sửa sai (`ALLOW_INSECURE_DEV: ""` không phải bool); đổi thành `"0"`. Đồng bộ lại metadata: 12/12 view và 63/114 cột có mô tả.

## Review
- R1 (full, Opus): fastapi ship, minor=4; agent+nextjs must=3, should=1, minor=3. Đã sửa hết.
- R2 (scoped): agent+nextjs must=1 (khóa dịch trùng `deleting`), minor=2; fastapi must=2 (test có thể chạy alembic vào database thật qua `*_MIGRATE_DATABASE_URL`; khôi phục TimescaleDB thiếu pre/post restore), minor=3. Đã sửa hết.
- R3 (scoped, fastapi): ship, 0 finding.
- Nextjs/agent R2 fix (đổi tên khóa, chuyển lớp test, README) chỉ kiểm bằng test và verify, không có R3 riêng.

## Nợ đã trả
Tách role migrate/runtime cho ba database riêng; `deploy/backup.sh` và khôi phục; `approve` cho alembic của service; vòng downgrade/upgrade notification; test đồng thời join và xóa; cờ chập chờn của retention (nguyên nhân: job refresh của Timescale tranh cùng cửa sổ, nay thử lại ở `aggregates._refresh`); bỏ xác thực dư ở authz không đúng (hai truy vấn đã được đọc); bảng `text2sql_query_datasets` xóa; mô tả 12 view; token claim dùng chung hai repo; mọi mục debt đã trả được xóa khỏi `docs/debt.md`.
Giữ lại như giới hạn có điều kiện: bản cũ của bảng trong `db` (sau 2026-12-10, cần chủ repo duyệt), mốc 6 giờ cho người xem theo ngày, newman trong CI, `shortcut:` về quy mô, dự báo House 2 và NILM.
