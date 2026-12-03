# CI đỏ: tests/contract/test_copilot_scope.py (lane M, bug) + dọn cấu hình sdlc (lane S)

- Mục tiêu: 3 test contract xanh cả khi không có `.env` (như CI run 47040769371).
- Yêu cầu: không sửa test cho khớp nếu code sai; test không phụ thuộc biến môi trường TEXT2SQL_CONNECTION_ID.
- Cấu hình: nợ backend chuyển về `docs/debt.md` (giữ nguyên nội dung); `riskyPaths` phủ đúng auth sau khi tách service.
- Areas of concern: core `app.config.settings` và copilot `settings` là hai object từ M4.
