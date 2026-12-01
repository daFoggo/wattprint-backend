# Danh sách xóa

Nguồn: `audit/docs-inventory.md`, handoff, grep 2026-12-02. SAFE: xóa ở T2. AFTER: sửa trước (T10 hoặc task ghi bên phải). Trước mỗi `rm`: hash lại, `rg` theo tên file, ghi vào `deleted.md`. Cờ DUPLICATE chỉ đáng tin với nhóm trùng byte (3 `AGENTS.md`, md5 `efb888…`, giữ). Cờ khác là trùng tiêu đề hoặc trùng tên khác định dạng, không dùng làm bằng chứng.

## Xóa

| # | Path | Cỡ | Lý do và bằng chứng | Loại |
|---|---|---|---|---|
| S1 | `wattprint-fastapi/dataset/CLEAN_REFIT_081116.7z` | 514 MB | archive của thư mục đã giải nén `CLEAN_REFIT_081116/` (cùng 20 file); 0 ref; gitignored; REFIT tải lại được. Check: `7z l` ra đúng 20 tên, cỡ khớp thư mục | SAFE |
| S2 | `wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/**` | nhỏ | sổ thực thi SDD, untracked, 0 ref; plan gốc còn ở `docs/superpowers/plans/` | SAFE |
| S3 | `wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/**` | nhỏ | như S2 | SAFE |
| S4 | `wattprint-expo/.superpowers/sdd/2026-10-24-expo-base/finish-report.md` | nhỏ | untracked, 0 ref; đã có `docs/superpowers/reports/2026-10-25-base-and-data-layer.md` | SAFE |
| A1 | `wattprint-fastapi/docs/database-design-guide.md` | 359 dòng | đã gộp vào `database-design.md` (T4); trước khi xóa sửa link ở `AGENTS.md`, `README.md` | AFTER (T4) |
| A2 | `wattprint-nextjs/docs/client-state.md` | 381 dòng | hướng dẫn Zustand nhưng không có user zustand; gỡ link ở README, `project-structure.md`, `adding-a-feature.md`, `.claude/rules` trước | AFTER (T6) |
| A3 | `wattprint-expo/docs/superpowers/backlog/2026-10-25-auth-session-store.md` | 38 dòng | việc đã xong (`ecb3c48`); bỏ dòng ở `backlog/README.md` và `README.md` | AFTER (T6) |
| A4 | `wattprint-fastapi/dataset/CLEAN_House2.csv`, `CLEAN_House5.csv` | 761 MB | sha256 trùng bản trong `CLEAN_REFIT_081116/`; thay bằng NTFS hard link theo `docs/nilm-datasets.md:21`, không phải sửa script. Sau khi link, kiểm các chỗ đọc: `scripts/replay_refit.py`, `seed_demo_homes.py`, `eval_nilm.py`, `import_refit_weather.py`, `privacy_risk_by_granularity.py`, `docker-compose.yml` (`REFIT_SEED_DIR=/data`) | AFTER (T10) |
| A5 | bản sao `.pt` trong `dataset/research_v1`, `research_v2`, `training/artifacts` | ~50 MB | sha256 trùng `dataset/models/nilm/house{2,5}`; có tham chiếu theo path nên hard link, không xóa hẳn | AFTER (T10) |
| A6 | `wattprint-expo/claude-config-summary.md` | 33 dòng | cấu hình Claude cá nhân; gỡ ref (6 hit theo tên) trước | AFTER (T6) |

## Giữ dù bị gắn cờ

| Path | Lý do giữ |
|---|---|
| `wattprint-fastapi/docs/soa/*.docx/.pdf/.pptx`, `soa/draft/nguon/*.docx` | bài nộp SOA và mẫu báo cáo |
| `docs/soa/requirement-soa.docx`, `requirement-web.pdf` | đề bài; link từ bản đồ yêu cầu |
| `docs/baocao-chang1/**` | báo cáo Chặng 1 đã nộp |
| `docs/nilm-eval/**` | nghiên cứu báo cáo Chặng 1 dùng; link từ `nilm.md` |
| `wattprint-document/**` | slide cuối, Wappi assets, bản ghi Sense; `AI26C0062` chuyển đi (T11), `_archive` ở lại |
| `docs/sources/*.md` | đầu vào của `scripts/ingest_documents.py` (cờ ORPHAN sai) |
| `docs/database-audit.md`, `audit-results.json`, `nilm-eval.md` | do `tests/audit/run.py` và `scripts/eval_nilm.py` sinh ra |
| `PROJECT_CONTEXT.md`, `WattPrint Pitch Deck.md`, `concept_energy_copilot_note_en.pdf`, `chatbot-eval.md`, `rag-research.md`, `evidence/privacy/**` | có link vào; thêm ghi chú lịch sử (T8) |
| `docs/work/**`, `docs/superpowers/**` (4 repo) | lịch sử sdlc và tiền sdlc |
| `docs/work/2026-12-02-*/**` | việc đang làm |
| 3 `AGENTS.md` trùng byte (`apps/dashboard`, `apps/web`, `wattprint-agent/frontend`) | Next.js sinh ra, công cụ đọc theo vị trí |
| `AGENTS.md`, `CLAUDE.md`, `REVIEW.md` các repo, `.agents/skills/**`, giấy phép (`OFL.txt`, `avatar-core-LICENSE.txt`) | cấu hình sdlc, skill vendored, giấy phép bắt buộc |
| `wattprint-video/**`, `wattprint-expo/.superpowers/sdd/uniwind-fix/audit.md` | kịch bản video; có 5 ref |

Ngoài phạm vi docs (sang lane code): file 0 byte trong `app/core`, repository không ai dùng, `tb_suggestion*`, vai trò web thừa, phần thừa template expo, `.mcp.json`/`opencode.json` đang được track.

Rủi ro: hard link A4 bị tách nếu có script ghi lại file (`scripts/unpack_dataset.py`); khi đó file thành bản sao riêng, chiếm lại 761 MB.
