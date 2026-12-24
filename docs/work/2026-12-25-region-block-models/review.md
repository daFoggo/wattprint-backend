# Review: thay mô hình bị chặn vùng (2026-12-25, lane M)

Base: `4b1d918245ed9aaa3c6d239d944f95315d67ef92`. Snapshot R1: `15ecddeef649507ef4fbe68ba9c0272e9f4218e4`.

- **R1, Must fix 1**: `guard.py` gọi `/chat/completions` không có `max_tokens`; số dư thấp thì guard bị 402 và câu hỏi đi qua không được lọc. Đã sửa (`max_tokens: 32`), test `test_openrouter_is_asked_to_keep_and_train_on_nothing` fail trước, qua sau.
- **R1, Minor 2**: ba test giả định `OPENROUTER_FALLBACK_MODEL` không rỗng; chỉ fail giả khi máy đặt biến này rỗng. Hoãn.
- **R2, scoped**: Must fix 1 đã xử lý, ship.

# Đợt 2: dọn các hạn chế còn lại (cùng ngày, lane M)

Base: `90e81e850ad7620734b5bdb41269fdbb3eb0fc81`. Minor 2 của đợt 1 đã sửa ở đợt này.

- **R1**: không có Must fix. Snapshot: `0b43e2b2cc4a2499480c87180b2c66d6668cba12` (gói `sdlc-review-90e81e8-0b43e2b.md`).
- Đã sửa, test fail trước: (1) test cho `wappi_eval.record`; (2) log chỉ ghi `error.message`, không ghi cả body vì body từ chối kiểm duyệt có trích câu hỏi; (3) mốc giờ biên `9999-12-31` không làm hỏng truy vấn; (4) giờ nằm trong mảng cũng đổi múi.
- Ruling: (5) chưa có test gọi `local_row` qua `run_read_only` — cần PostgreSQL thật, đã kiểm bằng truy vấn trên bản đang chạy — nếu ai bỏ lời gọi này thì giờ quay về UTC mà test không báo. (6) câu trả lời rỗng không lưu chi phí vào `ai_message.usage` — giống mọi lỗi nhà cung cấp khác — chi phí chỉ còn trong log.
- **R2, scoped**: bốn mục đã xử lý, ship. Test chập chờn `test_replies_hold_no_transaction_...` nay tất định (32/32 lượt cả bộ).

# Đợt 3: kiểm Wappi theo đường của app Expo (cùng ngày, lane M)

Base: `fc215547ae3f5882a114526913c8f3d8a54c45ed`. Snapshot R1: `a5d0e58` (chỉ gồm phần gửi lại STT).

- STT báo 503 chập chờn: OpenRouter trả 402 `in_flight_budget_exhausted` khi nhiều cuộc gọi cùng giữ credit. Nay chờ 1 rồi 2 giây và gửi lại; 402 do thiếu số dư (dưới 0,50 USD) vẫn báo lỗi ngay. Chạy thật: 12/12 bản ghi gửi 6 cái một lúc, 3 lần phải gửi lại.
- **R1**: không có Must fix hay Should fix, ship. Minor (ghi log mỗi lần gửi lại) đã sửa.
- Sau R1, chỉ đổi tham số và lời nhắc (lane S): guard dùng `temperature` 0 (trước đó chặn nhầm "Chuyển sang giao diện tối giúp tôi" 4/8 lần; nay 0/80 câu thường, 32/32 câu nguy hiểm vẫn bị chặn); Wappi không còn bảo xác nhận trên thẻ khi không có thẻ.
- Chưa kiểm: micro, cuộc gọi đến và thông báo đẩy trên điện thoại thật.
