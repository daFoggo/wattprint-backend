# text2sql

Dịch vụ hỏi đáp dữ liệu: câu hỏi tiếng Việt → SQL chỉ đọc trên database nguồn → câu trả lời, bảng, biểu đồ.
Quy tắc: chỉ import `wattprint_common` và `text2sql_service`, không bao giờ `app.*`.

Chỉ gọi được trong mạng compose (copilot và api gọi `http://text2sql:11093`), Envoy không route tới.

```mermaid
flowchart LR
  C[copilot / api] -->|X-Service-Key + claim| T[text2sql :11093]
  T --> DB[(text2sql-db<br/>cấu hình, ngữ nghĩa, bản sao đọc)]
  T --> Q[(Qdrant)]
  T --> L[OpenRouter]
  T -->|chỉ đọc, qua sql_guard| S[(database nguồn)]
  W[text2sql-worker] --> Q
  W --> DB
  W -->|GET /internal/export| A[api]
```

Với Wattprint, database nguồn là bản sao đọc `copilot_ro` nằm ngay trong `text2sql-db`.

| Trang | Nội dung |
|---|---|
| [docs/chat.md](docs/chat.md) | API chat, stream, hỏi lại, che PII, lỗi |
| [docs/read-copy.md](docs/read-copy.md) | Bản sao đọc dữ liệu Wattprint và claim phạm vi |
| [docs/ingestion.md](docs/ingestion.md) | Index ngữ nghĩa vào Qdrant, worker, retrieve |

## Cấu trúc

`text2sql_service/`: `modules/` (database_connection, data_dictionary, business_model, metric_management,
glossary_management, expert_rule_management, text2sql), `agent/` (vòng gọi công cụ và prompt, không import `modules`),
`worker.py`, `analytics_setup.py`. Migration ở `alembic/`, chạy khi container khởi động.

## Chạy

Chạy cùng stack ở gốc repo (`docker compose up -d`). Cổng quản trị chỉ mở trên host:
`127.0.0.1:21101` (`TEXT2SQL_ADMIN_PORT`). Mọi route đòi `X-Service-Key: $TEXT2SQL_SERVICE_KEY`, trừ `GET /api/v1/health`;
khóa rỗng thì dịch vụ không khởi động (trừ khi `ALLOW_INSECURE_DEV=1`). Danh sách route: `/openapi.json`, `/docs`.

Nối với Wattprint, một lần sau khi stack lên:

```bash
docker compose exec text2sql python -m text2sql_service.analytics_setup
# xếp job index, in ra TEXT2SQL_CONNECTION_ID=...  -> ghi vào .env, rồi:
docker compose up -d api copilot
```

## Lỗi: khuôn riêng có chủ ý

`main.py:66-75` đăng ký hai handler đè lên handler chung của `wattprint_common`: lỗi validate trả 422 với thân cố định `{"detail": "Dữ liệu yêu cầu không hợp lệ.", "code": "validation_error"}` (không có danh sách `loc`/`msg` như bốn service còn lại), lỗi không lường trước trả 500 `{"detail": "Đã xảy ra lỗi hệ thống.", "code": "internal_error"}`. Lý do: dịch vụ chỉ nhận lời gọi nội bộ và luật client-safe ([.claude/rules/text2sql.md](../../.claude/rules/text2sql.md)) cấm lộ SQL, URI hay mật khẩu trong thông báo lỗi. Hai handler không ghi log lỗi gốc (`main.py:66-75`). Thiếu hoặc sai `X-Service-Key` vẫn là 401, không đổi. Mọi route khai 401, 503 và 422 trong OpenAPI (`main.py:42-45`).

## Biến môi trường

Danh sách đầy đủ và mặc định: `text2sql_service/settings.py`.

| Biến | Việc |
|---|---|
| `TEXT2SQL_SERVICE_KEY` | Khóa gọi dịch vụ, cũng là khóa ký claim |
| `CONNECTION_ENCRYPTION_KEY` | Khóa Fernet mã hóa URI database nguồn; mất khóa thì phải đăng ký lại connection |
| `TEXT2SQL_DB_PASSWORD`, `TEXT2SQL_APP_PASSWORD` | Chủ database (migration) và role chạy `text2sql_app` |
| `ANALYTICS_RO_PASSWORD` | Role `analytics_ro` đọc bản sao |
| `TEXT2SQL_EXPORT_KEY` | Khóa worker dùng để kéo dữ liệu từ api |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_FALLBACK_MODEL` | LLM và embedding |

## Test

```bash
uv run --group text2sql pytest services/text2sql/tests   # LLM giả, SQLite
```

Nhóm `text2sql` xung đột với `nilm`; không có nhóm này thì pytest bỏ qua cả thư mục. Test Qdrant và bản sao đọc chỉ
chạy khi có `QDRANT_TEST_URL` và `ANALYTICS_TEST_DATABASE_URL` (database tạm đã `alembic upgrade head`); CI đặt cả hai.

## Rủi ro bảo mật đã biết

| Rủi ro | Chỗ trong code |
|---|---|
| `POST /database-connections/test` nhận mọi host, cổng: kẻ có khóa dò được cổng mở | `connection_service.py` |
| PII chỉ nhận theo giá trị: email, điện thoại, thẻ, IBAN, IP. CCCD, mã số thuế, số tài khoản cần tên cột gợi ý; không nhận tên, địa chỉ | `pii_masker.py` |
| `sql_guard` không chặn `version()`, `current_user`, `generate_series` rất lớn; chỉ timeout giới hạn | `sql_guard.py` |
| Qdrant không có API key; cổng không mở ra host | `docker-compose.yml` |
