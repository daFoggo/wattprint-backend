# Review: gộp agent vào services/text2sql

Base `40fb802`. Snapshot R1: `beda26bd848ee559c37b6b4293cc97d093476dd1`.

## R1 (đầy đủ): must=0 should=2 minor=2

| # | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| 1 | Should | `TEXT2SQL_SERVICE_KEY` rỗng làm cả stack không lên | Compose bắt buộc biến; README, `.env.example`; test contract |
| 2 | Should | `aiosqlite` trong nhóm `dev`, vào mọi image | Chuyển sang nhóm `text2sql` |
| 3 | Minor | Bước xếp job index của `analytics_setup` không có test | `test_analytics_setup.py` |
| 4 | Minor | Chú thích biến trong `.env.example` khó đọc | Mỗi biến một chú thích |
| 5 | Reviewer không chấm | Câu hỏi đang chờ không gắn với nhà trong claim (có từ agent) | Chủ câu hỏi là `home:<id>` của claim; test |
| 6 | Reviewer không chấm | Khôi phục câu hỏi đang chờ làm mất `masked_values` (có từ agent) | Giữ lại; test |

Sau khi sửa: text2sql 313 passed, 18 skipped; contract + copilot + export 179 passed; stack healthy; bảng đối chiếu khớp.

## R2 (chỉ phần sửa, `71cbc98`): ship, must=0 should=0 minor=0

Hệ quả: câu hỏi lại đang chờ được lưu qua claim trước bản sửa không chạy tiếp được nữa; tự hết theo TTL.
