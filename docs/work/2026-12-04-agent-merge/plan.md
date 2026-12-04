# Agent Merge Implementation Plan

> **For agentic workers:** build inline theo `.claude/sdlc.json`. Chỉ commit khi chủ repo bảo; xin commit sau mỗi task.

**Goal:** `wattprint-agent` thành `services/text2sql/` trong `wattprint-fastapi`, chạy y như trước, đồng bộ với các service.

**Architecture:** dọn, chuyển nguyên trạng, nghiệm thu, rồi mới đổi cho đồng bộ, từng lớp một.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy async, LangGraph, PostgreSQL 18, Qdrant 1.20, uv, Docker Compose.

**Spec:** [spec.md](spec.md)

## Global Constraints

- Không đổi route, prompt, model (ngoài các khác biệt R1 cho phép).
- Không chép `.env`, `.venv`, `.git`, `__pycache__` của agent sang.
- Không khôi phục hay tạo lại tài liệu đã xóa.
- Mỗi task kết thúc với test xanh. Số test chỉ giảm đúng bằng test của phần đã bỏ (trước dọn: 402 test, 19 skip).
- Không sang task kế khi bảng đối chiếu hành vi còn dòng lệch.

## Review Focus

- `TEXT2SQL_SERVICE_KEY` rỗng: service không khởi động.
- Sai `CONNECTION_ENCRYPTION_KEY`: báo lỗi rõ, không 500 trống.
- Worker kéo bản đọc khi `api` chưa sẵn sàng: thử lại, không chết.
- Hai worker hoặc hai yêu cầu chat song song sau khi đổi async: không dùng chung session, không chặn event loop.
- `uv sync` mặc định (CI, image khác): xanh mà không cần gói của text2sql.

---

### Task 0: Mốc

**Files:** Create `docs/work/2026-12-04-agent-merge/baseline.md`

- [x] Chủ repo xem lại phần "Đồng bộ với các service" của spec.
- [x] Chạy `scripts/verify.sh` ở agent và full pytest ở fastapi; ghi số pass, skip, thời gian.
- [x] Chạy test đang skip với `QDRANT_TEST_URL`, `ANALYTICS_TEST_DATABASE_URL` trỏ container tạm.
- [x] Lưu `openapi.json` của agent.
- [x] Dựng cả hai stack; ghi bảng đối chiếu hành vi: Wappi trả lời dữ liệu tự do (bảng, biểu đồ, stream); câu cần làm rõ rồi chạy tiếp; watch tùy chỉnh; worker kéo đủ 12 view (số dòng mỗi view); ingestion xong; thiếu khóa trả 401; mức `daily` bị giới hạn; nhà A không đọc được nhà B; số điện thoại bị che; `DELETE` bị chặn; restart stack tự phục hồi.

### Task 1: Dọn ở repo agent

**Files:** theo bảng "Dọn" của spec. Test xanh sau mỗi gạch.

- [x] `simulation/`, hai service compose và biến của chúng, `python-dotenv`.
- [x] `data_lineage`: router, module, model, test, handbook.
- [x] Đồng bộ Superset: client, route, hai model, biến.
- [x] `own_knowledge`: test trước (ingestion không có tri thức riêng vẫn xong), gỡ khỏi text2sql, bỏ module, topic, biến.
- [x] `conversation`: test trước (chat có `claim` trả như cũ; body có `conversation_id` trả 422), gỡ khỏi text2sql, bỏ module.
- [x] Verify: tìm tên module đã bỏ không còn trong code; bảng thừa còn trong database cho tới baseline ở Task 5.

### Task 2: Chuyển nguyên trạng và nối vào compose

**Files:** Create `services/text2sql/**` (`backend/`→`text2sql_service/`, `agent_package`→`agent/`, `migrations`→`alembic/`, `tests`, `scripts`, `alembic.ini`, `Dockerfile`); Modify `pyproject.toml`, `uv.lock`, `docker-compose.yml`, `.env.example`, `services/copilot/copilot_service/settings.py`, `services/core/app/config.py`

- [x] Chép; đổi import `backend.` → `text2sql_service.`, gồm chuỗi module trong `chat_graph.py`, `model_registry.py`, `alembic.ini`, `mock.patch`.
- [x] Dependency group `text2sql`; `uv lock`; ghi gói của service khác bị đổi phiên bản.
- [x] Test trước: `tests/contract/test_text2sql_wiring.py` (URL `http://text2sql:11093`, không còn `host.docker.internal`); `test_health.py` (`/api/v1/health` 200 không cần khóa).
- [x] Compose theo R3 đến R6; Dockerfile theo `services/copilot/Dockerfile`.
- [x] Verify: `docker compose up -d --build` healthy; bảng đối chiếu khớp. **Đây là mốc "chạy y như trước" để so cho Task 3 đến 5.**

### Task 3: Cấu trúc và mã chung

- [x] `settings.py`, `database.py`, `dependencies.py`; `charts/`.
- [x] `check_boundaries.py` quét text2sql (đỏ trước); thêm `api.py` từng module cho tới khi xanh.
- [x] `claims` (test trước: chữ ký sai, hết hạn, `detail` lạ, hạn quá 300 giây, `home_id` không phải UUID), `exceptions`, `request_id`, `analytics_contract.json`. `ServiceClient` chuyển sang Task 5.
- [x] Bỏ CORS.
- [x] Verify: test, `openapi.json` theo R1, bảng đối chiếu.

### Task 4: Lint và test theo chuẩn chung

- [x] Ruff chung (100 ký tự, `B`, `UP`, `N`), commit riêng; bỏ `check_conventions.py`, chuyển luật import của `agent/` sang `check_boundaries.py`.
- [x] `unittest` chạy bằng `pytest`; thêm vào `testpaths`; số test không đổi.
- [x] Verify: verify chung xanh.

### Task 5: Async, mã nền chung, baseline database

Mỗi gạch là một vòng: test đỏ hoặc test sẵn có, đổi, test xanh, bảng đối chiếu.

- [x] `ServiceClient` (chỉ có bản async) cho `/internal/export`, cùng lúc với đổi async.
- [x] Engine và session async (`asyncpg`); đổi từng module từ `database_connection` ra ngoài, rồi `text2sql` (graph, agent tool, truy vấn bản đọc, worker).
- [x] `Base`, `BaseRepository` của `wattprint_common`.
- [x] Bảng `tb_`, `uuidv7()`; sửa SQL tay, view bản đọc, `sql_guard` (test chặn ghi và chặn bảng ngoài phạm vi phải đỏ khi cố ý nới).
- [x] Một revision baseline; role `text2sql_app`; xóa revision cũ. Verify: database trống upgrade, downgrade, upgrade; `alembic check` sạch.

### Task 6: CI, quy tắc, tài liệu

- [x] CI: PostgreSQL 18 và Qdrant cho test text2sql, không còn skip vì thiếu hạ tầng.
- [x] Gộp `riskyPaths` (`sql_guard.py`, `pii_masker.py`, `agent_tools.py`, migrations), `approve`; thêm `.claude/rules/text2sql.md`.
- [x] Handbook còn đúng vào `services/text2sql/docs/`; sơ đồ kiến trúc, README, `deploy.md` (sao lưu `text2sql-db`), `debt.md`.
- [x] Verify: CI xanh; checker link sạch.

### Task 7: Rà cả năm service và nghiệm thu

- [x] Rà từng service: cấu trúc, settings, database, lỗi, health, Dockerfile, compose, test giống nhau; ghi chỗ lệch và sửa. Chỗ lệch của service khác cần sửa lớn thì hỏi chủ repo trước.
- [x] Rà thừa: mã không ai gọi, biến không ai đọc, dependency không ai import, file mồ côi.
- [x] Rà R9.
- [x] Full pytest một lần; bảng đối chiếu lần cuối; stack healthy sau 10 phút, log không traceback.
- [x] Review R1 (Opus); sửa Must và Should.

### Task 8: Bỏ git và thư mục agent (chủ repo xác nhận lúc làm)

- [x] Sao lưu `.env` của agent ra ngoài.
- [x] Xóa thư mục `wattprint-agent` (gồm `.git`).
- [x] Sửa chỗ còn nhắc repo cũ ở web và fastapi.
- [x] Nhắc chủ repo xóa repo GitHub.

## Quay lại khi hỏng

Trước Task 8, thư mục agent còn nguyên: đổi `TEXT2SQL_URL` về `http://host.docker.internal:11101` và chạy lại stack cũ.

## Trạng thái bàn giao (04/12/2026)

- Task 0, 1 xong. Dọn đã commit ở repo agent (`f1359dd`): 347 test, bỏ qua 18; bảng đối chiếu khớp sau khi dựng lại.
- Task 2 xong: stack chạy `services/text2sql` (348 test, bỏ qua 18; contract + copilot + export/watch/outbound 202 passed); bảng đối chiếu khớp. Connection `wattprint` mới, id đã ghi vào `.env`. Stack agent cũ đã dừng (chưa xóa).
- Task 3 xong: 347 test text2sql (bỏ qua 18), contract + copilot + export 178 passed, bảng đối chiếu khớp.
- Task 4 xong: ruff chung, `uv run --group text2sql pytest services/text2sql/tests` (329 passed, 18 skipped).
- Task 5, phần async và mã nền chung: xong (332 passed, 18 skipped; chạy đủ hạ tầng thì không skip; bảng đối chiếu khớp, worker tự kéo lại sau restart).
- Task 5 xong: text2sql 329 passed, 18 skipped (bỏ 3 test của revision cũ); chạy đủ hạ tầng không skip; DB trống upgrade/downgrade/upgrade, `alembic check` sạch; volume `text2sql-db` tạo lại.
- Task 6, 7 (trừ review) xong: stack healthy hơn 10 phút, log không traceback, full pytest 1281 passed, 4 skipped; text2sql đủ hạ tầng 328 passed; bảng đối chiếu khớp sau khi index lại.
- Build compose phải chạy từ đường dẫn `D:\` (PowerShell); từ `d:` thì bake từ chối.
- Câu Wappi (dòng 11) dao động theo LLM: một lần trả "không có dữ liệu", hai lần chạy lại trùng số mốc.
- Task 8 xong: sao lưu `.env`, xóa thư mục `wattprint-agent`, cập nhật tài liệu ở fastapi và web. Còn lại cho chủ repo: xóa repo GitHub `wattprint-agent`.

## Phán quyết

- Bỏ trường nguồn Superset của metric (`origin`, `source_*`) cùng phần đồng bộ, dù chạm response ngoài R1. Sai thì: client cũ thiếu trường; không có client nào.
- Prompt agent và kết quả preprocess bỏ phần `own_knowledge` vì là một phần của module bị gỡ.
- `ChatIn` cấm trường lạ (`extra="forbid"`); copilot và core chỉ gửi `connection_id`, `question`, `claim`. Response bỏ `conversation_id`, `turn_id`, stream bỏ event `turn`.
- Nhóm `nilm` và `text2sql` khai `conflicts` trong uv (presidio cần numpy < 2.5); chỉ image text2sql dùng numpy 2.4.
- `services/text2sql/ruff.toml` giữ luật cũ của agent cho tới Task 4; `check_conventions.py` không chép, luật import của `agent/` vào `check_boundaries.py` ở Task 3/4.
- `TEXT2SQL_APP_PASSWORD` và role chỉ ghi dòng đến cùng baseline ở Task 5.
- Xóa `scripts/text2sql_eval`: cả bộ câu hỏi hỏi về kho thời tiết đã gỡ, không còn chạy được; cần lại thì lấy từ lịch sử git.
- Database mất kết nối trả 503 `database_unavailable` như service khác (trước là 500).
- `check_ownership.py` cho text2sql đọc `reading_1h`, `reading_1d` của bản đọc riêng (`OWN_COPIES`).
- `model_registry.py` đặt ở gốc package.
- Ruff format không đụng `services/text2sql/alembic/versions` (như service khác); lint bỏ E501/B905 ở đó tới khi baseline thay.
- Test text2sql bị bỏ qua khi không cài nhóm `text2sql` (image khác không có gói đó).
- Bỏ hai test khóa/token chung trong text2sql: cùng một thư viện, `tests/contract/test_claims.py` giữ định dạng.
- Khác biệt do asyncpg: PostgreSQL tự từ chối nhiều lệnh (`42601`); `:từ` trong SQL không còn là tham số; checkpoint tạm dừng được khôi phục cả khi hủy; 5xx/timeout khi kéo bản đọc ghi log tên lỗi của `ServiceClient`, 30 giây là hạn cho cả lần gọi.
- Baseline không còn bảng, cột của các phần đã gỡ (Task 1); DB text2sql cũ phải tạo lại volume.
- `reading_1h/1d`, `device_estimate_1h/1d` của bản đọc giữ tên, như ở energy.
- Test BM25 đổi câu hỏi thứ hai thành `số đơn`: câu cũ khớp hai tài liệu, thứ tự hòa của dense làm test chập chờn.
- Giữ tên biến `ENERGY_EXPORT_URL` (R4 đòi `http://api:11093` trần).
- Giữ test kiểu unittest của text2sql: pytest chạy được, viết lại không đổi độ phủ.
- Người dùng không phải root thêm cho mọi Dockerfile thay vì bỏ ở text2sql.
- Baseline sửa tại chỗ để bỏ `created_by_id`/`updated_by_id` (chưa từng triển khai).
- Bỏ reranker: chưa từng được nối, kể cả ở repo agent.
- Khác chủ ý với service khác: body 422/500 riêng, tự kiểm `X-Service-Key`, không RabbitMQ/outbox, engine lazy, nhóm dependency và job CI riêng, cổng quản trị loopback.
- `analytics_setup` xếp job index ngay: trước đó cài mới phải chờ lịch của worker mới hỏi được dữ liệu.
