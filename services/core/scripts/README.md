# scripts/

Trong container `api` (PYTHONPATH=/code/services/core) (`docker compose exec -T api python -m scripts.<tên>`) hoặc trên máy: `cd services/core && uv run python -m scripts.<tên>` khi script cần `.env`.

| Script | Việc làm |
|---|---|
| `seed_demo_homes.py` | Tạo nhà demo trong `demo_homes.toml`: tài khoản Keycloak, công tơ, mô hình NILM, lịch sử số đo, thời tiết |
| `demo_homes.toml` | Cấu hình các nhà demo (số ngày lịch sử, mô hình dùng chung, tên thiết bị) |
| `replay_refit.py` | Phát lại CSV thành số đo "thật": lấp khoảng trống rồi ghi thêm mỗi 5 giây (`--once` chỉ lấp khoảng trống) |
| `refit.py` | Thư viện chung: ánh xạ thời gian REFIT sang giờ Việt Nam |
| `import_refit_weather.py` | Lưu thời tiết theo giờ (ERA5 qua Open-Meteo, không cần khóa) cho nhà demo |
| `backfill_nilm.py` | Sinh ước tính thiết bị cho các ngày còn thiếu của nhà demo (cần PyTorch) |
| `scenario.py`, `scenarios.py` | Bật, tắt, liệt kê và định nghĩa kịch bản tải mô phỏng (`heater`, `forgotten_load`, `base_up`, `away`, `echo_run`, `cold_spell`) |
| `seed_alerts_demo.py` | Cảnh báo **mô phỏng** (khóa `sim:`, chạy lại không nhân đôi, `--purge`) cho một nhà |
| `demo_dlq.py` | Đẩy thông điệp hỏng vào hàng đợi thật, xem nó qua 6 lần giao vào `<queue>.dlq`, rồi phát lại (`--cleanup` dọn) |
| `seed_demo_plans.py` | Tạo kế hoạch tiết kiệm quá khứ cho chủ nhà demo |
| `plegma_to_refit.py`, `enertalk_to_refit.py` | Đổi dữ liệu Plegma và ENERTALK sang CSV kiểu REFIT |
| `unpack_dataset.py` | Giải nén dữ liệu và mô hình NILM đã đóng gói |
| `preprocess_dataset.py`, `prepare_training_data.py` | Tiền xử lý REFIT và tạo cửa sổ huấn luyện NILM |
| `eval_nilm.py` | Chấm điểm đầu ra NILM với các ổ cắm đo riêng của REFIT; ghi `docs/eval/nilm/eval.md` |
| `eval_wappi.py`, `wappi_eval.py`, `wappi_judges.py`, `wappi_scenarios.py` | Đánh giá Wappi: số liệu có khớp service, kiểm tra không cần mô hình, các judge, kịch bản (xem `docs/eval/wappi/eval.md`) |
| `wappi_speak.py` | Lint câu trả lời cho việc đọc to (tối đa 25 từ, 4 số mỗi câu). Giọng nói đang tạm dừng |
| `backtest_expect.py` | So mô hình kỳ vọng với hồ sơ theo thứ trong tuần |
| `check_boundaries.py` | Báo lỗi khi mô-đun import nội bộ mô-đun khác thay vì `api.py` |
| `check_ownership.py` | Đếm những chỗ còn vượt ranh giới service, so với `ownership_baseline.json` (`--write-baseline` ghi lại mốc) |
| `export_openapi.py` | Ghi OpenAPI của từng service vào `docs/course/soa/api/openapi-<service>.json` |
| `replay_dlq.py` | Đưa mọi thông điệp của `<queue>.dlq` về exchange sự kiện với routing key gốc (`python -m scripts.replay_dlq <queue>`) |
| `service_db.py` | Thư viện chung: phiên làm việc trên database của service khác, cho script chạm nhiều database |
| `apply_retention.py` | Áp thời hạn lưu theo bậc cho hypertable (`--apply` mới xóa; mặc định chỉ xem) |
| `print_permission_matrix.py` | Chạy ma trận quyền và các ca role cơ sở dữ liệu, in ra Markdown |
| `privacy_risk_by_granularity.py` | Đo công tơ tổng một mình lộ bao nhiêu thói quen ở từng độ phân giải (file REFIT, không cần cơ sở dữ liệu) |
| `nilm_*.py` | Thí nghiệm nghiên cứu NILM, mỗi file một thí nghiệm (docstring đầu file ghi mục tiêu). App không import chúng. Kết quả nằm ở `docs/work/` |
