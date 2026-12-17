# Nghiên cứu: hiểu câu xác nhận bằng giọng nói

Tìm hiểu ngày 2026-12-17 bằng tìm kiếm web (chưa chạy thử). Mục đích: quyết định D4a trong `spec.md`.

## Điều các hệ thống lớn làm

| Nguồn | Điều rút ra |
|---|---|
| [OpenAI, Prompting Realtime models](https://developers.openai.com/api/docs/guides/voice-prompting) | Khuyên đặt ranh giới xác nhận trước thao tác ghi: tóm tắt việc sắp làm, với việc không đảo ngược thì xác nhận rõ số tiền, đối tượng, hệ quả. Trường định danh (mã đơn, số tài khoản) phải xác nhận giá trị cuối. Bắt đầu bằng prompt ngắn rồi đo bằng eval |
| [Cộng đồng OpenAI Realtime](https://community.openai.com/t/realtime-api-sometimes-creates-speech-before-a-tool-call-sometimes-doesnt/1153507) | Báo cáo (giai thoại, model cũ): prompt không đủ để ép hành vi; vẫn có ~15% lần model nói trước khi gọi tool. Kết luận thực dụng: cổng thực thi phải ở code |
| [Anthropic, Claude Code auto mode](https://www.anthropic.com/research/claude-code-auto-mode) | Dùng một bộ phân loại riêng xem xét từng tool call để chặn việc không khớp ý user, thay vì hỏi duyệt mọi thứ. Hỏi duyệt tất cả thì người dùng bấm đồng ý máy móc |
| [LiveKit: turn detection](https://docs.livekit.io/agents/build/turn-detection) | Dùng model phát hiện hết lượt và xử lý ngắt thích ứng, phân biệt ngắt thật với backchannel |
| [arXiv 2611.19118](https://arxiv.org/pdf/2611.19118) | Pipecat và LiveKit mặc định coi "ajá", "ok", "sí" là ngắt hoặc thậm chí chốt thoả thuận. Backchannel là nguồn xác nhận nhầm |
| [Rasa: LLM intent](https://legacy-docs-oss.rasa.com/docs/rasa/next/llms/llm-intent/) | NLU kiểu intent (affirm/deny) phải để bộ quản lý hội thoại diễn giải lại theo ngữ cảnh. Rasa cho phép lai: NLU nhanh trước, LLM khi độ tin cậy thấp |

## Kết luận

1. **Hiểu bằng LLM, thực thi bằng code.** LLM chỉ phân loại câu trả lời; cổng thực thi (tier, độ tin cậy, undo được, hết hạn) nằm ở server và client.
2. **Lai hai tầng.** Luật theo locale cho ca chắc chắn (nhanh, miễn phí). LLM phân loại nhỏ cho ca còn lại ("ừ làm đi", "thôi khỏi", "đặt hai triệu thôi").
3. **Ràng buộc đầu ra.** Bộ phân loại không có tool, không thấy lịch sử, chỉ thấy transcript và `preview` của đề xuất đang chờ. Đầu ra chỉ có bốn nhãn.
4. **Chống backchannel.** Chỉ nhận trả lời trong cửa sổ sau khi TTS dứt; tiếng "ừ/ờ" trong lúc Wappi đang nói bị bỏ qua.
5. **Không nhận lệnh phá huỷ bằng giọng** (D3), bất kể phân loại nói gì.

## Chưa xác minh

- Chưa đo độ chính xác phân loại bằng tiếng Việt giọng thật, cần bộ ca mẫu (xác nhận, từ chối, sửa, mơ hồ, nhiễu) và chạy trên Pixel 8a.
- Chưa kiểm STT của voice có nhận tham số ngôn ngữ không.
- Độ trễ của một lần gọi LLM phân loại thêm vào sau STT chưa đo; cần chọn model nhỏ nhanh.
