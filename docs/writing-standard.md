# Quy chuẩn viết tài liệu

Áp dụng cho mọi tài liệu, README, báo cáo, slide, commit và mô tả PR của WattPrint. Bản này giống nhau ở cả bốn repo (`wattprint-fastapi`, `wattprint-nextjs`, `wattprint-expo`, `wattprint-video`). Sửa một nơi thì sửa cả bốn.

## Cách làm

1. Viết bằng kỹ năng `technical-writing`, rồi rà bằng kỹ năng `unslop`.
2. Đối chiếu danh sách dấu hiệu "văn AI" bên dưới. Gặp thì viết lại.
3. Mọi câu về hệ thống phải lấy từ mã hoặc từ dịch vụ đang chạy. Không suy đoán, không chép từ tài liệu cũ.
4. Chỉ giữ bản mới nhất. Bản cũ xóa, không để cạnh bản mới.

## Độ dài và cách trình bày

- Ngắn gọn nhưng không cụt. Đủ để người đọc hiểu và làm theo mà không phải hỏi lại.
- Chỉ viết thông tin cần thiết, hữu ích, hoặc bổ trợ trực tiếp cho thông tin chính. Thông tin chỉ "có cũng được" thì bỏ.
- Ưu tiên minh họa thay cho đoạn văn dài. Chọn theo loại thông tin:

| Thông tin | Dùng |
|---|---|
| Kiến trúc, luồng, trình tự, quan hệ dữ liệu, trạng thái | Sơ đồ làm bằng kỹ năng `diagram-design`, theo đúng mọi yêu cầu của kỹ năng (không dùng Mermaid) |
| So sánh, danh mục, số liệu, ánh xạ yêu cầu với bằng chứng | Bảng Markdown |
| Lệnh, mã, cấu trúc thư mục | Khối mã |
| Cảnh báo, ghi chú ngắn | Khối trích dẫn |

- Một ý chính mỗi hình hoặc bảng. Hình và bảng có câu dẫn và chú thích, không thay cho kết luận.
- Báo cáo nộp là tiếng nói của nhóm, không phải bản trả lời của trợ lý. Viết như nhóm trình bày việc mình làm ("nhóm chọn", "nhóm đo"). Không để lại ghi chú của người soạn: "chờ chốt", "cần xác nhận", "sẽ bổ sung", dòng chỉ cách chạy lại script, ngày "đã đọc" tài liệu, ký hiệu quyết định nội bộ (D12), đường dẫn tới tệp ghi chú làm việc, hay câu mở đầu kiểu "đáp ứng mục x của đề". Việc còn dở ghi thành hạn chế hoặc hướng phát triển, bằng giọng của nhóm.
- Trung thực không có nghĩa là tự hạ thấp sản phẩm. Trình bày việc đã làm bằng giọng tự tin: nêu quyết định và lý do, không rải lời xin lỗi hay "chỉ", "chưa đủ", "yếu" vào từng câu. Một lựa chọn có chủ đích (không dùng `loading.tsx` vì mỗi ô có `<Suspense>` riêng) viết như một quyết định thiết kế, không phải một thiếu sót. Giới hạn thật gom vào phần hạn chế và hướng phát triển, nói ngắn, kèm hướng xử lý; không đưa lên slide chính điểm yếu chỉ để chờ bị hỏi.

## Quy tắc câu chữ

- Một câu một ý. Câu dài hơn khoảng 25 từ thì tách.
- Dùng câu chủ động và gọi tên người hoặc thành phần làm việc đó.
- Một tên cho một thứ. Đã gọi `account` thì không đổi thành "dịch vụ tài khoản" ở đoạn sau.
- Viết đủ chủ ngữ và động từ. Mũi tên và chữ viết tắt phải được viết ra thành lời.
- Dùng từ thường: "dùng", không phải "tận dụng" hay "khai thác tối đa".
- Không dùng gạch ngang, ngoặc đơn hoặc dấu hai chấm để nối ý giữa câu. Dùng dấu chấm hoặc dấu phẩy.
- Dấu hai chấm chỉ đứng trước danh sách hoặc ví dụ.
- Tiêu đề viết hoa chữ đầu câu. Không biểu tượng cảm xúc. Không in đậm tên riêng hay chữ viết tắt cho đẹp.
- Không chèn câu xã giao ("hy vọng hữu ích", "cứ hỏi nếu cần").
- Tối đa một từ rào đón ("có thể") mỗi đoạn.
- Không ép ý thành ba mục. Không mở bằng lời khen hoặc đồng tình.

## Dấu hiệu "văn AI" cần tránh

Rút từ mục Content của trang Wikipedia "Signs of AI writing" (https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing#Content), diễn đạt lại.

| Dấu hiệu | Ví dụ cần tránh | Viết thay bằng |
|---|---|---|
| Đề cao ý nghĩa, di sản, xu hướng lớn | "đóng vai trò then chốt trong chuyển đổi số" | Nói hệ thống làm gì và đo được gì |
| Gắn chủ đề vào các cuộc tranh luận rộng mà nó không tham gia | "góp phần vào cuộc thảo luận về năng lượng bền vững" | Bỏ câu |
| Chứng minh độ nổi tiếng bằng danh sách báo chí hoặc nguồn | "được nhiều đơn vị ghi nhận" | Nêu một nguồn cụ thể hoặc bỏ |
| Nhấn mạnh sự hiện diện trực tuyến | "có mặt mạnh mẽ trên mạng xã hội" | Bỏ |
| Phân tích nông bằng cụm động từ cuối câu | ", qua đó nâng cao trải nghiệm" | Kết câu ở sự việc, hoặc nêu con số |
| Quan hệ mơ hồ: "liên quan", "gắn với" | "module A liên quan đến module B" | Nói rõ A gọi B, B ghi vào bảng nào |
| Nguồn ẩn danh, khái quát hóa ý kiến | "nhiều chuyên gia cho rằng" | Nêu tên nguồn hoặc xóa |
| Đoạn kết khuôn mẫu "thách thức và triển vọng" | "dù còn thách thức, tương lai rất hứa hẹn" | Liệt kê hạn chế thật và việc sẽ làm |
| Mục "Giải thưởng và ghi nhận" tự thêm | Mục không có nguồn | Bỏ, trừ khi có minh chứng |

## Kiểm nhanh trước khi nộp

- Có câu nào đặt vào dự án khác vẫn đúng không? Nếu có, câu đó chưa nói gì cụ thể. Sửa hoặc bỏ.
- Mỗi con số có nguồn là một lệnh hoặc một tệp không?
- Có cụm nào ở bảng trên không?
