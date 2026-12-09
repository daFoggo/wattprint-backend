# Plan: dựng lại tài liệu

Quy tắc: tối đa 3 agent cùng lúc, luôn truyền `model`. Viết: implementer sonnet. Lệnh và grep: runner haiku. Review cuối: reviewer opus. Mỗi task kết thúc bằng check của nó kèm output thật. `CL` = `uv run python wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/check_links.py` chạy từ `D:/Dev_Projects/project-wattprint`.

Thứ tự: T0 → T1 → T2 → đợt A (T3, T4, T5 song song) → đợt B (T6, T7, T8 song song) → T9 → T10 → T11 → T12 → T13.

| Task | Việc | File | Check | Vai/model |
|---|---|---|---|---|
| T0 | Cổng vào: remove-old-provider đã qua R1; mỗi repo chỉ còn thay đổi dở trong docs | — | `git status --porcelain`; grep tên nhà cung cấp cũ trong `app scripts docker-compose.yml .env.example` = 0 | runner haiku |
| T1 | Viết `check_links.py` (stdlib, ~60 dòng): (a) link markdown tương đối phải trỏ tới file có thật; (b) `--paths`: path trong backtick (`apps/…`, `app/…`, `src/…`, `packages/…`, `scripts/…`, `docs/…`) phải tồn tại; (c) `--deleted list.txt`: tên/path đã xóa không còn được nhắc trong `*.md,*.py,*.ts,*.tsx,*.yml,*.json,*.toml`. Bỏ qua `node_modules,.git,.venv,dataset,.agents`. Hit trong `docs/work/**`, `docs/superpowers/**` chỉ báo, không fail. Self-test bằng `assert`. Lưu `audit/links-baseline.txt` | `docs/work/2026-12-02-docs-rebuild/check_links.py` | `CL --self-test` pass; có baseline | implementer sonnet |
| T2 | Xóa các dòng SAFE trong `delete-list.md`; hash lại ngay trước `rm`; ghi `deleted.md` (path, sha256, lý do, ngày) | xem delete-list | `CL --deleted`: 0 hit mới ngoài lịch sử; link gãy ≤ baseline | runner haiku |
| T3 | Backend: `README.md`, `AGENTS.md`, `app/modules/README.md`, `scripts/README.md`, `.claude/rules/{data,copilot}.md`, `docs/system/architecture/README.md`, `docs/README.md` | E1–E11 | `rg -n "wattprint-text2sql-mcp\|512 passed"` ngoài lịch sử = 0; `CL --paths` không tăng | implementer sonnet + runner (pytest) |
| T4 | DB: gộp guide vào `database-design.md` (ER mermaid); sửa link ở `AGENTS.md`, `README.md` | E13–E21 | mỗi tên bảng trong doc có trong `rg "__tablename__"`; `rg "app/services/" docs/database-design.md` = 0 | implementer sonnet |
| T5 | Auth: `keycloak-auth.md` (sequence PKCE); nextjs `authentication.md`, `providers.md` | E7, E12, X1–X4, X6 | `rg "signInWithKeycloakAction\|SignOutMenuItem\|319 test"` = 0 | implementer sonnet |
| T6 | Clients: nextjs README, handoff, data-fetching, advanced-patterns, rules, skill caching, AGENTS, landing câu chữ; gỡ link tới `client-state.md`; expo README, architecture, data-fetching, backlog | X5, X7–X15 | `rg "lib/clock\|getToday\b\|admin shell"` ngoài lịch sử = 0; test messages còn xanh (`pnpm check`) | implementer sonnet |
| T7 | Agent: README, AGENTS, handbook ×3; mục "Rủi ro bảo mật đã biết" (từ `audit/backend.md` mục 3) | E24–E29 | `CL --paths wattprint-agent` không tăng | implementer sonnet + runner |
| T8 | `docs/nilm.md` (pipeline as-built + đánh giá + hướng nghiên cứu, link decision.md và kết quả E0); sửa `nilm-datasets.md`; ghi chú mốc ở `chatbot-eval.md`, `rag-research.md`, Pitch Deck, `evidence/privacy*.md` | E22–E23 | số trong `nilm.md` khớp `results.json` | implementer sonnet |
| T9 | Ba bản đồ yêu cầu; điền cột "Cần audit thêm" bằng lệnh thật | 3 file mới | mọi ô "?" có Có/Một phần/Chưa kèm path:line; link tới đề bài | implementer sonnet |
| T10 | Các dòng AFTER: dataset hard link (sha256 trước = sau), xóa `client-state.md` v.v. sau khi gỡ ref | xem delete-list | `fsutil hardlink list`; đọc thử CSV trong container api; `CL --deleted` sạch | runner haiku |
| T11 | Chuyển `wattprint-document/AI26C0062/` sang `wattprint-fastapi/docs/deliverables/AI26C0062/` | — | sha256 từng file trước = sau | runner haiku |
| T12 | Kiểm tổng: `CL` cả 4 repo; grep tên cũ ngoài lịch sử (nhà cung cấp cũ chỉ được nhắc trong câu công bố dữ liệu đã gửi); verify fastapi và nextjs | — | link gãy ≤ baseline; verify xanh | runner haiku |
| T13 | Review R1 opus: đối chiếu spec, lấy mẫu 10 câu kiểm với code, quét dấu hiệu văn AI; tối đa 1 vòng sửa; commit từng repo (`docs(...)`, không attribution) và push theo goal.md | `review.md` | không còn Must | reviewer opus |

Rủi ro: T3 và T4 cùng sửa `README.md`, `AGENTS.md` backend (T4 chỉ sửa dòng link DB; xung đột thì T4 rebase lên T3). T6 sửa `landing.json` có thể làm đỏ test legal của remove-old-provider, vì vậy có cổng T0.
