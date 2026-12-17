# Wappi thao tác trong app: spec

Trạng thái: **đã chốt thiết kế, chưa triển khai** (chủ project yêu cầu dừng ở plan, 2026-12-17).
Nguồn: `research.md` (báo cáo audit và kiến trúc của worker Opus, có `file:line`). Spec này ghi các quyết định đã chốt. Chi tiết kỹ thuật nằm ở `research.md`, mục được trỏ tới bên dưới.

## Mục tiêu

Wappi không chỉ trả lời mà còn giúp user làm việc trong app: đặt và huỷ cảnh báo, chỉnh thông báo, đổi giao diện, lập kế hoạch tiết kiệm, mở đúng màn hình. Mỗi hành động có kết quả nhìn thấy được và có đường dẫn tới nơi xem kết quả.

## Quyết định đã chốt

| # | Quyết định | Lý do |
|---|---|---|
| D1 | Cơ chế: Propose → Confirm → Execute → Verify. LLM chỉ đề xuất, server thực thi sau khi user xác nhận | Phòng injection bằng tách quyền, không bằng prompt (`research.md` 3.3) |
| D2 | **Xác nhận được bằng cả nút bấm và giọng nói, ngay từ Phase 1** (chủ project chốt) | Voice mode là bề mặt chính của Wappi trên Expo |
| D3 | Voice chỉ xác nhận bằng lời cho hành động **hoàn tác được**. Huỷ watch, dừng plan, feedback alert, hành động không undo: **bắt buộc bấm** | Một câu nghe nhầm không được gây mất dữ liệu |
| D4b | **Thay thế D4 và D4a (chủ project góp ý: không cứng theo một locale).** Bộ phân loại LLM là đường chính và **không phụ thuộc ngôn ngữ**: nhận transcript ở bất kỳ ngôn ngữ nào, ngôn ngữ app chỉ là gợi ý trong prompt. **Bỏ danh sách từ khoá trong i18n.** Chỉ giữ các chốt không phải ngôn ngữ: cửa sổ trả lời sau khi TTS dứt, bỏ backchannel trong lúc Wappi nói, transcript rỗng hoặc rác → `unclear` không gọi LLM, ngưỡng độ tin cậy, chỉ `confirm` cho hành động undo được (D3), nút bấm luôn dùng được. Đổi lại tốn một lần gọi LLM mỗi câu trả lời (tính vào `_voice_quota`, thêm độ trễ). Chấp nhận. Bộ ca kiểm: `voice-reply-cases.md`, trong đó ca "không sao, đặt đi" và "ừ, đừng" là ca bẫy bắt buộc đúng | Luật từ khoá sai ở cả hai chiều và không mở rộng được sang ngôn ngữ khác |
| D4a (bị D4b thay) | **Hiểu câu trả lời xác nhận theo hai tầng.** Tầng 1 (nhanh, không tốn tiền): luật theo locale ở D4 bên dưới, bắt các câu chắc chắn ("xác nhận", "huỷ"). Tầng 2 (khi tầng 1 không khớp): một lệnh phân loại LLM nhỏ qua endpoint copilot riêng, đầu vào chỉ gồm transcript và `preview` của đúng một đề xuất đang chờ, đầu ra bị ép về `{confirm, cancel, modify, unclear}` kèm độ tin cậy (structured output, không có tool nào). Hiểu được "ừ làm đi", "thôi khỏi", "đúng rồi đó", "à đặt hai triệu thôi". **LLM không bao giờ tự thực thi**: kết quả `confirm` chỉ đổi thành lời gọi `POST …/confirm` do client gửi, và chỉ khi đủ điều kiện ở D3 và độ tin cậy ≥ ngưỡng. `modify` mở một lượt chat mới (đề xuất mới thay đề xuất cũ). `unclear` nhắc lại một lần rồi trả về nút bấm. Chỉ nhận trong cửa sổ ngắn ngay sau khi TTS đọc xong đề xuất, và bỏ qua tiếng "ừ/ờ/ok" xuất hiện **trong lúc Wappi đang nói** (backchannel, không phải câu trả lời) | Hệ thống lớn đều tách "hiểu" khỏi "thực thi": OpenAI khuyên xác nhận trước thao tác ghi nhưng thừa nhận prompt không đủ chắc, nên cổng thực thi phải nằm trong code; LiveKit và Pipecat bị nhầm backchannel thành xác nhận trong nghiên cứu đo ngoài (xem `research-voice-confirm.md`) |
| D4 (bị D4b thay) | Tầng 1: câu xác nhận khớp ở client, **theo ngôn ngữ đang chọn của app**. Từ khoá nằm trong file i18n (`confirmWords`, `cancelWords`, `negationWords`) của từng locale, không hard-code trong logic. Khớp khi **cả câu** (sau chuẩn hoá: lowercase, bỏ dấu câu, bỏ dấu thanh khi so) là một từ xác nhận của locale đó; câu chứa từ phủ định của locale hoặc dài hơn 3 từ không tính. Câu TTS dẫn ("Nói Xác nhận hoặc Huỷ") lấy từ chính file i18n đó, nên từ được nhắc luôn trùng từ được nhận. Thêm ngôn ngữ = thêm một khối i18n. Không gọi LLM | Không mơ hồ, không tốn vòng LLM, không nhận nhầm "yes" của người đang dùng tiếng Việt (`research.md` 3.6) |
| D5 | Đề xuất lưu trong `Message.reply.actions[]` (JSONB có sẵn). Không thêm bảng ở Phase 1 | Không migration; lịch sử và erase tự đúng |
| D6 | Confirm là `POST /copilot/actions/{id}/confirm`, không gọi LLM, idempotency key `action:{id}`, đề xuất hết hạn sau 10 phút | Tap kép hay retry mạng chỉ chạy một lần |
| D7 | Tối đa 1 đề xuất ghi mỗi câu trả lời | UI và voice chỉ đọc lại một việc |
| D8 | Client khai `capabilities: ["actions_v1"]`. **Client cũ không có capability thì không được thấy tool ghi** (lọc khỏi spec), Wappi trả lời kèm link tới trang tương ứng | Đổi so với `research.md` (đề xuất giữ hành vi cũ một bản): ghi không xác nhận là hành vi sai, và cả hai app do ta phát hành nên không cần cầu nối |
| D9 | Link sâu dùng khoá ngữ nghĩa `{key, params}` với allowlist mỗi client, không dùng URL web | Một contract cho hai nền tảng (`research.md` 3.5) |
| D10 | Theme và ngôn ngữ là lệnh phía client (`ui_command`), có Hoàn tác bằng snackbar. Web đổi ngôn ngữ phải chờ `done` rồi hỏi, vì reload cắt luồng SSE | `locale-switch.tsx:15-31` |
| D11 | Voice không bao giờ tự chuyển trang | Chuyển trang thoát voice mode |
| D12 | Chặn đề xuất trùng ở bước propose (so `metric/op/threshold/device` với watch đang chạy) | Nợ `debt.md:107` |
| D13 | Watch `custom`: lấy SQL ở bước propose, giữ trong `args`, confirm dùng lại, không gọi text2sql lần hai | Tránh hai lần LLM và hai kết quả khác nhau |
| D14 | Ngân sách ("giữ hoá đơn dưới 800k") = watch `forecast_vnd gt 800000`, không thêm model | `research.md` 4 |
| D15 | Đổi home, tài khoản, bảo mật, consent, thành viên, mức chi tiết, xoá lịch sử: **không làm** (chỉ mở link) | Mỗi user một home; các việc này cần consent riêng trên UI riêng |

## Phạm vi theo giai đoạn

**Phase 1 (nền + nút + voice cho thao tác có undo)**
- Cảnh báo: đặt watch (có `dry_run`), huỷ watch (bấm).
- Thông báo: bật/tắt `notify_anomaly`, `notify_tier`, `weekly_summary`.
- Điều hướng (`navigate`), đổi theme, đổi ngôn ngữ.
- Nền chung: capability, `reply.actions`, 3 endpoint confirm/cancel/undo, card, làm mới cache (cả trong voice), pha voice `confirming`.

**Phase 2**
- `start_plan`, `plan_progress`, `stop_plan` (bấm), feedback alert (bấm), chip "Đặt ngân sách" sau khi bắt đầu plan, dòng plan trong tổng kết tuần, cờ `discard` cho undo plan.

**Phase 3** (làm trong đợt này theo quyết định của chủ project 2026-12-17)
- Bảng `tb_action`, đề xuất chủ động từ hệ thống, check-in plan giữa kỳ, đẩy `action_result` qua SSE.

## Hợp đồng (tóm tắt, chi tiết ở `research.md` 3.2)

- Request chat có thêm `capabilities: string[]`.
- Event mới (chỉ gửi khi có capability): `action_proposal`, `ui_command`.
- `action_result` là body JSON của confirm/cancel/undo, kèm `resources` (`watches | alerts | plan | notification_prefs | notifications`) để client tự map sang cache key.
- Trạng thái action: `proposed → executing → succeeded | failed | cancelled | expired | undone`.
- Card render từ `preview` do server tính, không từ chữ LLM viết.

## Điều kiện nghiệm thu

1. Không đường nào ghi `create_watch`/`cancel_watch` mà thiếu bước xác nhận.
2. Tap kép hoặc retry mạng trên confirm tạo đúng 1 watch.
3. Viewer không thấy tool ghi; consent `wappi` rút thì confirm bị từ chối; detail `daily` thì metric theo giờ fail ngay ở propose.
4. Parser Expo và Next gặp event lạ không làm hỏng câu trả lời.
5. Watch đặt bằng voice hiện ngay ở tab Cảnh báo.
6. Voice: "xác nhận" thực thi, "đừng xác nhận" thì không; hành động không undo không nhận lời.
7. Mở lại lịch sử hội thoại hiện đúng trạng thái card.
8. Kiểm trên Pixel 8a: grammar xác nhận trong phòng yên và phòng ồn.

## Rủi ro mở

- Grammar voice cần đo thật (ngưỡng -42 dBFS đã chỉnh ở run `2026-12-17-wappi-voice-handsfree`, xem `review.md` của run đó).
- Cuộc gọi đến và audio focus chưa kiểm (`wattprint-expo/docs/debt.md`).
- Xác nhận bằng voice tốn thêm một lần STT, tính vào `_voice_quota`.
