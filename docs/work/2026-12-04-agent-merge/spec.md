# Spec: text2sql là service thứ năm của wattprint-fastapi

Intent: [intent.md](intent.md). Trạng thái: **chủ repo đã duyệt (2026-12-04)** phần "Đồng bộ với các service" (thêm sau lần duyệt đầu, theo yêu cầu "đồng bộ hoàn toàn").

## Cấu trúc đích

Vỏ service theo `copilot` và `account`; bên trong theo `modules/` của `core` vì còn 7 nghiệp vụ sau khi dọn.

```
services/text2sql/
  Dockerfile  README.md  alembic.ini  alembic/  scripts/  tests/
  text2sql_service/
    main.py  settings.py  database.py  dependencies.py  worker.py  analytics_setup.py
    charts/                   từ backend/common/charts
    agent/                    từ backend/agent_package
    modules/<module>/         api.py  dependencies.py  models/ repositories/ routes/ schemas/ services/ utils/
```

## Yêu cầu

| ID | Yêu cầu |
|---|---|
| R1 | Route còn giữ không đổi đường dẫn, mã trạng thái và dữ liệu trả về. Khác biệt cho phép: route của module đã bỏ, `title`, `version`, `/api/v1/health` mới, trường `code` trong lỗi |
| R2 | Module chỉ import module khác qua `api.py`; `check_boundaries.py` và `check_ownership.py` kiểm cả `services/text2sql` |
| R3 | `text2sql-db` (PostgreSQL 18, như các database khác), `qdrant`, container `text2sql` và `text2sql-worker` trong `docker-compose.yml` |
| R4 | Cổng trong container 11093; copilot và core gọi `http://text2sql:11093`; worker kéo `http://api:11093`; không đi qua Envoy; cổng quản trị chỉ bind `127.0.0.1:11101` |
| R5 | Thư viện của text2sql nằm trong dependency group `text2sql`; image service khác không cài thêm gói |
| R6 | Tên biến theo quy ước chung (`TEXT2SQL_DB_PASSWORD`, `TEXT2SQL_APP_PASSWORD`; service chạy bằng role chỉ ghi dòng như `account_app`) |
| R7 | Một CI, một `verify`, một bộ quy tắc ở `.claude/` |
| R8 | Chạy y như trước: bảng đối chiếu hành vi (Task 0) cho cùng kết quả |
| R9 | Khi nghiệm thu không còn: ngoại lệ lint riêng, alias import cũ, `host.docker.internal`, file compose phụ, CORS, mã hoặc biến không ai dùng |
| R10 | Sau khi nghiệm thu: không còn `.git` hay thư mục `wattprint-agent` |

## Đồng bộ với các service

| Hiện ở agent | Đích |
|---|---|
| SQLAlchemy đồng bộ, `psycopg` | Async, `asyncpg`, gồm cả SQL chạy trên bản đọc và checkpoint |
| `Base`, `BaseModel`, `BaseRepository` riêng | `wattprint_common.base_model`, `base_repository`. Cột `updated_at` giữ bằng mixin trong service |
| Bảng không tiền tố | `tb_`, id `uuidv7()` |
| Nhiều revision theo module | Một baseline mới (không có dữ liệu cần giữ); revision cũ không chuyển sang |
| `core/setting.py` (`config`), `core/security.py` | `settings.py` (`settings`), `dependencies.py` |
| `{detail}` | `wattprint_common.exceptions`: `{detail, code}`, giữ mã trạng thái và câu |
| Bản sao kiểm claim | `wattprint_common.claims.verify` (chuỗi `home_id` đổi sang UUID, sai thì từ chối) |
| Hai bản `analytics_contract.json` | Một bản ở `tests/contract/` |
| Không có request id | `RequestIdMiddleware`, `install_logging` |
| `httpx` tự viết khi kéo `/internal/export` | `wattprint_common.http.ServiceClient` |
| Dòng 120 ký tự, cấm docstring, `check_conventions.py` | Ruff chung; bỏ script, giữ luật "`agent/` không import `modules/`" trong `check_boundaries.py` |
| `unittest` | `pytest` theo `testpaths` chung |

Không dùng `identity`, `outbound`, `events`: text2sql chỉ nhận gọi nội bộ, có hàng đợi riêng, và copilot đã ghi `outbound` trước khi gọi.

## Dọn

| Bỏ | Ghi chú |
|---|---|
| `frontend/` | Đã làm 04/12/2026 |
| `simulation/`, `warehouse-db`, `airflow`, `python-dotenv` | Không ai import |
| `data_lineage` | text2sql không import |
| Đồng bộ Superset, `SUPERSET_*` | Giữ CRUD metric |
| `own_knowledge`, `OWN_KNOWLEDGE_*` | Gỡ khỏi `index_documents.py`, `ingestion_triggers.py` trước |
| `conversation` | Gỡ khỏi `chat_service.py` trước |
| CORS, `FRONTEND_*`, `NEXT_PUBLIC_API_URL` | Không còn client trình duyệt |
| Compose, CI, `.claude/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, `pyproject.toml`, `uv.lock` của agent | Dùng bản của fastapi |

Giữ `business_model`, `glossary_management`, `expert_rule_management`, `metric_management`, `data_dictionary`: là ngữ cảnh của agent.

## Areas of concern

- **"Đồng bộ" ngược với "y như trước".** Đổi sang async chạm gần hết tầng dữ liệu. Vì vậy chuyển nguyên trạng và nghiệm thu trước (Task 2), rồi mới đổi, so lại sau mỗi bước.
- **Tên bảng đổi** kéo theo SQL viết tay, 12 view bản đọc và danh sách bảng được phép của `sql_guard`.
- **Checkpoint.** Đường dẫn module nằm trong allowlist giải mã ở `chat_graph.py`; câu hỏi đang chờ không qua được lần đổi (không có dữ liệu cần giữ).
- **Phiên bản thư viện.** `uv lock` chung có thể nâng gói của service khác.
- **Bảo mật.** Rủi ro đã biết trong README của agent đi theo sang.

## Ngoài phạm vi

Đổi prompt hay model, cắt các module ngữ cảnh, thêm tính năng.
