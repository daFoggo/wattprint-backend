# Review: kiến trúc đích SOA
Lane L. Ngân sách: R1 full (opus) + tối đa 2 vòng scoped. Base: 7b8ae72^. Snapshot R1: 5889b2c3bb591a73ecb609cc37c890632ed3f4eb

## R1 (opus), verdict: fix 1-5
| # | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| 1 | Must | Read model lộ số liệu theo giờ cho thành viên chỉ được xem theo ngày (độ chi tiết gắn phiên, không gắn nhà) | Claim có chữ ký mang `home_id` + `detail`; view `security_barrier` trong `analytics` chặn view giờ; bỏ dòng "chưa kiểm" đã có đáp án |
| 2 | Must | Bỏ `copilot_ro`/`tb_scope_token` khỏi energy-db làm hỏng theo dõi tùy chỉnh (`watches.py:96-130`) | Hai thứ ở lại energy-db làm view nội bộ của insight; text2sql thôi trỏ vào |
| 3 | Must | Hai quy tắc hoàn tác của saga mâu thuẫn (thành viên không phải chủ nhà: dò thấy nhà còn → hoàn tác dù energy đã xóa) | Bỏ phép dò; chỉ hoàn tác khi 4xx rõ ràng; 503/504 thử lại |
| 4 | Should | B3b trong B nhưng "sau D"; M2 ghi đạt ở B; chặng giữa B4 và B3b không nói | Tách thành D2; M2 chỉ đủ sau D2; nêu đường tạm (token qua energy, chưa được nói "không chạm DB") |
| 5 | Should | Bảng lời gọi đặt `query_data` sai chỗ, thiếu chặng copilot → text2sql | Thêm dòng copilot → text2sql, bỏ 125 s khỏi dòng energy |
| 6 | Minor | Data mart `ai` chưa có chủ | Ở lại energy (xóa theo `erase`), `analytics` thay vai trò cho agent |
| 7 | Minor | Số route 57 vs ~58; tổng cỡ chưa tính D2 | Ghi 57-58 (đếm lại ở A); 30-35 người-ngày, chưa tính từng mốc |
| - | Ngoài phạm vi | Commit ed792a8 làm 4 tệp báo cáo/slide về 0 byte | Lỗi của mình (agent đã dừng cắt tệp, `git add -A` ghi lại): đã khôi phục từ `ed792a8^`, 4 tệp đủ kích thước. Đây là bản cũ, không cập nhật |

## R2 (sonnet, scoped), verdict: fix 1, 2
Snapshot R2: aaf07c052fc340e25752e9bffa471418674c6440
| # | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| 1 | Should | Dòng mốc C còn "energy lỗi → COMPENSATED" | 4xx → COMPENSATED; energy tắt → 202 và chờ |
| 2 | Should | Đoạn điểm dừng bỏ sót D2 cho M2 | Ghi M2 cần B và D2; D1 song song với C |
| 3 | Minor | Hàng energy thiếu ai, copilot_ro, tb_scope_token | Thêm |
| 4 | Minor | Đường tạm query_data/scope không có trong bảng lời gọi | Thêm, ghi "chỉ đến D2" |
| - | Ghi chú | design.md còn mô tả cũ | Đánh dấu thay thế rõ hơn |

Ruling: không có phát hiện nào bị bác.

## R3 (sonnet, scoped), verdict: ship
Snapshot R3: 903cae4f6a2b54a51b9c6a091eceb40056a10de7
Cả 4 điểm của R2 đã sửa, không có mâu thuẫn mới. Reviewer không đọc các dòng dài 38, 40, 98, 102, 128, 131 (đã được R1/R2 đọc).

Ngân sách dùng: R1 (opus) + R2 + R3 (sonnet) = 3/3. Không còn phát hiện mở. Minor đã sửa cùng vòng. Không có nợ mới.
