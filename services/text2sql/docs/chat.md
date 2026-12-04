# Chat

`POST /api/v1/text2sql/chat` trả JSON; `POST /api/v1/text2sql/chat/stream` trả cùng kết quả qua SSE.

| Trường vào | Ghi chú |
|---|---|
| `connection_id`, `question` | Bắt buộc; câu hỏi 1..2000 ký tự. Trường lạ bị 422 |
| `chat_history` | Tối đa 50 lượt `{question, answer}`; dịch vụ không lưu hội thoại |
| `claim` | Phạm vi nhà ([read-copy.md](read-copy.md)); khi có, `user_id` trong body bị bỏ |
| `resume_id` | Trả lời cho câu hỏi lại |

Trả ra: `status` (`answered` hoặc `needs_clarification`), `answer`, `answers[]` (mỗi câu đơn: các bước, bảng, biểu đồ),
`preprocess`, `history_answer`, `clarification_question`, `clarification_options`, `resume_id`, `resume_expires_at`.

## Luồng

```mermaid
flowchart LR
  P[preprocess<br/>viết lại, tách câu] --> D[dispatch]
  D --> A[answer_question<br/>agent gọi công cụ] --> D
  D --> C[clarify<br/>dừng, hỏi lại] --> D
  D --> S[synthesize]
```

Agent tra metric, bảng, quy tắc, giá trị cột, rồi chạy `query_metric` hoặc `run_sql`. Giới hạn mặc định:
12 bước, truy vấn 15 giây, 200 dòng, đưa cho LLM 50 dòng. SQL lỗi thì agent tự sửa, không làm hỏng request.

## Stream

Sự kiện: `preprocess`, `question_started`, `tool_started`, `tool`, `synthesize_started`, `answer_delta`,
`answer_reset`, `clarification`, `done`, `error`. Lỗi sau khi stream đã bắt đầu là event `error`.

## Hỏi lại

Agent chỉ hỏi lại khi không có cách hiểu hợp lý (tối đa 2 lần mỗi câu). Graph dừng và lưu checkpoint trong
`technical.tb_text2sql_chat_checkpoints`, hạn `TEXT2SQL_CLARIFICATION_TTL_MINUTES` (1440). Request sau gửi `resume_id`
cùng câu trả lời; mỗi `resume_id` dùng một lần. Muốn hỏi câu khác thì không gửi `resume_id`.

## Che dữ liệu cá nhân

Dòng kết quả được `PiiMasker` thay bằng `<TYPE_n>` ngay sau khi chạy SQL, trước khi tới LLM, bước và checkpoint.
Chỉ kết quả trả cho người dùng được thay lại. Cột đánh dấu `contains_pii` bị che nguyên giá trị.
Phạm vi nhận diện: [README](../README.md#rủi-ro-bảo-mật-đã-biết).

## SQL được phép

`sql_guard.validate_select`: đúng một `SELECT` (cho phép `WITH`, `UNION`), không ghi, không lock, chặn hàm hệ thống,
chỉ bảng thuộc connection. Phiên kết nối cũng đặt `default_transaction_read_only`.

## Lỗi

Dạng `{detail, code}`.

| HTTP | Khi nào |
|---|---|
| 400 | Connection tạm dừng |
| 401 | Thiếu hoặc sai khóa; claim sai hoặc hết hạn |
| 404 | Không có connection; `resume_id` không còn, đã dùng hoặc của người khác |
| 422 | Request sai dạng |
| 503 | LLM, embedding, Qdrant hoặc database không dùng được |

Route khác: `GET /text2sql/chart-types`, `POST /text2sql/charts/validate`.
