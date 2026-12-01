# Plan

Approval: delegated. Một script `scripts/nilm_e0.py` và `tests/test_nilm_e0.py` (như `tests/test_nilm_fired.py`). Test chỉ dùng mảng tổng hợp, không đọc parquet (container api không có pyarrow). Kết quả: `docs/work/2026-12-02-nilm-e0/{results.json,report.md}`. Cache npz theo hộ ở `dataset/external/enertalk/e0_cache/` (gitignored).

| # | Việc | Kiểm chứng | Standards |
|---|---|---|---|
| 1 | `DEV_HOMES`, `open_home()` (khóa hộ, kiểm prefix member), `read_day()` (zip → `pd.read_parquet(BytesIO)`, kiểm cột), `align_day()` (lưới giây, giây hợp lệ, mảng 15 Hz/1 Hz/15 s), `clock_lag()` | Pytest: hộ 0, 1, 5, 21 → `PermissionError`; member sai prefix lỗi; giây thiếu mẫu không hợp lệ; tìm lại trễ cài sẵn 3 s | data.md, tests.md |
| 2 | `--check`: cột, Q, ngày hợp lệ, trễ, danh sách cặp theo tên file, số lượt thật ≥15 W → `data_check`. Chưa chạy bộ dò | In N cặp và số ngày hợp lệ theo hộ; N ≠ 11 hoặc thiếu Q: dừng và ghi theo spec trước bước 3 | data.md, REVIEW.md |
| 3 | `gt_runs()` (15 W, gộp OFF <120 s, bỏ <30 s), `detect()` kiểu Hart với `dp_min`, `settle`, `tol`, P hoặc P+Q | Pytest: sóng vuông 100 W/40 var trên nền 500 W → đúng 1 lượt, biên độ ±5%, cả 4 nhánh; hai tải chồng → 2 lượt; P+Q tách hai tải cùng P khác Q, P thì không; `gt_runs` gộp khe 60 s, bỏ lượt 20 s | tests.md |
| 4 | `attribute()`, `coverage()`, `link_precision()`, `shift_control()`, `decide()` (cấu hình chung theo nhánh, cổng E0, cổng Q, tỷ lệ khi N ≠ 11) | Pytest: lượt khổng lồ cả ngày không gán; phủ = 1 khi trùng khít; precision@recall0,5 khớp tính tay trên 6 lượt; `decide()` 7 / 5–6 / ≤4 → ba hành động; N=9 → ngưỡng 6 và 3 | tests.md |
| 5 | Chạy đầy đủ → results.json (12 cấu hình × 4 nhánh × N cặp, đối chứng, cấu hình chọn, quyết định); report.md: bảng theo cặp, `pq_1hz` so 3 nhánh, kết luận một dòng. Không sửa ngưỡng sau khi xem kết quả | `allow_nan=False`; số trong report lấy từ JSON; ngưỡng trùng spec từng ký tự | REVIEW.md, data.md |

## Chạy

| Việc | Lệnh (gốc repo) |
|---|---|
| Kiểm tra dữ liệu | `uv run --with pyarrow python -m scripts.nilm_e0 dataset/external/enertalk/zips docs/work/2026-12-02-nilm-e0/results.json --check` |
| Chạy đầy đủ | như trên, bỏ `--check` |
| Test | `docker compose exec -T api pytest -q tests/test_nilm_e0.py` |
| Verify | `uv run ruff check`, `uv run ruff format --check` trên 2 file, `uv run python scripts/check_boundaries.py` |

Ước tính: `--check` 10–20 phút; chạy đầy đủ 40–90 phút, RAM <4 GB. Không cần GPU, torch, scikit-learn.

## Giả định

| Giả định | Nếu sai |
|---|---|
| Cột `timestamp`/`active_power`/`reactive_power` | Bước 2 dừng; sửa `read_day` |
| Thư mục ngày theo KST | Bước 2 báo lệch; cắt ngày theo dấu thời gian |
| Ổ có ≥1 mẫu mỗi giây | Rule giây hợp lệ loại quá nhiều ngày; sửa rule trước bước 3 và ghi lại |
