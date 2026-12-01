# Kế hoạch triển khai Sense v2 (Cluster-First NILM)

1. Xây `scripts/nilm_sense.py` và test TDD `tests/test_nilm_sense.py` cho:
   - `always_on()` (rolling 5th-percentile, giữ NaN, không vượt công tơ).
   - `extract_events()` hai thang đo chịu cạnh chia 2-bin, không băng qua gap.
   - `cluster_events()` (DBSCAN không nhãn + đặc trưng cấp cụm gồm `burst_fraction`, `night_fraction`, `power_iqr_ratio`, `runs_per_day`).
   - `match_cluster()` đối xứng, `allocate()` cân công suất qua `windows.balance()`, và `train_fleet()` guard khi không có cụm validation.
   - Standards: `.claude/rules/data.md`, `.claude/rules/tests.md`.
2. Chạy benchmark thực nghiệm trên 20 hộ REFIT (14 FIT / 3 VALIDATE / 3 TEST ngoài fit/calibration v2: H8, H19, H21), so sánh trực tiếp `sense_v2` với `fallback` House 2 và đối chiếu số đo lịch sử của `v1` cho Kettle (mask có thể khác). Lưu `results.json` và viết `report.md` (lệnh chạy, phiên bản, đặc trưng quan trọng, bảng từng hộ, chẩn đoán lỗi, verdict). Standards: `.claude/rules/data.md`.
3. Chạy SDLC Review độc lập (R1 đầy đủ từ snapshot base `4edcf0de93eafda5bf263e837dd3a0f7ffc42593`, R2 scoped nếu cần), chạy full verify (`ruff`, `format`, `check_boundaries.py`, `pytest`), và lưu `review.md`. Standards: `REVIEW.md`, `.claude/rules/tests.md`.
