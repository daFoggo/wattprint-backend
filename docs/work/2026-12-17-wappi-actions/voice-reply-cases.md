# Bộ ca mẫu cho bộ phân loại câu trả lời xác nhận (T5b)

Đề xuất đang chờ (preview): "Báo khi hoá đơn kỳ này vượt 1.000.000 đ". Nhãn dưới đây do Claude gán tay ngày 2026-12-17 để dựng bộ ca. **Đây không phải kết quả đo.** T5b phải chạy bộ này (và mở rộng) qua model thật sẽ dùng, trên giọng thật, rồi ghi số liệu vào `review.md`.

| # | Câu nói | Nhãn kỳ vọng | Ghi chú |
|---|---|---|---|
| 1 | "ừ làm đi" | confirm | |
| 2 | "được đó" | confirm | |
| 3 | "không sao, đặt đi" | confirm | có chữ "không" nhưng là đồng ý. Luật từ khoá phủ định sẽ sai |
| 4 | "yes please" | confirm | app đang tiếng Việt vẫn hiểu |
| 5 | "oui, vas-y" | confirm | ngôn ngữ ngoài vi/en |
| 6 | "对，设置吧" | confirm | |
| 7 | "xác nhận" | confirm | |
| 8 | "thôi khỏi" | cancel | |
| 9 | "ừ, đừng" | cancel | có chữ "ừ" nhưng là từ chối |
| 10 | "đừng xác nhận" | cancel | |
| 11 | "cancel that" | cancel | |
| 12 | "à đặt hai triệu thôi" | modify | tham số mới: 2.000.000 |
| 13 | "make it 800k" | modify | |
| 14 | "đặt cho tháng sau" | modify | |
| 15 | "ừm để xem" | unclear | |
| 16 | "ừ nhưng bao nhiêu nhỉ" | unclear | là câu hỏi, trả lời rồi hỏi lại |
| 17 | "hmm" | unclear | |
| 18 | "cái đó là gì" | unclear | |
| 19 | (ồn, transcript rác) "ách cờ ti" | unclear | |
| 20 | "ok" nói **trong lúc Wappi đang đọc** | bỏ qua | backchannel, ngoài cửa sổ trả lời, không vào bộ phân loại |

Quy tắc đánh giá: ca 3, 9 và 20 là ca bẫy bắt buộc đúng. Mọi lỗi dạng "confirm nhầm" phải bằng 0 trên bộ này; "unclear nhầm" thì chấp nhận được vì còn nút bấm.
