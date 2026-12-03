# M6 plan

Build inline, một commit sau mỗi bước. Base: fastapi `fa0f7a7`, agent `dce4aa8`.

| # | Repo | File | Chứng minh | Standards |
|---|---|---|---|---|
| 1 | fastapi | `modules/tools/routes/export.py`, `main.py`, `home/services/home.py`, `tests/analytics_contract.json` | `services/core/tests/test_export.py`: khóa, cột khớp hợp đồng và `copilot_ro`, phân trang, tập xóa | AGENTS.md, rule cards |
| 2 | agent | revision mới trong `migrations/versions/init_text2sql_module/` (schema, view, hàm, role) | test Postgres thật (bỏ qua khi không có `ANALYTICS_TEST_DATABASE_URL`) trên database tạm: cột, 0 dòng khi thiếu token, `daily` không thấy giờ, `analytics_ro` không đọc bảng nền; upgrade/downgrade | docs/handbook/du-lieu-va-migration.md |
| 3 | agent | `text2sql/services/analytics_sync.py`, `worker.py`, `core/setting.py` | cùng database tạm với energy giả: thay cửa sổ, tập xóa, lỗi giữ bản cũ | quy-uoc-code.md |
| 4 | agent | `text2sql/utils/claims.py`, `schemas`, `router_chat.py`, `chat_stream.py` | test claim sai 401, `user_id` bị bỏ | `backend/core` rule |
| 5 | fastapi | copilot `tools.py`, `tool_client.py`; core `tools.py`, bỏ route scope; `.claude/rules/copilot.md` | test copilot, tools, custom watch | rule copilot |
| 6 | cả hai | compose, `compose.wattprint.yaml`, `analytics_setup.py`, `.env.example`, docs | chạy thật: dump, migrate agent, kéo, so cột và số dòng hai database, hỏi `query_data`, rò `daily`, tắt energy vẫn trả lời, xóa nhà demo tạm | |
| 7 | cả hai | review R1, full suite, ghi `review.md` | | |

Rủi ro: agent stack đang tắt, volume thuộc project `ai-agent-superset-standalone` (luôn chạy với `-p`). Đường lùi: URI cũ nằm trong dump agent; `copilot_ro` của energy còn nguyên.
