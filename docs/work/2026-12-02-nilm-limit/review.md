# ID-limit: review (khung, chưa review)

Dành cho reviewer ở bước X7 của [plan](plan.md). Chưa có phát hiện nào. Phạm vi: bản thiết kế trên hộ phát triển, chưa khóa. Đọc [REVIEW.md](../../../REVIEW.md) trước.

## Gói review

| Mục | Đường dẫn |
|---|---|
| Spec, plan | `spec.md`, `plan.md` |
| Mã | `scripts/nilm_limit.py`, `scripts/nilm_limit_audit.py` (không đổi `scripts/nilm_e0.py`, chỉ import) |
| Test | `tests/test_nilm_limit.py` (dữ liệu tổng hợp, chạy trong container api) |
| Kết quả | `x1_audit.json`, `x2_events.json`, `x3_detect.json`, `x4_ident.json`, `dev-results.json`, `dev-report.md` |
| Quyết định | `design-log.md` (mục 2–12 đã áp dụng, P1–P4 chưa), `lock.json.draft` (chưa ký) |
| Kiểm | `uv run ruff check app tests alembic scripts`; `uv run ruff format --check app tests alembic scripts`; `uv run python scripts/check_boundaries.py`; `docker compose exec -T api pytest -q tests/test_nilm_limit.py tests/test_nilm_e0.py` |

## Điều cần soi

| # | Câu hỏi | Chỗ nhìn |
|---|---|---|
| 1 | Có đường nào mở hộ khóa không? Hằng `DEV_HOMES` kiểm trước khi dựng đường dẫn; không có `LOCKED_HOMES`; `--split` chỉ nhận `dev` | `open_dev`, `load_cache`, `main`; `test_locked_homes_raise_before_any_path_is_built` |
| 2 | Đối chứng dịch có thật sự cắt liên kết với tổng không (xoay sự kiện qua các giây hợp lệ, cố định cạnh dò)? | `shift_times`, `match_index`; test chu kỳ gồm cả ca dịch bằng bội của chu kỳ |
| 3 | Sửa lỗi ổ (lấp lỗ, sự kiện không xác định, khe 15 s, cầu nối) có bơm tín hiệu vào đối chứng không, tức có làm R^dịch thấp giả? | `repair_dropouts`, `near_valid`, `slot_mean`; V0 trước và sau sửa ở design-log mục 3–6 |
| 4 | M3: nhãn "khác" gồm cạnh lên không khớp ổ X, kể cả cạnh của chính X mà bộ dò khớp nhầm; leave-one-day-out có rò rỉ giữa ngày không | `ident_home`, `lodo_scores`, `knn_scores` |
| 5 | Đặc trưng 15 Hz lấy từ cạnh dò, lệch một mẫu có làm lệch vọt lố không | `transient_features`, `fifteen_hz_day` |
| 6 | Chọn cấu hình ràng buộc V0 và lưới 12 cấu hình có dùng thông tin ngoài hộ phát triển không | `select_configs`, `config_table` |
| 7 | Bootstrap theo hộ, seed 0, 10.000 lần, Holm cho C1–C3; cổng C4 loại cặp thiếu <5 sự kiện mỗi nhóm | `boot_ci`, `holm`, `iso_gap`, `gate` |
| 8 | Số trong `dev-report.md` khớp `dev-results.json` | Phần đầu viết tay, bảng sinh tự động sau dấu `<!-- tables -->` |

## Phát hiện

| # | Mức | Phát hiện | Sửa |
|---|---|---|---|
| | | | |

## Phán quyết

Chưa có.
