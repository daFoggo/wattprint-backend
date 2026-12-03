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
