# Kết quả review

- Base: fastapi `5b47d29952f778e9c847bfa29823dcdbb59cf777`, nextjs `ed21c8f9d8b843ee81ecd795e47fb55f93c72ae4`.
- Snapshot R1: fastapi `e4306bedd24de88fdc92afc4005f0e6bb86e9e13`, nextjs `4a7d60fa8735f4c0a3b1ea87d4457e643a379bed`.

## R1, full, Opus

must=0, should=1, minor=2. Verdict: fix 1.

| Mức | Phát hiện | Xử lý |
|---|---|---|
| Should | R4 không phải lỗi. Không form nào gửi trường nhà và tùy chọn thư trong một lần lưu. | Bỏ nhánh, test, chuỗi và câu trong tài liệu. |
| Minor | `sender.py` đọc cứng `rec["detail"]`. | Đổi sang `rec.get("detail")`. |
| Minor | Test gia nhập dùng 503 cho `energy_timeout`, backend gửi 504. | Sửa test. |

## R2, scoped

must=0, should=0, minor=0. Verdict: ship.

Gói R2 bị đảo chiều do lệnh đóng gói nhận nhầm tham số. Reviewer đã diff cây làm việc với snapshot R1 nên phạm vi vẫn đúng.

## Verifier trên app thật

Verdict: pass.

| Mục | Kết quả |
|---|---|
| R1, R3, R5, R6, R7, R8, R9, R10 | PASS |
| Task 1 đến Task 4 | PASS |

R1 và R6 được kiểm trong container tạm mang code mới. Sau đó `account` và `notification` đã được build lại. Hai container đều healthy và chứa code mới.

## Lệnh kiểm trên cây cuối

| Lệnh | Kết quả |
|---|---|
| `uv run pytest -q`, bỏ hai module heating, `PYTHONUTF8=1`, TimescaleDB và RabbitMQ tạm | 1358 pass, 2 fail, 21 skip, 424 giây |
| `ruff check`, `ruff format --check`, `check_boundaries.py`, `check_ownership.py` | sạch |
| `pnpm check` | 17 trên 17 task, dashboard 413 test |
| `diff` skills và `cmp` routing | sạch |

Hai test fail không đến từ thay đổi này. `test_external_addresses_live_only_in_config_and_the_gateway` so đường dẫn bằng `/` nên fail trên Windows. `test_model_and_migration_indexes_agree` pass khi chạy riêng file và fail khi chạy cả bộ. Thay đổi này không sửa model hay migration.

Test text2sql không chạy vì thay đổi không đụng tới service đó.
