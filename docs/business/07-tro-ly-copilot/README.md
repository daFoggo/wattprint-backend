# 07. Trợ lý Copilot

Wappi phục vụ người dùng trong hộ hiện hành bằng chat và giọng nói, bằng tiếng Việt hoặc tiếng Anh. Dashboard giữ phiên và gọi Copilot qua gateway. Copilot lưu hội thoại và hành động trong PostgreSQL. Copilot gọi Core cho 19 công cụ dữ liệu và hành động của hộ, gọi Notification cho tùy chọn thông báo và gọi Text2SQL cho câu hỏi tự do. Copilot dùng OpenRouter để soạn câu trả lời, chuyển giọng nói thành chữ, phân loại câu trả lời xác nhận bằng giọng nói và đọc câu trả lời. Account cung cấp danh tính, quyền và lựa chọn đồng ý. Một đồng ý `wappi`, phiên bản `2026-12-02`, áp dụng cho cả chat và giọng nói. [Dashboard][server] · [Copilot][main] · [Gateway][envoy] · [Công cụ][tools]

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 07-NV-01 | Hỏi và nhận câu trả lời | Thành viên hộ, khách demo | Câu hỏi dài 1 đến 2.000 ký tự sau khi cắt khoảng trắng. Khi backend bật kiểm tra, thiếu đồng ý `wappi` trả 403 `consent_required` trước khi lưu hay gửi. Mỗi người hỏi tối đa 20 câu mỗi phút, vượt trả 429 `copilot_rate_limited` kèm `Retry-After: 60`. Chi tiết ở [mục hỏi và trả lời](#hoi-dap). | `POST /api/v1/copilot/chat` | 07-MH-01 và panel |
| 07-NV-02 | Xem và quản lý hội thoại | Chủ hội thoại | Hội thoại thuộc một cặp người dùng và hộ. Danh sách có tối đa 100 hội thoại, hội thoại ghim đứng trước, sau đó xếp theo lần cập nhật. Chi tiết ở [mục quản lý hội thoại](#hoi-thoai). | `GET`, `PATCH`, `DELETE /api/v1/copilot/conversations…` | 07-MH-01, panel và cài đặt quyền riêng tư |
| 07-NV-03 | Tra cứu số liệu, nguồn và hành động | Thành viên hộ, Wappi | Wappi có 25 công cụ khi client gửi `capabilities: ["actions_v1"]`. Core chạy 19 công cụ về thiết bị, hóa đơn, dự báo, mức dùng, so sánh, thời tiết, cảnh báo, điện nền, kế hoạch, phản hồi cảnh báo và watch. Copilot chạy `query_data` qua Text2SQL, `search_documents` trên kho văn bản và 4 công cụ thao tác hoặc giao diện (`navigate`, `set_theme`, `set_language`, `set_notification_preference`). Chi tiết ở [mục công cụ của Wappi](#cong-cu). | Core `POST /api/v1/internal/tools/{name}`, Text2SQL `POST /api/v1/text2sql/chat/stream` | 07-MH-01 và panel |
| 07-NV-04 | Đánh giá câu trả lời | Người nhận câu trả lời | Giá trị là `up`, `down` hoặc `null` để bỏ đánh giá. Chỉ tin nhắn của Wappi trong hội thoại của mình đánh giá được, ngoài ra trả 404 `message_not_found`. Khi đánh giá đổi sang `down`, Copilot phát `copilot.feedback.negative` trong cùng giao dịch. Web hỏi có chia sẻ nội dung không và chỉ gửi đánh giá xấu sau khi người dùng bấm Gửi. Chỉ khi chọn `share_content`, sự kiện mới kèm câu hỏi tối đa 600 ký tự và câu trả lời tối đa 1.500 ký tự. Notification chuyển phản hồi cho người vận hành qua Telegram. [Hội thoại][conv] · [Phản hồi][message] | `PUT /api/v1/copilot/messages/{message_id}/feedback` | 07-MH-01 và panel |
| 07-NV-05 | Đồng ý và xem dữ liệu gửi ra | Người dùng, Account | Hộp thoại đồng ý nêu dữ liệu gửi đi, bên nhận, nơi nhận, bên chịu trách nhiệm và chỗ tắt. `copilot` dọn nhật ký gửi ra sau 90 ngày. Nhật ký ghi mục đích `voice` riêng với `wappi`, nhưng giọng nói chỉ cần đồng ý `wappi`. Chi tiết ở [mục đồng ý và dữ liệu gửi ra](#dong-y-wappi). | Account `GET /api/v1/users/me/consents`, `PUT /api/v1/users/me/consents/{purpose}`, `GET /api/v1/users/me/outbound`. Account gọi `GET /api/v1/internal/outbound` của Copilot | 07-MH-01, panel và cài đặt quyền riêng tư |
| 07-NV-06 | Chuyển giọng nói thành chữ, phân loại trả lời và đọc câu trả lời | Thành viên hộ | Giọng nói cần đồng ý `wappi` và dùng cùng quy tắc danh tính, hộ như chat. Mỗi người có 60 lượt mỗi phút cho cả bốn route giọng nói, vượt trả 429 `voice_rate_limited`. Chi tiết ở [mục chuyển chữ và đọc câu trả lời](#giong-noi). | `POST /api/v1/copilot/voice/transcribe`, `POST /api/v1/copilot/voice/classify-reply`, `POST /api/v1/copilot/voice/speak`, `GET /api/v1/copilot/messages/{message_id}/speech` | 07-MH-01 và panel |
| 07-NV-07 | Dọn dữ liệu Copilot | Account, tác vụ nền | Người dùng tự xóa lịch sử trong hộ hiện hành. Khi xóa tài khoản, Account gọi endpoint idempotent để xóa hội thoại mọi hộ và log gửi ra. Khi thành viên bị gỡ hoặc bị hạ xuống mức `daily`, Copilot xóa hội thoại của họ ở hộ đó. Khi khách demo hết hạn, Copilot xóa mọi hội thoại và log của khách. Upkeep chạy khi khởi động và mỗi 24 giờ. Upkeep xóa âm thanh lưu quá 30 ngày. Khi bật `retention_tiers`, upkeep xóa cả lượt gọi công cụ quá 30 ngày. [Xóa nội bộ][internal] · [Sự kiện thành viên][members] · [Consumer][consumers] · [Upkeep][upkeep] | `POST /api/v1/internal/users/{user_id}/erase`, `DELETE /api/v1/copilot/conversations` | Cài đặt quyền riêng tư |
| 07-NV-08 | Nạp và tra cứu tài liệu | Vận hành, Wappi | Script cắt tài liệu thành đoạn và lưu embedding `baai/bge-m3`. Chạy lại script thay các đoạn theo tiêu đề và xóa tài liệu không còn trong thư mục. Tra cứu kết hợp full-text và vector, trả 4 đoạn. Biểu giá mới nhất được chọn, trừ khi câu hỏi nhắc giá cũ, một con số hoặc một năm. [Script][ingest] · [Tra cứu][documents] | Công cụ nội bộ trong chat | 07-MH-01 và panel |
| 07-NV-09 | Kiểm tra dịch vụ | Vận hành | Health kiểm tra kết nối cơ sở dữ liệu bằng `SELECT 1`. [Health][health] | `GET /api/v1/health` | không có UI |
| 07-NV-10 | Chặn câu hỏi độc hại hoặc lách luật | Wappi | Câu hỏi khớp mẫu lách luật tiếng Việt hoặc tiếng Anh bị từ chối trước khi tới mô hình. Câu còn lại được `meta-llama/llama-guard-4-12b` chấm song song với vòng mô hình đầu tiên. Chi tiết ở [mục chặn câu hỏi](#chan-cau-hoi). | Trong `POST /api/v1/copilot/chat` | 07-MH-01 và panel |
| 07-NV-11 | Đề xuất, xác nhận, hủy và hoàn tác hành động trong app | Thành viên có quyền ghi, Wappi | Với `capabilities: ["actions_v1"]`, mô hình chỉ chạy dry-run để tạo thẻ đề xuất `action_proposal` (`create_watch`, `cancel_watch`, `start_plan`, `stop_plan`, `alert_feedback`, `set_notification_preference`). Người dùng bấm xác nhận hoặc nói xác nhận (chỉ cho hành động hoàn tác được) để server thực thi qua `POST /copilot/actions/{id}/confirm`. Client cũ không có `actions_v1` không thấy công cụ ghi và chỉ nhận liên kết. Viewer bị ẩn công cụ ghi dữ liệu nhà. Chi tiết ở [mục watch và kế hoạch từ chat](#watch-tu-chat) và [kiến trúc hành động Wappi](../../system/architecture/wappi-actions.md). | `POST /api/v1/copilot/actions/{id}/{confirm,cancel,undo}`, Core `POST /api/v1/internal/tools/{name}` | 07-MH-01 và panel, [05-MH-04](../05-ke-hoach-canh-bao/README.md) |
| 07-NV-12 | Trò chuyện bằng giọng nói liên tục | Thành viên hộ | Nút sóng âm ở ô nhập mở chế độ này sau khi có đồng ý `wappi`. Một lượt gồm ghi âm, chuyển chữ, hỏi qua chat và đọc câu trả lời. Chi tiết ở [mục trò chuyện giọng nói](#noi-lien-tuc). | `POST /voice/transcribe`, `POST /voice/speak`, `GET /messages/{id}/speech` | 07-MH-01 và panel |
| 07-NV-13 | Đề xuất chủ động và chờ kết quả hành động | Chủ watch tiền điện, Wappi | Khi watch `bill_vnd` hoặc `forecast_vnd` (vượt ngưỡng) của một thành viên không phải `viewer`, đã đồng ý `wappi`, nổ, Copilot mở một hội thoại mới có một tin cố định và một thẻ: `start_plan` với 3 lời khuyên tiết kiệm nhiều nhất khi chưa có kế hoạch, nếu đang có thì bật `notify_tier`, nếu đã bật thì không làm gì. Không gọi mô hình, không tự chạy. Thẻ có `provenance.source = system` và sống 24 giờ; người dùng vẫn phải xác nhận như thẻ trong chat. Hành động lưu trong `ai.ai_action`; lịch sử vẫn trả `reply.actions` như cũ. Client chờ một hành động đang chạy bằng luồng SSE: sự kiện `action_result` (thân như của confirm) khi xong, dòng `:` giữ kết nối mỗi 15 giây. [Đề xuất][proactive] · [Hành động][wappiactions] | `energy.alert.opened` → `copilot.proposal.ready` · `GET /api/v1/copilot/actions/{action_id}/events` | Push mở 07-MH-01 vào hội thoại đó |

<a id="hoi-dap"></a>

### 07-NV-01. Hỏi và trả lời

- Ngôn ngữ là `vi` hoặc `en`.
- Thiếu danh tính trả 401 `invalid_credentials`, thiếu hộ trả 404 `home_not_found`.
- Ô nhập cảnh báo khi câu hỏi có dữ liệu cá nhân và cho sửa hoặc gửi bản đã che.
- Câu hỏi bằng giọng nói không qua cảnh báo này.
- Backend luôn che email, số thẻ, CCCD, số điện thoại và số tài khoản trước khi lưu và trước khi gọi mô hình.
- Log chỉ ghi loại dữ liệu đã che.
- Hội thoại mới lấy 80 ký tự đầu làm tên.
- Hội thoại không thuộc người hỏi trả 404 `conversation_not_found`.
- Mô hình thấy 12 tin trước và giờ hiện tại theo ICT.
- Mô hình chạy tối đa 4 vòng công cụ, sau đó phải trả lời.
- SSE gửi `meta`, `step`, `token`, rồi `done` hoặc `error`.
- `copilot_unavailable` báo nhà cung cấp mô hình hỏng và kèm các widget đã có.
- `copilot_failed` báo lỗi bất ngờ.
- Prompt yêu cầu trả lời khoảng 100 từ, trích nguồn `[n]` và kèm 2 đến 3 câu hỏi gợi ý.
- Mỗi câu trả lời được lưu kèm token, chi phí, thời gian chữ đầu tiên và từng lượt gọi công cụ.

[Schema][schema] · [API][routes] · [Chat][chat] · [Lưu câu hỏi][conv] · [Che dữ liệu][privacy] · [Cảnh báo ở web][privacyweb] · [LLM][llm]

<a id="hoi-thoai"></a>

### 07-NV-02. Quản lý hội thoại

- Tên mới dài 1 đến 200 ký tự.
- Người dùng ghim hoặc bỏ ghim được.
- Đọc, sửa hoặc xóa sai phạm vi trả 404.
- Người dùng xóa một hoặc toàn bộ hội thoại của mình trong hộ hiện hành.
- Xóa hội thoại xóa luôn tin nhắn, lượt gọi công cụ và âm thanh đã lưu.
- Web cho hoàn tác trong 5 giây khi xóa một hội thoại.
- Khi mở lại hội thoại, widget của watch đã kết thúc được đánh dấu `ended`.
- Lỗi đọc trạng thái watch không chặn việc mở hội thoại.

[Hội thoại][conv] · [Schema][schema] · [BFF hội thoại][bffconv]

<a id="cong-cu"></a>

### 07-NV-03. Công cụ của Wappi

- Mỗi công cụ tạo một `step` có nhãn và chi tiết.
- Mô hình đọc tối đa 6.000 ký tự của mỗi kết quả.
- `query_data` đưa tối đa 30 hàng cho mô hình và 200 hàng cho biểu đồ.
- Gateway cấp mức chi tiết `daily` hoặc `hourly`, thiếu hoặc lạ được coi là `daily`.
- Ở mức `daily`, `query_data` trả `detail_note` để Wappi nói rõ giới hạn.
- Công cụ điện nền và giải thích mức dùng của hôm nay trả lỗi kèm lý do.
- `query_data` gửi claim ký có hạn 5 phút, giới hạn trong hộ.
- Thiếu `text2sql_connection_id` hoặc Text2SQL lỗi thì Wappi trả lời không có công cụ này.
- `search_documents` ưu tiên biểu giá mới nhất.
- Không có văn bản thì Wappi nói không có.
- Mỗi kết quả mang độ chắc chắn `measured`, `document`, `estimated` hoặc `inferred`.
- Kết quả còn mang nguồn, liên kết, truy vấn, widget và câu hỏi gợi ý.
- Có 11 loại widget: `devices`, `compare`, `forecast`, `weather`, `plan`, `plan_progress`, `peers`, `standby`, `links`, `chart`, `watch`.
- Widget không đọc được bị bỏ riêng.
- Một công cụ lỗi không làm hỏng các kết quả khác.

[Phạm vi][deps] · [Core client][toolclient] · [Text2SQL và tài liệu][tools] · [Công cụ Core][coretools] · [Widget][widgets]

<a id="dong-y-wappi"></a>

### 07-NV-05. Đồng ý và dữ liệu gửi ra

- Đổi `CONSENT_VERSION` thì mọi người được hỏi lại.
- Dashboard chặn ô nhập, gợi ý, câu hỏi tiếp và giọng nói khi chưa đồng ý.
- Backend trả `consent_required` thì hộp thoại mở.
- Không đọc được đồng ý thì web báo lỗi riêng.
- Trang quyền riêng tư có công tắc Wappi và mức chi tiết `hourly` hoặc `daily`, chỉ chủ hộ đổi được mức này.
- Trang cũng có nhật ký gửi ra 30 ngày, gộp theo ngày, bên nhận và loại dữ liệu.
- Mỗi câu trả lời liệt kê dữ liệu đã gửi ra.

[Hộp thoại][consent] · [Server Actions][actions] · [Cài đặt][sentoutside] · [Theo câu trả lời][sentanswer] · [Log nội bộ][internal] · [Tổng hợp gửi ra][outbound] · [Mục đích][outboundlib]

<a id="giong-noi"></a>

### 07-NV-06. Chuyển chữ và đọc câu trả lời

- Hạn mức được đếm riêng trên từng tiến trình API.
- Mỗi lần chuyển chữ và mỗi câu đọc tốn một lượt.
- Đọc bản đã lưu không tốn lượt.
- Thiếu khóa hoặc nhà cung cấp lỗi trả 503 `voice_unavailable`.
- Bản ghi là `wav`, `ogg`, `mp4` hoặc `mpeg`, tối đa 10 MiB.
- Lỗi gồm 413 `audio_too_large`, 422 `audio_type_unsupported` và 422 `audio_empty`.
- Trình duyệt đổi bản ghi sang WAV 16 kHz mono và chặn bản trên 4 MiB vì giới hạn của Vercel.
- Mô hình `microsoft/mai-transcribe-2.5` qua OpenRouter chuyển chữ, kèm từ khóa miền như Wappi và kWh.
- `speak` nhận 1 đến 1.500 ký tự, chữ chỉ có ký hiệu trả 422 `text_empty`.
- `speak` và `speech` trả luồng MP3 từ `microsoft/mai-voice-2.1-flash`.
- Khi mô hình này lỗi hoặc chưa phát tiếng sau 5 giây ở câu đầu, bản đọc chuyển sang `elevenlabs/eleven-flash-v2.5`.
- Bản đọc dự phòng không được lưu để lần nghe sau dùng lại giọng chính.
- Trước khi đọc, Copilot bỏ trích dẫn, markdown, liên kết và đọc đơn vị, số, giờ thành lời.
- Một bản đọc dài tối đa 1.500 ký tự và được tách theo câu.
- Bản đọc cả câu trả lời bằng giọng chính, phát đến cuối, được lưu 30 ngày theo tin nhắn và ngôn ngữ.
- Mỗi lần gọi nhà cung cấp được ghi vào nhật ký gửi ra.

[API][routes] · [Voice backend][voice] · [Giọng nói web][voiceweb] · [BFF][bffvoice]

<a id="chan-cau-hoi"></a>

### 07-NV-10. Chặn câu hỏi

- Mẫu gồm yêu cầu bỏ hướng dẫn, lộ prompt hệ thống hoặc đổi vai.
- Lần gửi này được ghi vào nhật ký gửi ra.
- Copilot không hiện chữ và không chạy công cụ trước khi có phán quyết.
- Câu bị chặn nhận lời từ chối cố định qua `done`.
- Phần đã ghi của lượt bị hủy.
- Guard lỗi, hết giờ hoặc thiếu khóa thì câu hỏi được đi tiếp và lỗi được log.
- Công cụ vẫn bị giới hạn theo hộ trong code.
- Nội dung trong kết quả công cụ được coi là dữ liệu, không phải chỉ thị.

[Guard][guard] · [Prompt và luồng][chat]

<a id="watch-tu-chat"></a>

### 07-NV-11. Watch và kế hoạch từ chat

- Watch theo luật ở [05-NV-06](../05-ke-hoach-canh-bao/README.md).
- Trong chat, lỗi `already_crossed` và `too_many` là lỗi của công cụ.
- Watch tùy chỉnh dùng Text2SQL để tạo câu SQL.
- `cancel_watch` nhận `watch_id` từ `list_watches`.
- Mỗi lệnh ghi mang khóa `{reply_id}:{vòng}:{thứ tự}` nên thử lại chỉ chạy một lần.
- Với kế hoạch, Wappi gọi `device_forecast` rồi `propose_plan` với 1 đến 3 lời khuyên.
- Widget `plan` mở trang Kế hoạch với hành động chọn sẵn.
- Người dùng tự bấm bắt đầu.

[Công cụ Core][coretools] · [Core client][toolclient] · [Idempotency][coreinternal] · [Widget][widgets]

<a id="noi-lien-tuc"></a>

### 07-NV-12. Trò chuyện giọng nói

- Mọi lượt hỏi qua chat nên đều nằm trong lịch sử.
- Lượt kết thúc sau 700 ms im lặng hoặc sau 30 giây.
- Chrome, Edge và Firefox đọc từng câu khi chữ đang được viết.
- Câu đầu được cắt từ 20 ký tự, câu sau từ 60 ký tự.
- Điểm cắt là dấu kết câu trước khoảng trắng, nên `1.250.000` và `26,5` giữ nguyên.
- Mỗi câu là một yêu cầu `speak`, gọi song song và phát theo thứ tự.
- Một câu lỗi thì phần sau không được đọc nhưng chữ vẫn nằm trong chat.
- Trình duyệt không phát MP3 qua MediaSource, như Safari, chờ trả lời xong rồi đọc bản đã lưu.
- Cách này cũng dùng khi đọc trực tiếp lỗi trước lúc phát tiếng.
- Đọc xong, Wappi tự nghe tiếp.
- Sau 15 giây không có tiếng nói, phiên dừng và chờ bấm.
- Nút ngắt lời dừng giọng đọc và hủy các câu chưa đọc.
- Câu hỏi mới hủy câu trả lời đang viết.
- Lỗi chuyển chữ hiện trên nút.
- `consent_required` mở hộp thoại đồng ý.
- Micro bị từ chối hoặc không có micro có thông báo riêng.

[Voice mode][voicemode] · [Đọc trực tiếp][livespeech] · [Phiên giọng nói][session]

## API

18 endpoint FastAPI nằm trong các router Copilot: 15 trong `/copilot`, 1 health và 2 internal. Dashboard có thêm các route handler Next.js và Server Actions gọi API FastAPI qua [client server][server]. Endpoint của Account và Core được liệt kê ở chương tương ứng.

Gateway không giới hạn tổng thời gian của chat nhưng ngắt khi chat im 150 giây. `GET /api/v1/copilot/actions/{action_id}/events`, `GET …/speech` và `POST …/voice/speak` không giới hạn tổng thời gian và ngắt khi im 60 giây. `transcribe` có tối đa 90 giây. Các route Copilot khác có tối đa 30 giây. [Envoy][envoy]

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/copilot/chat` | [`chat`][routes63] | Danh tính gateway, hộ hiện hành, đồng ý `wappi` | `CopilotProvider` qua BFF chat |
| `POST /api/v1/copilot/actions/{action_id}/confirm` | [`confirm_action`][routes98] | Danh tính gateway, hộ hiện hành, chủ hội thoại | Thẻ hành động (bấm hoặc giọng nói) |
| `POST /api/v1/copilot/actions/{action_id}/cancel` | [`cancel_action`][routes110] | Danh tính gateway, hộ hiện hành, chủ hội thoại | Thẻ hành động |
| `POST /api/v1/copilot/actions/{action_id}/undo` | [`undo_action`][routes122] | Danh tính gateway, hộ hiện hành, chủ hội thoại | Nút hoàn tác trên thẻ hoặc snackbar |
| `GET /api/v1/copilot/actions/{action_id}/events` | [`action_events`][routes137] | Danh tính gateway, hộ hiện hành, chủ hội thoại | Luồng SSE chờ `action_result` khi hành động đang chạy |
| `GET /api/v1/copilot/conversations` | [`conversations`][routes154] | Danh tính gateway và hộ hiện hành | Lịch sử qua BFF danh sách |
| `GET /api/v1/copilot/conversations/{conversation_id}` | [`conversation`][routes164] | Danh tính gateway và hộ hiện hành | Lịch sử qua BFF mở hội thoại |
| `PATCH /api/v1/copilot/conversations/{conversation_id}` | [`update_conversation`][routes178] | Danh tính gateway và hộ hiện hành | Menu hội thoại qua `updateConversationAction` |
| `DELETE /api/v1/copilot/conversations` | [`delete_all_conversations`][routes193] | Danh tính gateway và hộ hiện hành | Cài đặt quyền riêng tư qua `deleteConversationsAction` |
| `DELETE /api/v1/copilot/conversations/{conversation_id}` | [`delete_conversation`][routes202] | Danh tính gateway và hộ hiện hành | Menu hội thoại qua BFF xóa |
| `PUT /api/v1/copilot/messages/{message_id}/feedback` | [`feedback`][routes212] | Danh tính gateway và hộ hiện hành | `AssistantMessageView` qua `rateAnswerAction` |
| `POST /api/v1/copilot/voice/transcribe` | [`transcribe`][routes256] | Như chat, hạn mức 60 lượt/phút | `CopilotComposer` (đọc chính tả), `VoiceMode` qua BFF |
| `POST /api/v1/copilot/voice/classify-reply` | [`classify_reply`][routes296] | Như chat, hạn mức 60 lượt/phút | Chế độ giọng nói (phân loại câu trả lời xác nhận) |
| `POST /api/v1/copilot/voice/speak` | [`speak`][routes325] | Như chat, hạn mức 60 lượt/phút | `VoiceMode` qua `liveSpeech` và BFF |
| `GET /api/v1/copilot/messages/{message_id}/speech` | [`speech`][routes366] | Như chat, hạn mức chỉ khi chưa có bản lưu | `SpeakButton` trong `AssistantMessageView`, `VoiceMode` khi không đọc trực tiếp |
| `GET /api/v1/health` | [`health`][healthr] | Công khai tại service | không có UI, healthcheck |
| `GET /api/v1/internal/outbound` | [`read_outbound`][internalr] | `X-Service-Key` | không có UI trực tiếp, Account tổng hợp cho cài đặt quyền riêng tư |
| `POST /api/v1/internal/users/{user_id}/erase` | [`erase`][internalr] | `X-Service-Key` | không có UI trực tiếp, Account điều phối xóa |

### BFF Dashboard

Mọi handler kiểm quyền `account:view`.

| API | Handler | Hành vi |
|---|---|---|
| `POST /api/copilot/chat` | [Chat][bffchat] | Thân tối đa 16.384 byte, schema riêng và chuyển tiếp SSE. |
| `GET /api/copilot/consents` | [Đồng ý][bffconsents] | Đọc đồng ý khi mở Wappi, chạy song song với lịch sử. |
| `GET /api/copilot/conversations` | [Danh sách][bffconvs] | Lịch sử cho `CopilotProvider`. |
| `GET`, `DELETE /api/copilot/conversations/{id}` | [Một hội thoại][bffconv] | Kiểm UUID. GET kèm trạng thái watch. DELETE xóa một hội thoại. |
| `POST /api/copilot/voice/transcribe` | [Chuyển lời nói][bffvoice] | Chuyển tiếp thân âm thanh, tối đa 4 MiB. |
| `POST /api/copilot/voice/speak` | [Đọc từng phần][bffspeak] | Thân tối đa 16.384 byte, `text` 1 đến 1.500, `lang`. Trả MP3, hủy yêu cầu thì backend ngừng đọc. |
| `GET /api/copilot/voice/speech` | [Đọc câu trả lời][bffspeech] | Kiểm UUID tin nhắn và ngôn ngữ. Trả MP3. |

## Màn hình

1 page.tsx. Panel và các hộp thoại nằm trong Dashboard và không có route riêng.

| Mã | Route và file | Component chính | Hành động, trạng thái, thành phần con |
|---|---|---|---|
| 07-MH-01 | `/dashboard/copilot`, `/en/dashboard/copilot`. [Page][page] · [Layout][layout] | [CopilotWorkspace][workspace], [CopilotThread][thread], [CopilotProvider][provider] | Trang kiểm quyền `account:view`. Người dùng tạo, tìm, mở, đổi tên, ghim và xóa hội thoại. Chi tiết ở [mục màn Wappi](#man-wappi). |

<a id="man-wappi"></a>

### 07-MH-01. Màn Wappi

- Lỗi tải lịch sử hoặc hội thoại có nút thử lại.
- Hội thoại rỗng có câu hỏi gợi ý.
- Khi gửi, màn hiện tiến trình, cho dừng và báo lỗi theo mã.
- Câu trả lời có nguồn, dữ liệu đã gửi ra, truy vấn, widget, câu hỏi gợi ý, nút đánh giá, nút sao chép và nút đọc to.
- Màn hẹp mở lịch sử trong Sheet.
- Ô nhập có nút micro để đọc chính tả và nút sóng âm vào [chế độ giọng nói][voicemode].
- Khách demo dùng cùng giao diện.

| Bề mặt con | Vị trí | Hành vi |
|---|---|---|
| Lối vào Wappi | [Layout Dashboard][layout] · [Layout các trang][pages] | Mục Wappi ở sidebar mở trang riêng. Nút hỏi Wappi ở header mở panel. |
| Panel Wappi | [CopilotPanel][panel] | Ctrl hoặc Cmd cộng J mở panel, Escape đóng. Chuyển sang trang Wappi vẫn giữ hội thoại. Câu gợi ý theo trang đang xem. |
| Nhập và phát âm | [CopilotComposer][composer] · [VoiceMode][voicemode] · [CopilotMessage][message] | Nhập chữ, đọc chính tả, nói liên tục và đọc to từng câu trả lời. Chế độ giọng nói có nút quay lại. |
| Cảnh báo dữ liệu cá nhân | [CopilotComposer][composer] | Câu hỏi được giữ lại để người dùng sửa hoặc gửi bản đã che. |
| Hộp thoại đồng ý và đánh giá | [ConsentDialog][consent] · [CopilotMessage][message] | Hỏi đồng ý trước lần dùng đầu. Đánh giá xấu mở ô chọn chia sẻ nội dung. |
| Quyền riêng tư | [SentOutside][sentoutside] · [DeleteData][deletedata] | Xem nhật ký gửi ra, đổi đồng ý, đổi mức chi tiết và xác nhận xóa toàn bộ hội thoại của hộ hiện hành. |

[Sơ đồ gửi câu hỏi Copilot và nhánh giọng nói](diagrams/gui-cau-hoi.html)

[main]: ../../../services/copilot/copilot_service/main.py
[envoy]: ../../../envoy/envoy.yaml
[tools]: ../../../services/copilot/copilot_service/services/tools.py
[schema]: ../../../services/copilot/copilot_service/schemas/schema_copilot.py
[chat]: ../../../services/copilot/copilot_service/services/chat.py
[conv]: ../../../services/copilot/copilot_service/services/conversations.py
[privacy]: ../../../services/copilot/copilot_service/services/privacy.py
[llm]: ../../../services/copilot/copilot_service/services/llm.py
[guard]: ../../../services/copilot/copilot_service/services/guard.py
[deps]: ../../../services/copilot/copilot_service/dependencies.py
[toolclient]: ../../../services/copilot/copilot_service/services/tool_client.py
[internal]: ../../../services/copilot/copilot_service/routes/internal.py
[internalr]: ../../../services/copilot/copilot_service/routes/internal.py
[consumers]: ../../../services/copilot/copilot_service/consumers.py
[upkeep]: ../../../services/copilot/copilot_service/services/upkeep.py
[voice]: ../../../services/copilot/copilot_service/services/voice.py
[routes]: ../../../services/copilot/copilot_service/routes/copilot.py
[routes63]: ../../../services/copilot/copilot_service/routes/copilot.py#L63
[routes98]: ../../../services/copilot/copilot_service/routes/copilot.py#L98
[routes110]: ../../../services/copilot/copilot_service/routes/copilot.py#L110
[routes122]: ../../../services/copilot/copilot_service/routes/copilot.py#L122
[routes137]: ../../../services/copilot/copilot_service/routes/copilot.py#L137
[routes154]: ../../../services/copilot/copilot_service/routes/copilot.py#L154
[routes164]: ../../../services/copilot/copilot_service/routes/copilot.py#L164
[routes178]: ../../../services/copilot/copilot_service/routes/copilot.py#L178
[routes193]: ../../../services/copilot/copilot_service/routes/copilot.py#L193
[routes202]: ../../../services/copilot/copilot_service/routes/copilot.py#L202
[routes212]: ../../../services/copilot/copilot_service/routes/copilot.py#L212
[routes256]: ../../../services/copilot/copilot_service/routes/copilot.py#L256
[routes296]: ../../../services/copilot/copilot_service/routes/copilot.py#L296
[routes325]: ../../../services/copilot/copilot_service/routes/copilot.py#L325
[routes366]: ../../../services/copilot/copilot_service/routes/copilot.py#L366
[healthr]: ../../../services/copilot/copilot_service/routes/health.py#L9
[health]: ../../../services/copilot/copilot_service/routes/health.py
[documents]: ../../../services/copilot/copilot_service/services/documents.py
[ingest]: ../../../services/copilot/scripts/ingest_documents.py
[coretools]: ../../../services/core/app/modules/tools/services/tools.py
[coreinternal]: ../../../services/core/app/modules/tools/routes/internal.py
[outbound]: ../../../services/account/account_service/routes/user.py
[outboundlib]: ../../../libs/wattprint_common/wattprint_common/outbound.py
[server]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/server.ts
[actions]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/actions.ts
[voiceweb]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/voice.ts
[livespeech]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/live-speech.ts
[widgets]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/widgets.tsx
[message]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-message.tsx
[consent]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/consent-dialog.tsx
[voicemode]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/voice-mode.tsx
[composer]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-composer.tsx
[workspace]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-workspace.tsx
[thread]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-thread.tsx
[provider]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-provider.tsx
[panel]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/copilot-panel.tsx
[session]: ../../../../wattprint-nextjs/packages/ui/src/components/hairline/voice-session.ts
[sentoutside]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/privacy/_components/sent-outside.tsx
[deletedata]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/dashboard/settings/privacy/_components/delete-data.tsx
[page]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28chat%29/dashboard/copilot/page.tsx
[layout]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/layout.tsx
[pages]: ../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/%28pages%29/layout.tsx
[bffchat]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/chat/route.ts
[bffconsents]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/consents/route.ts
[bffconvs]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/conversations/route.ts
[bffconv]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/conversations/%5Bid%5D/route.ts
[bffvoice]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/voice/transcribe/route.ts
[bffspeak]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/voice/speak/route.ts
[bffspeech]: ../../../../wattprint-nextjs/apps/dashboard/app/api/copilot/voice/speech/route.ts
[members]: ../../../services/account/account_service/services/members.py
[privacyweb]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/privacy.ts
[sentanswer]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/components/sent-outside.tsx
[proactive]: ../../../services/copilot/copilot_service/services/proactive.py
[wappiactions]: ../../../services/copilot/copilot_service/services/actions.py
