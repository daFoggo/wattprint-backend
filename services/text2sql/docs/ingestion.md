# Ingestion và retrieve

Ngữ nghĩa của một connection được embed vào Qdrant theo 5 topic: `table`, `column`, `metric`, `glossary`, `expert_rule`.

```mermaid
flowchart LR
  E[Sửa metric, từ điển,<br/>glossary, quy tắc, metadata] -->|trigger after_flush| J[(technical.tb_text2sql_ingestion_jobs)]
  M[POST /ingestion/jobs] --> J
  P[Chu kỳ theo topic] --> J
  J -->|SKIP LOCKED| W[text2sql-worker] --> Q[(Qdrant)]
```

| API | Việc |
|---|---|
| `POST /api/v1/ingestion/jobs` | Xếp job (202) |
| `GET /api/v1/ingestion/jobs` | Xem job; lọc `connection_id`, `status`, `limit` |
| `POST /api/v1/ingestion/sync` | Index ngay trong request |
| `POST /api/v1/retrieve` | `connection_id`, `question`, `k` 1..10 → metric ứng viên |

| Worker (`python -m text2sql_service.worker`) | Mặc định |
|---|---|
| Chu kỳ (`TEXT2SQL_TOPIC_INTERVALS`, tối thiểu 30 giây) | table, column 900 giây; còn lại 300 giây |
| Số job song song | 4, chung với việc kéo bản sao đọc |
| Thử lại | 3 lần, giãn dần 30 giây đến 15 phút |
| Timeout một job / giữ lịch sử | 900 giây / 7 ngày |

Mỗi connection và topic chỉ có một job đang chờ (unique index một phần).

Giới hạn: xóa connection không xóa điểm của nó trong Qdrant; bảng và cột bị xóa bằng `DELETE` hàng loạt không kích
trigger, nên chỉ được dọn ở lượt index kế tiếp của connection.
