# 07. Trợ lý Copilot

Wappi phục vụ người dùng trong hộ hiện hành bằng chat và giọng nói, tiếng Việt hoặc tiếng Anh. Dashboard xử lý phiên và gọi Copilot qua gateway. Copilot lưu hội thoại trong PostgreSQL, gọi Core cho 15 công cụ dữ liệu và hành động của hộ, gọi Text2SQL cho câu hỏi tự do, tìm tài liệu trong kho tri thức và dùng OpenRouter để soạn câu trả lời, chuyển giọng nói thành chữ và đọc câu trả lời. Account cung cấp danh tính, quyền và lựa chọn đồng ý. Một đồng ý `wappi` (phiên bản `2026-12-02`) bao cả chat lẫn giọng nói. [Dashboard][server] · [Copilot][main] · [Gateway][envoy] · [Công cụ][tools]

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 07-NV-01 | Hỏi và nhận câu trả lời | Thành viên hộ, khách demo | Câu hỏi sau khi cắt khoảng trắng dài 1–2.000 ký tự, ngôn ngữ `vi` hoặc `en`. Cần hộ hiện hành (401 `invalid_credentials`, 404 `home_not_found`) và đồng ý `wappi` khi backend bật kiểm tra (403 `consent_required`, kiểm trước khi lưu hay gửi). Copilot che dữ liệu cá nhân (email, số thẻ qua Luhn, CCCD, điện thoại, số tài khoản) trước khi lưu và trước khi tới mô hình, chỉ ghi loại đã che vào log. Giới hạn 20 câu mỗi phút mỗi người, vượt trả 429 `copilot_rate_limited` kèm `Retry-After: 60`. Hội thoại đặt tên theo 80 ký tự đầu của câu hỏi, `conversation_id` không thuộc người hỏi trả 404 `conversation_not_found`. Mô hình thấy 12 tin trước và giờ hiện tại theo ICT, chạy tối đa 4 vòng công cụ, vòng cuối bắt buộc trả lời. SSE gửi `meta`, `step` mỗi công cụ, `token` chữ đang viết rồi `done` (đã lưu) hoặc `error`. `error` mang `copilot_unavailable` khi nhà cung cấp mô hình hỏng (chuyển sang nhà cung cấp kế, nhà hỏng nghỉ 60 giây) hoặc `copilot_failed` khi lỗi bất ngờ, kèm phần widget đã có. Mô hình trả lời tối đa khoảng 100 từ, trích nguồn `[n]` một lần, kèm 2–3 câu hỏi gợi ý. Mỗi lượt lưu tin trả lời với `reply`, token, chi phí, thời gian chữ đầu tiên và từng lượt gọi công cụ. [Schema][schema] · [Chat][chat] · [Lưu câu hỏi][conv] · [Che dữ liệu][privacy] · [LLM][llm] | `POST /api/v1/copilot/chat` | 07-MH-01 và panel |
| 07-NV-02 | Lịch sử và quản lý hội thoại | Chủ hội thoại | Hội thoại thuộc cặp người dùng và hộ. Danh sách tối đa 100, ghim trước rồi mới đến lần cập nhật gần nhất. Đổi tên 1–200 ký tự, ghim hoặc bỏ ghim. Đọc, sửa hoặc xóa sai phạm vi trả 404. Xóa một hội thoại hoặc toàn bộ hội thoại của mình ở hộ hiện hành kéo theo tin nhắn, lượt gọi công cụ và âm thanh lưu. Web hoàn tác xóa trong 5 giây. Mở lại hội thoại cũ đánh dấu `ended` cho widget watch đã kết thúc (đọc trạng thái watch riêng, lỗi thì vẫn mở chat). [Hội thoại][conv] · [Schema][schema] · [BFF hội thoại][bffconv] | `GET`, `PATCH`, `DELETE /api/v1/copilot/conversations…` | 07-MH-01, panel và cài đặt quyền riêng tư |
| 07-NV-03 | Tra cứu số liệu, nguồn và hành động | Thành viên hộ, Wappi | 17 công cụ: 15 chạy trong Core qua `POST /api/v1/internal/tools/{name}` (thiết bị, hóa đơn hiện tại, dự báo hóa đơn, lịch sử hóa đơn, dự báo thiết bị, giải thích mức dùng, so kỳ, thời tiết, so hộ tương tự, cảnh báo, điện nền, lập kế hoạch, đặt, liệt kê và hủy watch) và 2 chạy trong Copilot (`query_data` qua Text2SQL, `search_documents` tra văn bản luật). Mỗi công cụ ghi một `step` có nhãn và chi tiết. Kết quả công cụ cắt 6.000 ký tự trước khi mô hình đọc, `query_data` đưa tối đa 30 hàng cho mô hình và 200 hàng cho biểu đồ. Gateway cấp mức `daily` hoặc `hourly`, mặc định `daily` (thiếu hoặc lạ coi là `daily`). Mức `daily` làm công cụ trả `detail_note` và Wappi nói rõ khi câu hỏi cần theo giờ. `query_data` dùng claim ký 5 phút giới hạn trong hộ, cần `text2sql_connection_id`, nếu thiếu hoặc Text2SQL lỗi thì công cụ trả lỗi và Wappi trả lời không có nó. `search_documents` chọn biểu giá mới hơn, nếu không có văn bản thì Wappi nói không có, không bịa điều khoản. Mỗi kết quả mang độ chắc chắn `measured`, `document`, `estimated` hoặc `inferred`, nguồn, liên kết, truy vấn SQL, widget (`devices`, `compare`, `forecast`, `weather`, `plan`, `peers`, `standby`, `links`, `chart`, `watch`) và câu hỏi gợi ý. Widget không đọc được bị bỏ riêng, không làm mất cả câu trả lời. Lỗi một công cụ để kết quả từng phần. [Phạm vi][deps] · [Core client][toolclient] · [Text2SQL và tài liệu][tools] · [Danh mục công cụ Core][coretools] · [Widget][widgets] | Chat gọi Core `POST /api/v1/internal/tools/{name}` và Text2SQL `POST /api/v1/text2sql/chat/stream` | 07-MH-01 và panel |
| 07-NV-04 | Đánh giá câu trả lời | Người nhận câu trả lời | Giá trị `up`, `down` hoặc `null` để bỏ đánh giá. Chỉ áp dụng cho tin nhắn trợ lý của người dùng trong hộ, ngoài ra 404 `message_not_found`. Khi chuyển sang `down` lần đầu, Copilot phát `copilot.feedback.negative` trong cùng giao dịch, bấm lại không phát lại. Sau 👎 web hỏi có chia sẻ nội dung không. Chỉ khi chọn `share_content` mới gửi câu hỏi (600 ký tự) và câu trả lời (1.500 ký tự), mặc định chỉ gửi việc có đánh giá. [Hội thoại][conv] · [Phản hồi][message] | `PUT /api/v1/copilot/messages/{message_id}/feedback` | 07-MH-01 và panel |
| 07-NV-05 | Đồng ý và xem dữ liệu gửi ra | Người dùng, Account | Một đồng ý `wappi` cho cả chat và giọng nói (chuyển giọng nói, đọc câu trả lời). Hộp thoại nêu gửi gì, tới ai, ở đâu, ai chịu trách nhiệm, tắt ở đâu. Đổi lời hoặc `CONSENT_VERSION` thì mọi người được hỏi lại. Mục đích `voice` vẫn nằm trong danh sách mục đích của Account và nhật ký gửi ra nhưng không còn bị kiểm tra và không có công tắc. Dashboard chặn mọi đường hỏi (ô nhập, gợi ý, câu hỏi tiếp, giọng nói) nếu chưa đồng ý, và mở hộp thoại khi backend trả `consent_required`. Không đọc được đồng ý thì báo lỗi riêng, không coi là chưa đồng ý. Trang quyền riêng tư có công tắc Wappi, mức chi tiết số liệu `hourly`/`daily` (chỉ chủ hộ đổi) và nhật ký gửi ra 30 ngày, gộp theo ngày, bên nhận và loại dữ liệu. Mỗi câu trả lời liệt kê dữ liệu đã gửi ra. [Hộp thoại][consent] · [Server Actions][actions] · [Sent outside][sentoutside] · [Log nội bộ][internal] · [Tổng hợp gửi ra][outbound] | Account `GET /api/v1/users/me/consents`, `PUT /api/v1/users/me/consents/{purpose}`, `GET /api/v1/users/me/outbound` gọi Copilot `GET /api/v1/internal/outbound` | 07-MH-01, panel và cài đặt quyền riêng tư |
| 07-NV-06 | Ghi âm thành chữ và đọc câu trả lời | Thành viên hộ | Cần đồng ý `wappi`, ngoài ra giống các API khác (401, 404). Hạn mức chung 60 lượt/phút/người tính trên mỗi tiến trình API, vượt trả 429 `voice_rate_limited`. Một lượt nói tốn một lượt chuyển chữ, mỗi câu đọc tốn một lượt đọc, `GET …/speech` chỉ tính khi chưa có bản lưu. Thiếu khóa OpenRouter hoặc nhà cung cấp lỗi trả 503 `voice_unavailable`. Chuyển chữ `POST /copilot/voice/transcribe?lang=`: thân là bản ghi `audio/wav`, `ogg`, `mp4` hoặc `mpeg` (không nhận `webm`, mô hình từ chối), tối đa 10 MiB (413 `audio_too_large`), sai loại 422 `audio_type_unsupported`, rỗng 422 `audio_empty`. Mô hình `microsoft/mai-transcribe-2.5` qua OpenRouter, gửi một lần dạng base64 kèm từ khóa miền (Wappi, kWh, tiền điện…). Trình duyệt ghi `webm`/`mp4`/`ogg`, đổi sang WAV 16 kHz mono trước khi gửi, từ chối trên 4 MiB (`too_large`, giới hạn thân của Vercel). Đọc từng phần `POST /copilot/voice/speak` ({text 1–1.500, lang}, 422 `text_empty` khi chỉ có ký hiệu) và đọc cả câu trả lời đã lưu `GET /copilot/messages/{message_id}/speech?lang=` (404 `message_not_found`) đều trả MP3 stream, mô hình `microsoft/mai-voice-2.1-flash`; khi mô hình này lỗi hoặc chưa lên tiếng sau 5 giây ở câu đầu, cả bản đọc chuyển sang `elevenlabs/eleven-flash-v2.5`. Bản đọc dự phòng không được lưu: nghe lại sẽ đọc lại, tính hạn mức và ghi nhật ký gửi ra, để khi MAI chạy lại câu trả lời có giọng chính. Văn bản đọc bỏ trích dẫn, markdown, liên kết, đổi đơn vị, số lớn, giờ và `~` thành lời, tối đa 1.500 ký tự, tách theo câu, câu đầu ngắn để lên tiếng sớm. Bản đọc đủ đến cuối được lưu 30 ngày theo tin nhắn và ngôn ngữ, nghe lại không tốn thêm và không tính hạn mức. Mỗi lần gọi ghi vào nhật ký gửi ra (`voice recording`, `answer text`). [API][routes] · [Backend voice][voice] · [Giọng nói web][voiceweb] · [BFF][bffvoice] | `POST /voice/transcribe`, `POST /voice/speak`, `GET /messages/{id}/speech` | 07-MH-01 và panel |
| 07-NV-07 | Dọn dữ liệu Copilot | Account, tác vụ nền | Xóa lịch sử thủ công giới hạn ở hộ hiện hành. Xóa tài khoản đi qua endpoint idempotent và xóa mọi hộ cùng log gửi ra. Consumer nhận thay đổi hoặc xóa thành viên và xóa hội thoại tại hộ liên quan. Khi khách hết hạn, consumer xóa hội thoại mọi hộ và log. Upkeep mỗi 24 giờ dọn âm thanh lưu quá 30 ngày và có tùy chọn dọn lượt gọi công cụ quá 30 ngày. [Xóa nội bộ][internal] · [Consumer][consumers] · [Upkeep][upkeep] | `POST /api/v1/internal/users/{user_id}/erase`, `DELETE /api/v1/copilot/conversations` | Cài đặt quyền riêng tư gián tiếp |
| 07-NV-08 | Nạp và tra cứu tài liệu | Vận hành, Wappi | Script nạp tài liệu theo đoạn và lưu embedding (`baai/bge-m3`). Công cụ tra theo nội dung và vector, chọn tài liệu biểu giá mới hơn mặc định, giữ kết quả theo mốc cũ khi câu hỏi yêu cầu. [Script][ingest] · [Tra cứu][documents] | Công cụ nội bộ trong chat | 07-MH-01 và panel |
| 07-NV-09 | Kiểm tra dịch vụ | Vận hành | Health kiểm kết nối cơ sở dữ liệu bằng `SELECT 1`. [Health][health] | `GET /api/v1/health` | không có UI |
| 07-NV-10 | Chặn câu hỏi độc hại hoặc lách luật | Wappi | Câu hỏi bị từ chối trước khi mô hình nào đọc nếu khớp mẫu lách luật (bảo bỏ qua hướng dẫn, lộ prompt hệ thống, đổi vai, bằng tiếng Việt hoặc Anh). Còn lại Llama Guard (`meta-llama/llama-guard-4-12b`) chấm song song với vòng mô hình đầu tiên, câu hỏi này được ghi vào log gửi ra. Chưa có phán quyết thì chưa hiện chữ nào và chưa chạy công cụ nào. Bị chặn thì Wappi trả câu từ chối cố định (`done`, không phải lỗi) và hủy phần đã ghi của lượt. Guard hỏng, hết thời gian hoặc thiếu khóa thì cho qua (có ghi log), vì công cụ vẫn bị giới hạn theo hộ trong code. Nội dung trong kết quả công cụ là dữ liệu, không phải chỉ thị. [Guard][guard] · [Prompt và luồng][chat] | Trong `POST /api/v1/copilot/chat` | 07-MH-01 và panel |
| 07-NV-11 | Đặt cảnh báo, hủy cảnh báo và lập kế hoạch từ chat | Thành viên có quyền ghi, Wappi | "Báo tôi khi…" bắt buộc gọi `create_watch`, kết quả hiện widget `watch` có liên kết tới dòng trong trang Cảnh báo. Luật watch (tối đa 10, 409 `already_crossed`, `too_many`) theo [05-NV-06](../05-ke-hoach-canh-bao/README.md). `cancel_watch` lấy `watch_id` từ `list_watches`. Khách demo chỉ đọc nên hai công cụ ghi trả lỗi, Wappi nói không lưu được. Mỗi lệnh ghi mang khóa idempotent `{reply_id}:{vòng}:{thứ tự}` nên thử lại chỉ chạy một lần. Kế hoạch: `device_forecast` rồi `propose_plan` với 1–3 mã lời khuyên, widget `plan` mở trang Kế hoạch với hành động chọn sẵn, người dùng tự bấm bắt đầu. [Công cụ Core][coretools] · [Idempotency][coreinternal] · [Widget][widgets] | Core `POST /api/v1/internal/tools/{name}` | 07-MH-01 và panel, [05-MH-04](../05-ke-hoach-canh-bao/README.md) |
| 07-NV-12 | Chế độ giọng nói liên tục | Thành viên hộ | Mở từ nút sóng âm ở ô nhập, cần đồng ý `wappi` trước khi bật micro. Một lượt: ghi âm, im lặng 700 ms thì kết thúc lượt, chuyển chữ, hỏi qua chat (nên lượt nào cũng nằm trong lịch sử), đọc câu trả lời. Chrome, Edge, Firefox đọc từng câu ngay khi chữ được viết: cắt câu (câu đầu từ 20 ký tự, câu sau từ 60 ký tự, dừng ở `.!?…` rồi khoảng trắng hoặc xuống dòng nên `1.250.000` và `26,5` không bị cắt), mỗi câu một yêu cầu `speak`, gọi song song và ghép theo thứ tự vào một nguồn âm thanh. Một câu lỗi thì phần còn lại không đọc nhưng chữ vẫn nằm trong chat. Chưa có âm nào mà lỗi, hoặc trình duyệt không phát được MP3 qua MediaSource (Safari, trình duyệt không có MediaSource), thì đợi câu trả lời xong rồi đọc bản đã lưu qua `…/speech`. Sau khi Wappi đọc xong, tự nghe lại. Không nghe thấy tiếng nói sau 15 giây thì dừng và chờ bấm. Nút ngắt lời dừng giọng và hủy các câu chưa đọc. Câu hỏi mới khi đang trả lời hủy câu trả lời đó. Lỗi chuyển chữ báo trên nút, `consent_required` mở hộp thoại đồng ý, từ chối micro hoặc không có micro có thông báo riêng. [Voice mode][voicemode] · [Đọc trực tiếp][livespeech] · [Phiên giọng nói Hairline][session] | `POST /voice/transcribe`, `POST /voice/speak`, `GET /messages/{id}/speech` | 07-MH-01 và panel |

## API

13 endpoint FastAPI khai báo trong các router Copilot (10 trong `/copilot`, 1 health, 2 internal). Bảng BFF có thêm 8 handler Next.js. Server Actions dùng API FastAPI qua [client server][server]. Endpoint của Account và Core thuộc các nhóm tương ứng.

Gateway định tuyến riêng: chat không giới hạn tổng thời gian, ngắt khi im 150 giây. `GET …/speech` ngắt khi im 60 giây. `transcribe` tối đa 90 giây, các route khác của Copilot (gồm `speak`) tối đa 30 giây. [Envoy][envoy]

| API | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `POST /api/v1/copilot/chat` | [`chat`][routes45] | Danh tính gateway, hộ hiện hành, đồng ý `wappi` | `CopilotProvider` qua BFF chat |
| `GET /api/v1/copilot/conversations` | [`conversations`][routes75] | Danh tính gateway và hộ hiện hành | Lịch sử qua BFF danh sách |
| `GET /api/v1/copilot/conversations/{conversation_id}` | [`conversation`][routes85] | Danh tính gateway và hộ hiện hành | Lịch sử qua BFF mở hội thoại |
| `PATCH /api/v1/copilot/conversations/{conversation_id}` | [`update_conversation`][routes99] | Danh tính gateway và hộ hiện hành | Menu hội thoại qua `updateConversationAction` |
| `DELETE /api/v1/copilot/conversations` | [`delete_all_conversations`][routes113] | Danh tính gateway và hộ hiện hành | Cài đặt quyền riêng tư qua `deleteConversationsAction` |
| `DELETE /api/v1/copilot/conversations/{conversation_id}` | [`delete_conversation`][routes123] | Danh tính gateway và hộ hiện hành | Menu hội thoại qua BFF xóa |
| `PUT /api/v1/copilot/messages/{message_id}/feedback` | [`feedback`][routes132] | Danh tính gateway và hộ hiện hành | `AssistantMessageView` qua `rateAnswerAction` |
| `POST /api/v1/copilot/voice/transcribe` | [`transcribe`][routes167] | Như chat, hạn mức 60 lượt/phút | `CopilotComposer` (đọc chính tả), `VoiceMode` qua BFF |
| `POST /api/v1/copilot/voice/speak` | [`speak`][routes206] | Như chat, hạn mức 60 lượt/phút | `VoiceMode` qua `liveSpeech` và BFF |
| `GET /api/v1/copilot/messages/{message_id}/speech` | [`speech`][routes248] | Như chat, hạn mức chỉ khi chưa có bản lưu | `SpeakButton` trong `AssistantMessageView`, `VoiceMode` khi không đọc trực tiếp |
| `GET /api/v1/health` | [`health`][healthr] | Công khai tại service | không có UI, healthcheck |
| `GET /api/v1/internal/outbound` | [`read_outbound`][internalr] | `X-Service-Key` | không có UI trực tiếp, Account tổng hợp cho cài đặt quyền riêng tư |
| `POST /api/v1/internal/users/{user_id}/erase` | [`erase`][internalr] | `X-Service-Key` | không có UI trực tiếp, Account điều phối xóa |

### BFF Dashboard

Mọi handler kiểm `account:view`.

| API | Handler | Hành vi |
|---|---|---|
| `POST /api/copilot/chat` | [Chat][bffchat] | Thân tối đa 16.384 byte, schema riêng và chuyển tiếp SSE. |
| `GET /api/copilot/consents` | [Đồng ý][bffconsents] | Đọc đồng ý khi mở Wappi, chạy song song với lịch sử. |
| `GET /api/copilot/conversations` | [Danh sách][bffconvs] | Lịch sử cho `CopilotProvider`. |
| `GET`, `DELETE /api/copilot/conversations/{id}` | [Một hội thoại][bffconv] | Kiểm UUID. GET kèm trạng thái watch. DELETE xóa một hội thoại. |
| `POST /api/copilot/voice/transcribe` | [Chuyển lời nói][bffvoice] | Chuyển tiếp thân âm thanh, tối đa 4 MiB. |
| `POST /api/copilot/voice/speak` | [Đọc từng phần][bffspeak] | Thân tối đa 16.384 byte, `text` 1–1.500, `lang`. Trả MP3, hủy yêu cầu thì backend ngừng đọc. |
| `GET /api/copilot/voice/speech` | [Đọc câu trả lời][bffspeech] | Kiểm UUID tin nhắn và ngôn ngữ. Trả MP3. |

## Màn hình

1 `page.tsx`. Panel và các hộp thoại nằm trong Dashboard, không có route riêng.

| Mã | Route và file | Component chính | Hành động, trạng thái, thành phần con |
|---|---|---|---|
| 07-MH-01 | `/dashboard/copilot`, `/en/dashboard/copilot`. [Page][page] · [Layout][layout] | [CopilotWorkspace][workspace], [CopilotThread][thread], [CopilotProvider][provider] | Kiểm `account:view`. Tạo, tìm kiếm, mở, đổi tên, ghim và xóa hội thoại. Lịch sử tải riêng, có nút thử lại khi lỗi. Hội thoại rỗng có câu hỏi gợi ý. Khi gửi, UI hiện tiến trình, cho dừng, báo lỗi theo mã (`consent_required`, `copilot_unavailable`, `copilot_rate_limited`, `conversation_not_found`, phiên hết hạn) hoặc thử lại khi tải hội thoại lỗi. Tin trả lời có nguồn, thông tin gửi ra, truy vấn, widget, câu hỏi gợi ý, nút đánh giá và nút đọc to (bấm lần hai để dừng). [Sheet lịch sử][workspace] trên màn hẹp, menu hội thoại, [hộp thoại đồng ý][consent] và lựa chọn chia sẻ khi đánh giá xấu. Ô nhập có nút micro đọc chính tả vào ô (lỗi: bị chặn, tạm không có giọng nói, ghi âm quá dài, lỗi khác) và nút sóng âm vào [chế độ giọng nói][voicemode]. Demo dùng cùng giao diện, Core chặn ghi theo dõi. |

| Bề mặt con | Vị trí | Hành vi |
|---|---|---|
| Panel Wappi | [Layout Dashboard][layout] · [Layout các trang][pages] · [CopilotPanel][panel] | Mở bằng nút Wappi hoặc Ctrl/Cmd+J. Escape đóng. Chuyển sang trang Copilot giữ hội thoại hiện tại. Gợi ý theo trang đang xem. |
| Nhập và phát âm | [CopilotComposer][composer] · [VoiceMode][voicemode] · [CopilotMessage][message] | Nhập chữ, đọc chính tả, chế độ giọng nói liên tục, đọc to từng câu trả lời. |
| Quyền riêng tư | [SentOutside][sentoutside] · [ChatHistory][chathistory] · [DeleteData][deletedata] | Xem dữ liệu gửi ra, đổi lựa chọn đồng ý, mức chi tiết và xóa toàn bộ hội thoại ở hộ hiện hành. |

## Mobile

| Mã | WattPrint Expo |
|---|---|
| 07-MH-01, 07-NV-01 đến 07-NV-06, 07-NV-10 đến 07-NV-12 | Thiếu route, panel, chat, lịch sử, widget, đánh giá, màn đồng ý Wappi và giọng nói. Chưa thấy client hay mock Copilot. [Routes Expo][expoapp] · [Features Expo][expofeat] |
| 07-NV-07 | Luồng xóa tự động thuộc backend. Expo chưa có điều khiển xóa lịch sử Copilot. [Routes Expo][expoapp] · [Consumer][consumers] |
| 07-NV-08, 07-NV-09 | Tác vụ nạp tài liệu và kiểm tra dịch vụ không có màn. [Script][ingest] · [Health][health] |

## Điểm lệch

| Mã | Quan sát |
|---|---|
| 07-NV-05 | Mục đích `voice` còn trong `PURPOSES` của backend và schema web nhưng không có công tắc và không bị kiểm tra. Cả ba API giọng nói chỉ cần `wappi`. [Outbound][outboundlib] · [Schema web][webschemas] |
| 07-NV-06 | Giới hạn bản ghi khác nhau: web chặn 4 MiB (sau khi đổi WAV, khoảng 2 phút), backend cho 10 MiB. Hạn mức 60 lượt/phút đếm trong bộ nhớ từng tiến trình, nhiều tiến trình thì mỗi tiến trình đếm riêng. Envoy không có route riêng cho `speak`, áp mức 30 giây chung. [Giọng nói web][voiceweb] · [API][routes] · [Envoy][envoy] |
| 07-NV-03 | Tab Wappi trên landing là ảnh, còn ba câu thử công khai phát lại nội dung tĩnh. Xem [09. Công khai](../09-cong-khai-landing/README.md). |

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
[routes45]: ../../../services/copilot/copilot_service/routes/copilot.py#L45
[routes75]: ../../../services/copilot/copilot_service/routes/copilot.py#L75
[routes85]: ../../../services/copilot/copilot_service/routes/copilot.py#L85
[routes99]: ../../../services/copilot/copilot_service/routes/copilot.py#L99
[routes113]: ../../../services/copilot/copilot_service/routes/copilot.py#L113
[routes123]: ../../../services/copilot/copilot_service/routes/copilot.py#L123
[routes132]: ../../../services/copilot/copilot_service/routes/copilot.py#L132
[routes167]: ../../../services/copilot/copilot_service/routes/copilot.py#L167
[routes206]: ../../../services/copilot/copilot_service/routes/copilot.py#L206
[routes248]: ../../../services/copilot/copilot_service/routes/copilot.py#L248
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
[webschemas]: ../../../../wattprint-nextjs/apps/dashboard/features/copilot/schemas.ts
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
[chathistory]: ../../../../wattprint-nextjs/packages/ui/src/components/hairline/chat-history.tsx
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
[expoapp]: ../../../../wattprint-expo/src/app
[expofeat]: ../../../../wattprint-expo/src/features
