# M5: tách database (lane L)

Record: docs/system/architecture/target.md M5. Duyệt: chủ repo ủy quyền quyết định (2026-12-03).

## Mục tiêu
account và copilot có database riêng; energy giữ DB `db`; notification đã tách. Không service nào cầm đăng nhập DB của service khác (ngoại lệ đến M6: text2sql đọc `copilot_ro`). Dữ liệu cũ được chép, không xóa.

## Hiện trạng (đọc từ code, 2026-12-03)
- account, copilot, core và worker dùng chung một DB bằng superuser (`docker-compose.yml`); một cây alembic ở `services/core`.
- Baseline ownership fk 1, sql 1: cả hai do bản đồ gán sai (`privacy.py` gán cho account; `tb_idempotency` gán cho energy).
- 5 FK thật energy -> `tb_users` sẽ chặn ghi sau khi cắt: tb_watch, tb_alert_feedback, tb_savings_plan, tb_suggestion_feedback, tb_outbound_log (`user_id`).
- Cascade sẽ mất: sổ gửi theo user (energy), lời mời của nhà đã xóa (account `_forget`).
- Account đọc `tb_outbound_log` từ DB chung; energy, copilot chưa có `GET /internal/outbound`.
- account, copilot cùng đọc env `DATABASE_URL`; `COPILOT_DATABASE_URL` đã là role copilot_ro.

## Yêu cầu
- R1 ownership 0/0/0 (sửa bản đồ; bảng hạ tầng tb_idempotency/tb_outbox/tb_processed_message không gán chủ).
- R2 revision mới bỏ đúng 5 FK; downgrade thêm lại `NOT VALID`; test: không FK chéo từ bảng energy.
- R3 energy erase xóa `tb_outbound_log` của user; account `_forget` xóa lời mời của nhà khi owner_alone.
- R4 cây alembic riêng cho account và copilot, một revision gốc, không FK chéo; test so schema với DB test của core. Account: tb_users, tb_consent, tb_home_member, tb_home_invite, tb_deletion_saga, tb_guest_provision, tb_outbox, tb_processed_message. Copilot: schema ai, vector, unaccent, immutable_unaccent, ai_conversation, ai_message, ai_speech, ai_tool_call, tb_document, tb_chunk, tb_outbound_log, tb_outbox, tb_processed_message, tb_idempotency.
- R5 env `ACCOUNT_DATABASE_URL`, `COPILOT_SERVICE_DATABASE_URL`, alias về `DATABASE_URL` trước khi cắt.
- R6 `GET /internal/outbound` ở energy và copilot; account ghép 3 nguồn, nguồn vắng nêu trong `X-Missing-Services`.
- R7 `services/core/scripts/split_db.py` (COPY text của asyncpg): từ chối đích đã có dữ liệu hoặc còn outbox account/copilot chưa phát; đối chiếu số dòng; báo mồ côi; `--check` chỉ đọc. Không chép tb_outbox và lịch sử tb_outbound_log.
- R8 compose thêm account-db, copilot-db, mật khẩu riêng; Dockerfile chạy alembic riêng; không đụng volume và bảng cũ.
- R9 test theo DB (`account_test`, `copilot_test` cùng server DB test).
- R10 script seed và eval dùng URL riêng, thiếu thì rơi về `DATABASE_URL`.
- R11 health cho insight, nilm, replay; mọi container healthy.
- R12 docs, rule card, debt; đề xuất approve/riskyPaths cho `services/*/alembic/versions/**`.

## Areas of concern
- Cửa sổ cắt: account, copilot dừng vài phút; rollback mất dữ liệu đã ghi vào DB mới.
- Tên constraint của 5 FK phải đọc từ pg_constraint.
- `pyproject.toml` nằm trong image api: sửa exclude phải build lại.
- View `copilot_ro` có thể tham chiếu bảng account (cần test quét pg_views).
- Chưa kiểm: tag pgvector:pg18; agent text2sql có đọc `ai.fact_*`; số dòng mồ côi trong dev DB.
