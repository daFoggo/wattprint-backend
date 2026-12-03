# Review M7

Base `1febf1e`; commits `bde1aa8..` đến HEAD. Ngân sách: R1 full + tối đa 2 vòng hẹp; đã dùng R1 và R2.

| Vòng | Finding | Xử lý |
|---|---|---|
| R1 | Should: route tự khai 422 làm mất dạng lỗi validation của FastAPI | sửa ở `84397fb`, test đỏ trước |
| R1 | Minor: test không ghim tập mã của route nào | sửa cùng commit |
| R2 | ship, must=0 should=0 | |

Verifier bỏ qua: đã kiểm trực tiếp bằng newman (88/88 assertion) và đo tám kịch bản lỗi (`fault-results.md`).

Kiểm: verify sạch; full suite trong container api (kết quả ghi bên dưới); `tests/contract` chạy lại sau `84397fb`.

Lệch so với thiết kế: newman chưa vào CI (`docs/debt.md`). Lưu ý khi deploy: account nay nhận `CONSENT_ENFORCED`; ở prod (bật) người chưa đồng ý email sẽ không còn nhận thư cảnh báo.

Full suite (container api): 1272 passed, 4 skipped, 24 deselected, 3 failed trong 677 s. Ba cái fail là `test_consent_env.py` (container không có `docker-compose.yml`); nay bỏ qua ở đó, chạy trên host: 3 passed. Sau sửa chỉ chạy lại `tests/contract`, không chạy lại full suite.
