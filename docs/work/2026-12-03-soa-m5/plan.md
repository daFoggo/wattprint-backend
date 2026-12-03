# M5 plan (build inline, một commit mỗi bước, test file bị chạm; đủ bộ test ở bước 14)

| # | Việc | File chính | Test chứng minh | Standards |
|---|---|---|---|---|
| 1 | R1 bản đồ sở hữu, baseline 0 | check_ownership.py, ownership_baseline.json, test_check_ownership.py | ca mới; script ra 0/0/0 | data |
| 2 | R3 đường dọn thay cascade | energy erase, account services/account.py | test_home_erase, test_deletion_saga | data |
| 3 | R6 outbound ghép ba nguồn | routes/internal.py (core, copilot), account routes/user.py, services/clients.py | test_consent, contract test merge | auth |
| 4 | R2 revision bỏ 5 FK | alembic/versions/updates/, tests/db/test_cross_fk.py | test pg_constraint; `-m migrations` | migrations |
| 5 | R4+R5 cây alembic account | services/account/alembic* | test_schema_parity | migrations |
| 6 | R4+R5 cây alembic copilot | services/copilot/alembic* | test_schema_parity (vector, index, tsv) | migrations, copilot |
| 7 | R9 test account DB riêng | conftest account, core, contract | account tests, contract xanh | tests |
| 8 | R9 test copilot DB riêng | conftest copilot | copilot tests xanh | tests |
| 9 | R10 seed, eval hai kết nối | seed_demo_homes.py, seed_demo_plans.py, eval_wappi.py, wappi_eval.py | test nhỏ trên DB test | data |
| 10 | R7 split_db.py | scripts/split_db.py, test_split_db.py | số dòng khớp, từ chối đích bẩn, --check không ghi | data |
| 11 | R8a compose account-db, copilot-db | docker-compose.yml, .env.example | compose test; up 2 DB | |
| 12 | R8b cắt | compose env, Dockerfile, README | dump DB trước; alembic DB mới; stop; split_db --check/--apply; up; health, newman | auth, copilot |
| 13 | R11 health worker | insight, nilm, replay | test heartbeat; compose ps healthy | data |
| 14 | R12 docs, debt, full test, R1 + scoped | design.md, target.md, AGENTS.md, rules, debt.md | full suite, newman | migrations |

Thứ tự cứng: 2,3 trước 7; 4,9 trước 12; 5,6 trước 10. Bước chạm stack chạy: 4, 11, 12, 13.
Rủi ro lớn nhất: bước 12.
