# Docs inventory (workspace D:/Dev_Projects/project-wattprint)

Generated 2026-12-02, read-only scan. Scope: wattprint-fastapi, wattprint-nextjs, wattprint-expo, wattprint-agent, wattprint-document, wattprint-video (incl. top-level KICH-BAN.md). No top-level *.md exists at the workspace root. Excluded: node_modules, .venv, dataset, .git, build output (.cxx, build, dist, .next), packages/ui/src/components, and .claude (not a listed repo). Non-doc .txt (airflow requirements, keycloakify resource README) excluded. PDF/PPTX/DOCX only under docs folders or wattprint-document.

Flags: STALE = mentions the former provider or a TTS/STT provider, or last commit before 2026-11-20. DUPLICATE = identical md5, same first heading, same binary stem in one folder, or >80% line overlap (Jaccard). ORPHAN = 0 refs by basename and not README/AGENTS/CLAUDE. SUPERSEDED = superpowers plan/spec whose topic has a later docs/work folder (manual topic map).

Limits: refs = other files containing the basename (rg -w, ignores .gitignored files). Binary PDFs are not content-scanned for STALE. 'no git' = wattprint-document is not a repo; 'untracked' = no commit history.

## Summary

| Repo | Files | Total size | STALE | DUPLICATE | ORPHAN | SUPERSEDED | Any flag |
|---|---:|---:|---:|---:|---:|---:|---:|
| wattprint-fastapi | 268 | 23.66 MB | 81 | 26 | 109 | 3 | 173 |
| wattprint-nextjs | 228 | 1.07 MB | 134 | 13 | 73 | 0 | 147 |
| wattprint-expo | 38 | 248.3 KB | 25 | 3 | 1 | 0 | 27 |
| wattprint-agent | 78 | 708.4 KB | 39 | 4 | 1 | 0 | 43 |
| wattprint-document | 3 | 2.22 MB | 0 | 2 | 3 | 0 | 3 |
| wattprint-video | 2 | 17.3 KB | 2 | 0 | 0 | 0 | 2 |
| **Total** | **617** | **27.90 MB** | **281** | **48** | **187** | **3** | **395** |

## wattprint-fastapi

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-fastapi/.agents/skills/fastapi/SKILL.md | 358 | 2026-11-19 | 27 | STALE | FastAPI |
| wattprint-fastapi/.agents/skills/fastapi/references/dependencies.md | 164 | 2026-11-19 | 1 | STALE | Dependency Injection |
| wattprint-fastapi/.agents/skills/fastapi/references/fastapi-cloud.md | 19 | 2026-11-19 | 1 | STALE | FastAPI Cloud |
| wattprint-fastapi/.agents/skills/fastapi/references/other-tools.md | 78 | 2026-11-19 | 1 | STALE | Other Tools |
| wattprint-fastapi/.agents/skills/fastapi/references/parameter-models.md | 61 | 2026-11-19 | 1 | STALE | Parameter Models |
| wattprint-fastapi/.agents/skills/fastapi/references/path-operations.md | 93 | 2026-11-19 | 1 | STALE | Path Operations and Routing |
| wattprint-fastapi/.agents/skills/fastapi/references/pydantic.md | 93 | 2026-11-19 | 1 | STALE | Pydantic |
| wattprint-fastapi/.agents/skills/fastapi/references/responses.md | 79 | 2026-11-19 | 1 | STALE | Responses |
| wattprint-fastapi/.agents/skills/fastapi/references/streaming.md | 106 | 2026-11-19 | 2 | STALE | Streaming |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/CHANGELOG.md | 73 | 2026-11-19 | 0 | ORPHAN,STALE | Changelog |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/SKILL.md | 64 | 2026-11-19 | 27 | STALE | Supabase Postgres Best Practices |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/_contributing.md | 170 | 2026-11-19 | 0 | ORPHAN,STALE | Writing Guidelines for Postgres References |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/_sections.md | 39 | 2026-11-19 | 3 | STALE | Section Definitions |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/_template.md | 34 | 2026-11-19 | 2 | STALE | [Rule Title] |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/advanced-full-text-search.md | 55 | 2026-11-19 | 0 | ORPHAN,STALE | Use tsvector for Full-Text Search |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/advanced-jsonb-indexing.md | 49 | 2026-11-19 | 0 | ORPHAN,STALE | Index JSONB Columns for Efficient Querying |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/conn-idle-timeout.md | 46 | 2026-11-19 | 0 | ORPHAN,STALE | Configure Idle Connection Timeouts |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/conn-limits.md | 44 | 2026-11-19 | 0 | ORPHAN,STALE | Set Appropriate Connection Limits |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/conn-pooling.md | 41 | 2026-11-19 | 0 | ORPHAN,STALE | Use Connection Pooling for All Applications |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/conn-prepared-statements.md | 46 | 2026-11-19 | 0 | ORPHAN,STALE | Use Prepared Statements Correctly with Pooling |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/data-batch-inserts.md | 54 | 2026-11-19 | 0 | ORPHAN,STALE | Batch INSERT Statements for Bulk Data |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/data-n-plus-one.md | 53 | 2026-11-19 | 0 | ORPHAN,STALE | Eliminate N+1 Queries with Batch Loading |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/data-pagination.md | 50 | 2026-11-19 | 0 | ORPHAN,STALE | Use Cursor-Based Pagination Instead of OFFSET |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/data-upsert.md | 50 | 2026-11-19 | 0 | ORPHAN,STALE | Use UPSERT for Insert-or-Update Operations |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/lock-advisory.md | 56 | 2026-11-19 | 0 | ORPHAN,STALE | Use Advisory Locks for Application-Level Locking |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/lock-deadlock-prevention.md | 68 | 2026-11-19 | 0 | ORPHAN,STALE | Prevent Deadlocks with Consistent Lock Ordering |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/lock-short-transactions.md | 50 | 2026-11-19 | 0 | ORPHAN,STALE | Keep Transactions Short to Reduce Lock Contention |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/lock-skip-locked.md | 54 | 2026-11-19 | 0 | ORPHAN,STALE | Use SKIP LOCKED for Non-Blocking Queue Processing |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/monitor-explain-analyze.md | 45 | 2026-11-19 | 0 | ORPHAN,STALE | Use EXPLAIN ANALYZE to Diagnose Slow Queries |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/monitor-pg-stat-statements.md | 55 | 2026-11-19 | 0 | ORPHAN,STALE | Enable pg_stat_statements for Query Analysis |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/monitor-vacuum-analyze.md | 55 | 2026-11-19 | 0 | ORPHAN,STALE | Maintain Table Statistics with VACUUM and ANALYZE |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/query-composite-indexes.md | 44 | 2026-11-19 | 0 | ORPHAN,STALE | Create Composite Indexes for Multi-Column Queries |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/query-covering-indexes.md | 40 | 2026-11-19 | 0 | ORPHAN,STALE | Use Covering Indexes to Avoid Table Lookups |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/query-index-types.md | 48 | 2026-11-19 | 0 | ORPHAN,STALE | Choose the Right Index Type for Your Data |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/query-missing-indexes.md | 43 | 2026-11-19 | 1 | STALE | Add Indexes on WHERE and JOIN Columns |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/query-partial-indexes.md | 45 | 2026-11-19 | 1 | STALE | Use Partial Indexes for Filtered Queries |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-constraints.md | 80 | 2026-11-19 | 0 | ORPHAN,STALE | Add Constraints Safely in Migrations |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-data-types.md | 46 | 2026-11-19 | 0 | ORPHAN,STALE | Choose Appropriate Data Types |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-foreign-key-indexes.md | 59 | 2026-11-19 | 0 | ORPHAN,STALE | Index Foreign Key Columns |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-lowercase-identifiers.md | 55 | 2026-11-19 | 0 | ORPHAN,STALE | Use Lowercase Identifiers for Compatibility |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-partitioning.md | 55 | 2026-11-19 | 0 | ORPHAN,STALE | Partition Large Tables for Better Performance |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/schema-primary-keys.md | 61 | 2026-11-19 | 0 | ORPHAN,STALE | Select Optimal Primary Key Strategy |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/security-privileges.md | 54 | 2026-11-19 | 0 | ORPHAN,STALE | Apply Principle of Least Privilege |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/security-rls-basics.md | 50 | 2026-11-19 | 0 | ORPHAN,STALE | Enable Row Level Security for Multi-Tenant Data |
| wattprint-fastapi/.agents/skills/supabase-postgres-best-practices/references/security-rls-performance.md | 63 | 2026-11-19 | 0 | ORPHAN,STALE | Optimize RLS Policies for Performance |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/progress.md | 142 | untracked | 0 | ORPHAN | SDD ledger — plan: docs/superpowers/plans/2026-11-01-database-design.md |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-1-brief.md | 15 | untracked | 0 | ORPHAN | Task 1: Foundation: image pin, extensions, schemas, roles, test harness |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-1-report.md | 28 | untracked | 0 | DUPLICATE,ORPHAN | Task 1 report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-10-brief.md | 16 | untracked | 0 | ORPHAN | Task 10: Audit and simulation |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-10a-report.md | 84 | untracked | 0 | ORPHAN | Task 10a report: audit harness, loads, compression, growth, idempotency, energy audit |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-10b-report.md | 45 | untracked | 0 | ORPHAN | Task 10b report: latency, drills, isolation, refresh cost, cagg compression, policy drill, rebuild, extrapolation |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-10c-report.md | 48 | untracked | 0 | ORPHAN | Task 10c report: 1 m aggregate compression, guarded backfill, docs |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-11-report.md | 26 | untracked | 0 | ORPHAN | Task 11 report: final design document |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-2-brief.md | 15 | untracked | 0 | ORPHAN | Task 2: `catalog` and `core` tables |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-2-report.md | 40 | untracked | 0 | ORPHAN | Task 2 report: catalog and core tables |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-3-brief.md | 14 | untracked | 0 | ORPHAN | Task 3: `energy` hypertables and policy function |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-3-report.md | 15 | untracked | 0 | DUPLICATE,ORPHAN | Task 3 report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-4-brief.md | 14 | untracked | 0 | ORPHAN | Task 4: Continuous aggregates |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-4-report.md | 31 | untracked | 0 | ORPHAN | Task 4 report: continuous aggregates |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-5-brief.md | 16 | untracked | 0 | ORPHAN | Task 5: `billing` tables, tariff seed and bill computation |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-5-report.md | 27 | untracked | 0 | ORPHAN | Task 5 report: billing tables, tariff seed, compute_bill |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-6-brief.md | 15 | untracked | 0 | ORPHAN | Task 6: `insight`, `copilot`, `knowledge`, `ops` tables and the Copilot read role |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-6a-report.md | 34 | untracked | 0 | ORPHAN | Task 6a report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-6b-report.md | 36 | untracked | 0 | ORPHAN | Task 6b report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-7-brief.md | 19 | untracked | 0 | ORPHAN | Task 7: Ingest service |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-7-report.md | 12 | untracked | 0 | ORPHAN | Task 7 report: ingest service |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-8-brief.md | 16 | untracked | 0 | ORPHAN | Task 8: REFIT metadata, provisioning and loader |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-8-report.md | 47 | untracked | 0 | ORPHAN | Task 8 report: REFIT metadata, provisioning and loader |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-9-brief.md | 20 | untracked | 0 | ORPHAN | Task 9: Read model service |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-9-report.md | 38 | untracked | 0 | ORPHAN | Task 9 report: meter read-model service |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design/task-final-fix-report.md | 14 | untracked | 0 | ORPHAN | Final fix wave report (base 795e37f) |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/expo-auth-report.md | 55 | untracked | 0 | ORPHAN | Expo auth migration report (2026-11-01) |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/flatten-report.md | 5 | untracked | 0 | ORPHAN | Flatten report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/progress.md | 14 | untracked | 0 | ORPHAN | SDD ledger — plan: docs/superpowers/plans/2026-11-01-restructure-bigger-applications.md |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-1-brief.md | 18 | untracked | 0 | ORPHAN | Task 1: Restructure package and keep behavior identical |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-1-report.md | 35 | untracked | 0 | DUPLICATE,ORPHAN | Task 1 report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-2-brief.md | 13 | untracked | 0 | ORPHAN | Task 2: Initial Alembic migration |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-2-report.md | 17 | untracked | 0 | ORPHAN | Task 2 report |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-3-brief.md | 13 | untracked | 0 | ORPHAN | Task 3: Docs, env, push |
| wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications/task-3-report.md | 11 | untracked | 0 | DUPLICATE,ORPHAN | Task 3 report |
| wattprint-fastapi/AGENTS.md | 41 | 2026-11-30 | 55 | - | Repository instructions |
| wattprint-fastapi/CLAUDE.md | 1 | 2026-11-23 | 3 | - | @AGENTS.md |
| wattprint-fastapi/README.md | 231 | 2026-11-30 | 85 | STALE | WattPrint backend |
| wattprint-fastapi/REVIEW.md | 24 | 2026-11-24 | 13 | DUPLICATE | Review instructions |
| wattprint-fastapi/alembic/versions/updates/README.md | 11 | 2026-11-10 | 86 | STALE | Shared database updates |
| wattprint-fastapi/app/modules/README.md | 30 | 2026-11-26 | 86 | - | Mô-đun của backend |
| wattprint-fastapi/docs/PROJECT_CONTEXT.md | 65 | 2026-11-30 | 4 | - | WattPrint — Tóm tắt context dự án |
| wattprint-fastapi/docs/WattPrint Pitch Deck.md | 148 | 2026-11-02 | 2 | STALE | Slide 1 - Giới thiệu |
| wattprint-fastapi/docs/system/architecture/README.md | 54 | 2026-11-30 | 85 | - | Kiến trúc WattPrint hiện tại |
| wattprint-fastapi/docs/baocao-chang1/BaoCao_Chang1_WattPrint.pdf | - | 2026-11-27 | 0 | ORPHAN | BaoCao_Chang1_WattPrint |
| wattprint-fastapi/docs/baocao-chang1/VAN_PHONG.md | 58 | 2026-11-27 | 0 | ORPHAN | Ghi chú văn phong cho báo cáo Chặng 1 |
| wattprint-fastapi/docs/chatbot-eval.md | 136 | 2026-11-26 | 7 | STALE | Đo chatbot Wappi |
| wattprint-fastapi/docs/concept_energy_copilot_note_en.pdf | - | 2026-11-02 | 1 | STALE | concept_energy_copilot_note_en |
| wattprint-fastapi/docs/database-audit.md | 1340 | 2026-11-11 | 8 | STALE | Database audit |
| wattprint-fastapi/docs/database-design-guide.md | 359 | 2026-11-28 | 12 | - | Thiết kế database WattPrint — bản hướng dẫn |
| wattprint-fastapi/docs/database-design.md | 334 | 2026-11-30 | 13 | - | Thiết kế database WattPrint |
| wattprint-fastapi/docs/eval/d2-ai-detail-2026-11-28.md | 23 | 2026-11-28 | 2 | - | Wappi theo hai mức chi tiết (Đ2-C1, 2026-11-28) |
| wattprint-fastapi/docs/eval/prompt-baseline.txt | 27 | 2026-11-26 | 1 | - | You are Wappi, the energy assistant of WattPrint for one household in Vietnam. |
| wattprint-fastapi/docs/evidence/privacy.md | 113 | 2026-11-28 | 10 | STALE | Minh chứng: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/evidence/privacy/anh/README.md | 83 | 2026-11-28 | 86 | - | Ảnh minh chứng quyền riêng tư (28/11/2026) |
| wattprint-fastapi/docs/evidence/privacy/attacks.md | 35 | 2026-11-28 | 3 | - | Thử phá các chốt bảo vệ dữ liệu (Đ9-1, Đ9-4, Đ9-5), 2026-11-28. Mã thử: `tests/t |
| wattprint-fastapi/docs/evidence/privacy/granularity-risk.md | 49 | 2026-11-28 | 0 | ORPHAN | Công tơ tổng để lộ nếp sinh hoạt đến đâu |
| wattprint-fastapi/docs/evidence/privacy/incident-72h.md | 84 | 2026-11-28 | 2 | STALE | Xử lý sự cố dữ liệu trong 72 giờ (bản nháp) |
| wattprint-fastapi/docs/evidence/privacy/permission-matrix-after.md | 70 | 2026-11-28 | 3 | - | Chạy lúc 2026-11-28 03:30 UTC, 57 thao tác API. |
| wattprint-fastapi/docs/evidence/privacy/permission-matrix-before.md | 87 | 2026-11-28 | 2 | - | Bảng thử quyền: bản trước khi sửa |
| wattprint-fastapi/docs/evidence/privacy/threats.md | 30 | 2026-11-28 | 3 | STALE | Mối đe dọa theo từng luồng dữ liệu (LINDDUN) |
| wattprint-fastapi/docs/keycloak-auth.md | 78 | 2026-11-28 | 13 | - | Keycloak auth (wattprint) |
| wattprint-fastapi/docs/legal-basis.md | 70 | 2026-11-26 | 6 | - | Căn cứ pháp lý của WattPrint |
| wattprint-fastapi/docs/nilm-datasets.md | 46 | 2026-12-02 | 8 | - | NILM datasets closer to Vietnam than REFIT |
| wattprint-fastapi/docs/nilm-eval.md | 47 | 2026-11-17 | 8 | STALE | NILM: pipeline output against REFIT's appliance plugs |
| wattprint-fastapi/docs/nilm-eval/AGENTS.md | 5 | 2026-11-27 | 55 | - | Hướng dẫn làm việc trong dự án NILM |
| wattprint-fastapi/docs/nilm-eval/README.md | 104 | 2026-11-27 | 85 | - | NILM |
| wattprint-fastapi/docs/nilm-eval/deploy/README.md | 18 | 2026-11-27 | 86 | - | Demo suy luận NILM chạy gọn bằng Docker |
| wattprint-fastapi/docs/nilm-eval/docs/metrics.md | 122 | 2026-11-27 | 0 | ORPHAN | Các chỉ số đánh giá NILM |
| wattprint-fastapi/docs/nilm-eval/docs/processed_data.md | 60 | 2026-11-27 | 0 | ORPHAN | Dữ liệu CSV đã tiền xử lý |
| wattprint-fastapi/docs/nilm-eval/docs/quy_uoc_code.md | 76 | 2026-11-27 | 2 | - | Quy ước code trong dự án NILM |
| wattprint-fastapi/docs/nilm-eval/docs/seeds.md | 68 | 2026-11-27 | 0 | ORPHAN | Seed cho các thực nghiệm huấn luyện |
| wattprint-fastapi/docs/nilm-eval/docs/study_design.md | 147 | 2026-11-27 | 2 | - | Thiết kế nghiên cứu: đánh giá theo từng hộ |
| wattprint-fastapi/docs/nilm-eval/docs/train_twostage.md | 180 | 2026-11-27 | 3 | - | Chạy thực nghiệm TwoStageNILMFormer và baseline NILMFormer |
| wattprint-fastapi/docs/nilm-eval/reports/README.md | 6 | 2026-11-27 | 86 | - | Báo cáo EDA NILM |
| wattprint-fastapi/docs/nilm-eval/reports/bai_bao_thuc_nghiem.md | 694 | 2026-11-27 | 1 | - | Phân rã phụ tải hộ gia đình cho WattPrint: đánh giá TwoStageNILMFormer trên hộ mới và lợi ích–chi phí của cá nhân hóa |
| wattprint-fastapi/docs/nilm-eval/reports/bai_bao_thuc_nghiem.pdf | - | 2026-11-27 | 0 | ORPHAN | bai_bao_thuc_nghiem |
| wattprint-fastapi/docs/nilm-eval/reports/bao_cao_thuc_nghiem.docx | - | 2026-11-27 | 1 | DUPLICATE | bao_cao_thuc_nghiem |
| wattprint-fastapi/docs/nilm-eval/reports/bao_cao_thuc_nghiem.pdf | - | 2026-11-27 | 0 | DUPLICATE,ORPHAN | bao_cao_thuc_nghiem |
| wattprint-fastapi/docs/nilm-eval/reports/chi_so_danh_gia_nilm.md | 326 | 2026-11-27 | 2 | - | Các chỉ số đánh giá NILM: công thức, nguồn gốc và ý nghĩa |
| wattprint-fastapi/docs/nilm-eval/reports/data/eda_plegma.md | 44 | 2026-11-27 | 0 | ORPHAN | EDA PLEGMA |
| wattprint-fastapi/docs/nilm-eval/reports/data/eda_refit.md | 15 | 2026-11-27 | 0 | ORPHAN | EDA REFIT |
| wattprint-fastapi/docs/nilm-eval/reports/ket_qua_thuc_nghiem.md | 476 | 2026-11-27 | 1 | - | Kết quả thực nghiệm: TwoStageNILMFormer (đề xuất) và NILMFormer (baseline) |
| wattprint-fastapi/docs/nilm-eval/training/model/NILMFormer/README.md | 87 | 2026-11-27 | 86 | - | Mô hình đối chứng NILMFormer |
| wattprint-fastapi/docs/nilm-eval/training/model/TwoStageNILMFormer/README.md | 85 | 2026-11-27 | 86 | - | Huấn luyện đồng thời TwoStageNILMFormer |
| wattprint-fastapi/docs/rag-research.md | 77 | 2026-11-26 | 3 | STALE | RAG cho Wappi: nghiên cứu và bản đầu tiên |
| wattprint-fastapi/docs/soa/BaoCao-SOA-WattPrint.docx | - | 2026-11-30 | 2 | DUPLICATE | BaoCao-SOA-WattPrint |
| wattprint-fastapi/docs/soa/BaoCao-SOA-WattPrint.pdf | - | 2026-11-30 | 2 | DUPLICATE | BaoCao-SOA-WattPrint |
| wattprint-fastapi/docs/soa/README.md | 25 | 2026-11-30 | 85 | - | Tài liệu SOA WattPrint |
| wattprint-fastapi/docs/soa/SOA-WattPrint-Slide.pdf | - | 2026-11-30 | 1 | DUPLICATE | SOA-WattPrint-Slide |
| wattprint-fastapi/docs/soa/SOA-WattPrint-Slide.pptx | - | 2026-11-30 | 1 | DUPLICATE | SOA-WattPrint-Slide |
| wattprint-fastapi/docs/soa/TU-DIEN-THUAT-NGU.md | 13 | 2026-11-30 | 1 | - | Thuật ngữ kiến trúc WattPrint |
| wattprint-fastapi/docs/soa/draft/README.md | 13 | 2026-11-30 | 85 | - | Dựng báo cáo SOA WattPrint |
| wattprint-fastapi/docs/soa/draft/nguon/ref_style.docx | - | 2026-11-10 | 2 | STALE | ref_style |
| wattprint-fastapi/docs/soa/draft/nguon/template.docx | - | 2026-11-10 | 2 | STALE | template |
| wattprint-fastapi/docs/soa/requirement-soa.docx | - | 2026-12-02 | 0 | ORPHAN | requirement-soa |
| wattprint-fastapi/docs/soa/requirement-web.pdf | - | 2026-12-02 | 0 | ORPHAN | requirement-web |
| wattprint-fastapi/docs/soa/slide/assets/fonts/OFL.txt | 93 | 2026-11-10 | 0 | ORPHAN,STALE | Copyright 2024 The Geist Project Authors (https://github.com/vercel/geist-font) |
| wattprint-fastapi/docs/sources/du-lieu-ca-nhan-ai.md | 19 | 2026-11-26 | 0 | ORPHAN | Luật Bảo vệ dữ liệu cá nhân, Luật số 91/2025/QH15, có hiệu lực từ 01/01/2026. Wa |
| wattprint-fastapi/docs/sources/nq-204-2025-qh15-vat.md | 15 | 2026-11-26 | 0 | ORPHAN | Luật Thuế giá trị gia tăng (văn bản hợp nhất 114/VBHN-VPQH), Điều 9 khoản 3: "Mứ |
| wattprint-fastapi/docs/sources/qd-1279-qd-bct.md | 42 | 2026-11-26 | 0 | ORPHAN | Quyết định 1279/QĐ-BCT của Bộ Công Thương quy định về giá bán điện, ban hành ngà |
| wattprint-fastapi/docs/sources/qd-2892-qd-bct.md | 42 | 2026-11-26 | 0 | ORPHAN | Quyết định 2892/QĐ-BCT của Bộ Công Thương quy định về giá bán điện, ban hành ngà |
| wattprint-fastapi/docs/sources/tiet-kiem-nang-luong.md | 15 | 2026-11-26 | 0 | ORPHAN | Luật Sử dụng năng lượng tiết kiệm và hiệu quả số 77/2025/QH15 (Quốc hội thông qu |
| wattprint-fastapi/docs/sources/tt-60-2025-tt-bct.md | 11 | 2026-11-26 | 0 | ORPHAN | Thông tư số 60/2025/TT-BCT của Bộ Công Thương, ban hành ngày 02/12/2025, quy địn |
| wattprint-fastapi/docs/superpowers/plans/2026-11-01-database-design.md | 228 | 2026-11-10 | 0 | ORPHAN,STALE | WattPrint Database Design Implementation Plan |
| wattprint-fastapi/docs/superpowers/plans/2026-11-01-restructure-bigger-applications.md | 78 | 2026-11-10 | 0 | ORPHAN,STALE | Restructure to FastAPI "Bigger Applications" Layout Implementation Plan |
| wattprint-fastapi/docs/superpowers/plans/2026-11-10-microservices-split.md | 153 | 2026-11-30 | 2 | - | Kế hoạch tách WattPrint thành microservices |
| wattprint-fastapi/docs/superpowers/plans/2026-11-12-data-pipeline-live-dashboard.md | 77 | 2026-11-30 | 1 | - | Pipeline dữ liệu và dashboard live |
| wattprint-fastapi/docs/superpowers/plans/2026-11-17-nilm-pipeline-multi-home.md | 277 | 2026-11-17 | 1 | STALE,SUPERSEDED | Pipeline NILM và nhiều hộ demo |
| wattprint-fastapi/docs/superpowers/plans/2026-11-19-real-dashboard-apis.md | 189 | 2026-11-19 | 3 | STALE | Bỏ toàn bộ mock của dashboard, thay bằng API thật |
| wattprint-fastapi/docs/superpowers/specs/2026-11-01-database-design-design.md | 189 | 2026-11-10 | 2 | STALE | WattPrint Database Design: Spec |
| wattprint-fastapi/docs/superpowers/specs/2026-11-20-voice-watch-design.md | 86 | 2026-11-22 | 0 | ORPHAN | Watch: cảnh báo do người dùng tự đặt bằng giọng nói |
| wattprint-fastapi/docs/superpowers/specs/2026-11-28-privacy-data-flow.md | 625 | 2026-11-28 | 0 | ORPHAN,STALE,SUPERSEDED | WattPrint: phân tích luồng dữ liệu theo góc nhìn quyền riêng tư |
| wattprint-fastapi/docs/superpowers/specs/2026-11-28-privacy-data-flow.pdf | - | 2026-11-28 | 0 | ORPHAN,SUPERSEDED | 2026-11-28-privacy-data-flow |
| wattprint-fastapi/docs/work/2026-11-23-demo-sign-in/intent.md | 29 | 2026-11-23 | 15 | - | Intent: Demo sign-in by REFIT home |
| wattprint-fastapi/docs/work/2026-11-23-demo-sign-in/plan.md | 133 | 2026-11-23 | 4 | - | Demo sign-in by REFIT home: implementation plan |
| wattprint-fastapi/docs/work/2026-11-23-demo-sign-in/review.md | 42 | 2026-11-23 | 7 | - | Review: Demo sign-in by REFIT home (T03) |
| wattprint-fastapi/docs/work/2026-11-23-demo-sign-in/spec.md | 104 | 2026-11-23 | 26 | - | Spec: Demo sign-in by REFIT home |
| wattprint-fastapi/docs/work/2026-11-23-demo-view/intent.md | 15 | 2026-11-24 | 15 | - | Intent: demo homes viewed from the visitor's own account |
| wattprint-fastapi/docs/work/2026-11-23-demo-view/plan.md | 14 | 2026-11-24 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-23-demo-view/review.md | 31 | 2026-11-24 | 7 | DUPLICATE | Review |
| wattprint-fastapi/docs/work/2026-11-23-demo-view/spec.md | 50 | 2026-11-24 | 26 | - | Spec: demo homes viewed read-only from the visitor's own account |
| wattprint-fastapi/docs/work/2026-11-24-demo-guest/debt-spec.md | 9 | 2026-11-24 | 1 | - | Spec (lane M): pay the demo Minors, restyle the sidebar demo row |
| wattprint-fastapi/docs/work/2026-11-24-demo-guest/intent.md | 11 | 2026-11-24 | 15 | - | Intent: one click into a demo home with a guest account |
| wattprint-fastapi/docs/work/2026-11-24-demo-guest/plan.md | 14 | 2026-11-24 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-24-demo-guest/review.md | 25 | 2026-11-24 | 7 | - | Review: demo guest accounts |
| wattprint-fastapi/docs/work/2026-11-24-demo-guest/spec.md | 31 | 2026-11-24 | 26 | - | Spec: demo guest accounts |
| wattprint-fastapi/docs/work/2026-11-24-nilm-datasets-and-detector/intent.md | 26 | 2026-11-25 | 15 | - | Intent: NILM detector research, and datasets closer to Vietnam |
| wattprint-fastapi/docs/work/2026-11-24-nilm-datasets-and-detector/plan.md | 27 | 2026-11-25 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-24-nilm-datasets-and-detector/review.md | 13 | 2026-11-25 | 7 | - | Review: NILM datasets and detector (R1, opus, full, backend + web) |
| wattprint-fastapi/docs/work/2026-11-24-nilm-datasets-and-detector/spec.md | 33 | 2026-11-25 | 26 | - | Spec: NILM detector research v4 and external datasets |
| wattprint-fastapi/docs/work/2026-11-25-chat-llm-fallback/review.md | 13 | 2026-11-25 | 7 | STALE | Review: chat LLM fallback |
| wattprint-fastapi/docs/work/2026-11-25-chat-llm-fallback/spec.md | 25 | 2026-11-25 | 26 | STALE | Spec: chat LLM fallback (lane M) |
| wattprint-fastapi/docs/work/2026-11-25-delete-account/plan.md | 17 | 2026-11-25 | 4 | - | Plan: delete my account |
| wattprint-fastapi/docs/work/2026-11-25-delete-account/review.md | 40 | 2026-11-25 | 7 | - | Review: delete my account |
| wattprint-fastapi/docs/work/2026-11-25-delete-account/spec.md | 48 | 2026-11-25 | 26 | - | Spec: delete my account (lane L: auth, personal data) |
| wattprint-fastapi/docs/work/2026-11-25-demo-homes-debt/review.md | 8 | 2026-11-25 | 7 | - | Review: demo homes debt (R1, sonnet, lane M) — verdict: fix 1 |
| wattprint-fastapi/docs/work/2026-11-25-demo-homes-debt/spec.md | 20 | 2026-11-25 | 26 | - | Spec: debt of the dataset demo homes (lane M) |
| wattprint-fastapi/docs/work/2026-11-25-sense-learning/research-2.md | 242 | 2026-11-25 | 0 | ORPHAN | Sense, phần 2: lấp chỗ trống, so sánh, giới hạn tần số thấp và một thí nghiệm kiểm chứng |
| wattprint-fastapi/docs/work/2026-11-25-sense-learning/research.md | 88 | 2026-11-25 | 3 | - | Sense: tìm ra thiết bị mới và học từ cộng đồng, WattPrint làm được gì |
| wattprint-fastapi/docs/work/2026-11-25-tariff-doc-and-eval/spec.md | 16 | 2026-11-26 | 26 | - | Tariff decision on the bill, and a wider Wappi eval |
| wattprint-fastapi/docs/work/2026-11-25-wappi-polish/review.md | 24 | 2026-11-25 | 7 | - | Review: Wappi polish |
| wattprint-fastapi/docs/work/2026-11-25-wappi-polish/spec.md | 28 | 2026-11-25 | 26 | - | Spec: Wappi polish (lane M) |
| wattprint-fastapi/docs/work/2026-11-26-wappi-quality/plan.md | 78 | 2026-11-26 | 4 | STALE | Wappi quality Implementation Plan |
| wattprint-fastapi/docs/work/2026-11-26-wappi-quality/review.md | 19 | 2026-11-26 | 7 | STALE | Review: Wappi quality |
| wattprint-fastapi/docs/work/2026-11-26-wappi-quality/spec.md | 44 | 2026-11-26 | 26 | STALE | Wappi quality: scenario eval, 3 judges, RAG on legal documents, speakable answers |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/audit.md | 92 | 2026-11-28 | 5 | STALE | Audit: bảo vệ dữ liệu nếp sinh hoạt (2026-11-28) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/checklist.md | 258 | 2026-11-28 | 4 | STALE | Checklist: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/final-proposal.md | 174 | 2026-11-30 | 2 | STALE | Đề xuất chốt: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/intent.md | 49 | 2026-11-28 | 15 | - | Intent: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/legal.md | 39 | 2026-11-28 | 4 | - | Căn cứ pháp lý đối chiếu với audit (2026-11-28) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/plan-d0.md | 164 | 2026-11-28 | 1 | - | Đ0: vá text2sql và vai database — kế hoạch triển khai |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/plan-d2.md | 62 | 2026-11-28 | 1 | STALE | Plan Đ2: giảm chi tiết gửi AI (R3.1, R3.2, R3.7, R3.8) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/plan-d3.md | 49 | 2026-11-28 | 1 | STALE | Plan Đ3: đồng ý, cửa ra chung, nhật ký gửi ra ngoài (R3.3–R3.6) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/plan-d5.md | 32 | 2026-11-28 | 1 | - | Plan Đ5. Thành viên và mức xem (lane L: quyền truy cập, migration) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/prompt-log.md | 407 | 2026-11-28 | 0 | ORPHAN | Nhật ký prompt: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/research.md | 79 | 2026-11-28 | 3 | - | Research: bảo vệ dữ liệu nếp sinh hoạt (2026-11-28) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d0.md | 56 | 2026-11-28 | 0 | ORPHAN | Review Đ0 (lane L): khóa dịch vụ text2sql, proxy frontend, thu quyền `wattprint_ai` |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d1.md | 11 | 2026-11-28 | 0 | ORPHAN | Review Đ1 (lane M): bảng thử quyền, bản "trước" |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d2.md | 24 | 2026-11-28 | 0 | ORPHAN | Review Đ2 (lane L): giảm chi tiết gửi AI |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d3.md | 21 | 2026-11-28 | 1 | - | Review Đ3 backend (lane L): đồng ý, cửa ra chung, nhật ký |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d4.md | 18 | 2026-11-28 | 1 | - | Review Đ4 (R1, opus, một vòng, 2026-11-28) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/review-d5.md | 18 | 2026-11-28 | 0 | ORPHAN | Review Đ5 và backend Đ6 (R1, opus, một vòng, 2026-11-28) |
| wattprint-fastapi/docs/work/2026-11-28-privacy-load-data/spec.md | 224 | 2026-11-30 | 26 | STALE | Spec: bảo vệ dữ liệu nếp sinh hoạt |
| wattprint-fastapi/docs/work/2026-11-30-nilm-community/intent.md | 1 | 2026-12-02 | 15 | - | Measure whether a plug-verified event can name a spontaneous recurring candidate |
| wattprint-fastapi/docs/work/2026-11-30-nilm-community/plan.md | 107 | 2026-12-02 | 4 | - | Paired trace retrieval extension |
| wattprint-fastapi/docs/work/2026-11-30-nilm-community/report.md | 82 | 2026-12-02 | 7 | - | Nhận diện thiết bị qua nhiều hộ, bắt đầu từ công tơ tổng |
| wattprint-fastapi/docs/work/2026-11-30-nilm-community/spec.md | 1 | 2026-12-02 | 26 | - | Development spike. Use first 14 elapsed days per REFIT home, existing 14 donors  |
| wattprint-fastapi/docs/work/2026-11-30-nilm-discovery/design.md | 23 | 2026-12-02 | 0 | ORPHAN | Thiết kế WattPrint nhận diện và học thiết bị mới |
| wattprint-fastapi/docs/work/2026-11-30-nilm-discovery/intent.md | 1 | 2026-12-02 | 15 | - | Lane L. Evaluate richer input and a controlled first-day household confirmation. |
| wattprint-fastapi/docs/work/2026-11-30-nilm-discovery/plan.md | 4 | 2026-12-02 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-30-nilm-discovery/report.md | 18 | 2026-12-02 | 7 | - | Kết quả thử nghiệm |
| wattprint-fastapi/docs/work/2026-11-30-nilm-discovery/spec.md | 2 | 2026-12-02 | 26 | - | Experiment |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fired/intent.md | 1 | 2026-12-02 | 15 | - | Measure what cadence and electrical features add on aligned FIRED mains and plug |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fired/plan.md | 5 | 2026-12-02 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fired/report.md | 35 | 2026-12-02 | 7 | - | FIRED benchmark with a small download |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fired/review.md | 11 | 2026-12-02 | 7 | DUPLICATE | Review |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fired/spec.md | 3 | 2026-12-02 | 26 | DUPLICATE | Protocol |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fleet/intent.md | 7 | 2026-12-02 | 15 | - | NILM cho hộ mới |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fleet/plan.md | 6 | 2026-12-02 | 4 | - | Kế hoạch thử nghiệm NILM hộ mới |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fleet/report.md | 66 | 2026-12-02 | 7 | - | Báo cáo thử nghiệm NILM cho hộ mới (hướng Sense, ngoại tuyến) |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fleet/review.md | 50 | 2026-12-02 | 7 | - | Review log — NILM fleet offline experiment |
| wattprint-fastapi/docs/work/2026-11-30-nilm-fleet/spec.md | 9 | 2026-12-02 | 26 | - | Tách tải có thể từ chối ở hộ mới |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/freeze.md | 7 | 2026-12-02 | 3 | - | Frozen external protocol |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/intent.md | 2 | 2026-12-02 | 15 | - | Intent |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/plan.md | 6 | 2026-12-02 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/report.md | 65 | 2026-12-02 | 7 | - | WattPrint NILM fleet ở 15 giây |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/review.md | 20 | 2026-12-02 | 7 | - | Independent review |
| wattprint-fastapi/docs/work/2026-11-30-nilm-generalization/spec.md | 6 | 2026-12-02 | 26 | DUPLICATE | Spec |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sense-v2/intent.md | 7 | 2026-12-02 | 15 | - | NILM kiểu Sense v2 cho hộ mới (Cluster-First, Fleet-Labeled) |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sense-v2/plan.md | 10 | 2026-12-02 | 4 | - | Kế hoạch triển khai Sense v2 (Cluster-First NILM) |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sense-v2/report.md | 73 | 2026-12-02 | 6 | - | Sense v2 ở 15 giây |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sense-v2/review.md | 21 | 2026-12-02 | 7 | - | Review Sense v2 |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sense-v2/spec.md | 39 | 2026-12-02 | 26 | - | Spec: Sense-Style Cluster-First NILM v2 (15 s Aggregate) |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/frozen-code-sha256.txt | 1 | 2026-12-02 | 1 | - | 618E38E60332867C77BF7263A1F8FD28268BD1731D5DAC85C2E976240CE11789 |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/intent.md | 1 | 2026-12-02 | 15 | - | Continue the NILM loop with a pooled sequence baseline that can recognize sustai |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/plan.md | 4 | 2026-12-02 | 4 | DUPLICATE | Plan |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/report.md | 36 | 2026-12-02 | 7 | - | Pooled sequence NILM on REFIT and ECO |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/review.md | 5 | 2026-12-02 | 7 | DUPLICATE | Review |
| wattprint-fastapi/docs/work/2026-11-30-nilm-sequence/spec.md | 4 | 2026-12-02 | 26 | DUPLICATE | Protocol |
| wattprint-fastapi/docs/work/2026-11-30-soa-as-built/review.md | 10 | 2026-11-30 | 7 | - | Review SDLC cho tài liệu SOA WattPrint |
| wattprint-fastapi/docs/work/2026-11-30-soa-as-built/spec.md | 16 | 2026-11-30 | 26 | - | Chuyển tài liệu SOA sang kiến trúc WattPrint hiện tại |
| wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/goal.md | 29 | untracked | 0 | ORPHAN,STALE | Goal: overnight run, 2026-12-02 |
| wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/handoff.md | 33 | untracked | 5 | STALE | Handoff, 2026-12-02 |
| wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/intent.md | 5 | untracked | 15 | - | Rebuild the project documentation |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/decision.md | 24 | untracked | 2 | - | Quyết định hướng NILM |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/castangia2024.pdf | - | untracked | 0 | ORPHAN | castangia2024 |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/castangia2024.txt | 587 | untracked | 0 | ORPHAN | POLITECNICO DI TORINO |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/enb2026-moghadam.pdf | - | untracked | 0 | ORPHAN | enb2026-moghadam |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/enb2026-moghadam.txt | 1143 | untracked | 0 | ORPHAN | Energy & Buildings 364 (2026) 117632 |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/novelty.md | 26 | untracked | 1 | - | Ba bài trả phí: đối chiếu tính mới |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/pusceddu2025-abstract-intro.md | 18 | untracked | 0 | ORPHAN | Pusceddu, Manca, Massidda 2025, Applied Energy 10.1016/j.apenergy.2025.125943 |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/reports/NILM tự học hộ mới.md | 158 | untracked | 0 | ORPHAN | Đo khả năng NILM tự học hộ mới |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/01_datasets.md | 258 | untracked | 0 | ORPHAN | 01 — Public residential NILM datasets with whole-home aggregate + appliance ground truth (tier B / tier C) and >=1 Hz P-only controls |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/02_unsupervised_discovery.md | 221 | untracked | 1 | - | Unsupervised, label-free and event-based NILM; automatic appliance discovery from the aggregate signal |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/03_supervised_generalization.md | 509 | untracked | 0 | ORPHAN | Supervised state of the art in NILM and its transfer to unseen homes |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/04_foundation_fewshot_feedback.md | 220 | untracked | 0 | ORPHAN | Foundation models, self-supervised pretraining, few-/zero-shot, LLM-based, test-time adaptation and user-feedback approaches for NILM (state as of 2026-12-02) |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/05_sampling_features_sense.md | 140 | untracked | 0 | ORPHAN | Sampling rate, feature richness, cheap metering and Sense-class products for self-learning residential NILM |
| wattprint-fastapi/docs/work/2026-12-02-nilm-self-discovery/research_notes/NILM tự học hộ mới/06_energy_journal_landscape.md | 97 | untracked | 0 | ORPHAN | Energy-journal NILM landscape 2023-2026 (scope-limited pass, 2026-12-02) |
| wattprint-fastapi/docs/work/2026-12-02-remove-old-provider/intent.md | 5 | untracked | 15 | STALE | Remove the old voice/LLM provider, suspend voice |
| wattprint-fastapi/docs/work/2026-12-02-remove-old-provider/plan.md | 10 | untracked | 4 | DUPLICATE,STALE | Plan |
| wattprint-fastapi/docs/work/2026-12-02-remove-old-provider/spec.md | 18 | untracked | 26 | DUPLICATE,STALE | Spec |
| wattprint-fastapi/scripts/README.md | 22 | 2026-11-26 | 86 | - | scripts/ |

## wattprint-nextjs

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-nextjs/.agents/skills/design-system/SKILL.md | 121 | 2026-11-14 | 26 | STALE | Base design system |
| wattprint-nextjs/.agents/skills/find-skills/SKILL.md | 141 | 2026-11-12 | 27 | STALE | Find Skills |
| wattprint-nextjs/.agents/skills/hairline-ui/SKILL.md | 67 | 2026-11-23 | 27 | - | Hairline UI |
| wattprint-nextjs/.agents/skills/next-mono-base/SKILL.md | 65 | 2026-11-11 | 26 | STALE | next-mono-base Conventions & Decision Router |
| wattprint-nextjs/.agents/skills/next-mono-base/references/auth-dal.md | 37 | 2026-11-09 | 2 | STALE | Authentication & Data Access Layer (DAL) |
| wattprint-nextjs/.agents/skills/next-mono-base/references/caching.md | 46 | 2026-11-09 | 3 | STALE | Caching & Lifetimes (`"use cache"`) |
| wattprint-nextjs/.agents/skills/next-mono-base/references/client-state.md | 74 | 2026-11-09 | 24 | STALE | Client State (Zustand) |
| wattprint-nextjs/.agents/skills/next-mono-base/references/interactive.md | 38 | 2026-11-09 | 8 | STALE | Interactive Lists, Filters & Pagination |
| wattprint-nextjs/.agents/skills/next-mono-base/references/mutations.md | 45 | 2026-11-09 | 2 | STALE | Mutations & Invalidation (Server Actions) |
| wattprint-nextjs/.agents/skills/next-mono-base/references/project-structure.md | 67 | 2026-11-09 | 13 | STALE | Project Structure & Boundary Rules |
| wattprint-nextjs/.agents/skills/next-mono-base/references/reads.md | 47 | 2026-11-09 | 2 | STALE | Reading Data (Server-First & DAL) |
| wattprint-nextjs/.agents/skills/shadcn/SKILL.md | 296 | 2026-11-09 | 27 | STALE | shadcn/ui |
| wattprint-nextjs/.agents/skills/shadcn/cli.md | 290 | 2026-11-09 | 2 | STALE | shadcn CLI Reference |
| wattprint-nextjs/.agents/skills/shadcn/customization.md | 211 | 2026-11-09 | 4 | STALE | Customization & Theming |
| wattprint-nextjs/.agents/skills/shadcn/design-system-page.md | 268 | 2026-11-09 | 6 | STALE | The Design System Page |
| wattprint-nextjs/.agents/skills/shadcn/design-system.md | 386 | 2026-11-09 | 66 | STALE | Design Systems from DESIGN.md |
| wattprint-nextjs/.agents/skills/shadcn/mcp.md | 105 | 2026-11-09 | 0 | ORPHAN,STALE | shadcn MCP Server |
| wattprint-nextjs/.agents/skills/shadcn/registry.md | 277 | 2026-11-09 | 4 | STALE | Registry Authoring and Addresses |
| wattprint-nextjs/.agents/skills/shadcn/rules/base-vs-radix.md | 306 | 2026-11-09 | 6 | STALE | Base vs Radix |
| wattprint-nextjs/.agents/skills/shadcn/rules/chat.md | 507 | 2026-11-09 | 6 | STALE | Chat & Messaging |
| wattprint-nextjs/.agents/skills/shadcn/rules/composition.md | 213 | 2026-11-09 | 2 | STALE | Component Composition |
| wattprint-nextjs/.agents/skills/shadcn/rules/forms.md | 192 | 2026-11-09 | 2 | STALE | Forms & Inputs |
| wattprint-nextjs/.agents/skills/shadcn/rules/icons.md | 101 | 2026-11-09 | 2 | STALE | Icons |
| wattprint-nextjs/.agents/skills/shadcn/rules/styling.md | 185 | 2026-11-09 | 6 | STALE | Styling & Customization |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/AGENTS.md | 3810 | 2026-11-12 | 55 | DUPLICATE,STALE | React Best Practices |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/README.md | 123 | 2026-11-12 | 86 | DUPLICATE,STALE | React Best Practices |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/SKILL.md | 149 | 2026-11-12 | 27 | STALE | Vercel React Best Practices |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/_sections.md | 46 | 2026-11-12 | 3 | STALE | Sections |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/_template.md | 28 | 2026-11-12 | 2 | STALE | Rule Title Here |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/advanced-effect-event-deps.md | 56 | 2026-11-12 | 0 | ORPHAN,STALE | Do Not Put Effect Events in Dependency Arrays |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/advanced-event-handler-refs.md | 55 | 2026-11-12 | 0 | ORPHAN,STALE | Store Event Handlers in Refs |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/advanced-init-once.md | 42 | 2026-11-12 | 0 | ORPHAN,STALE | Initialize App Once, Not Per Mount |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/advanced-use-latest.md | 39 | 2026-11-12 | 0 | ORPHAN,STALE | useEffectEvent for Stable Callback Refs |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-api-routes.md | 38 | 2026-11-12 | 0 | ORPHAN,STALE | Prevent Waterfall Chains in API Routes |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-cheap-condition-before-await.md | 37 | 2026-11-12 | 4 | STALE | Check Cheap Conditions Before Async Flags |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-defer-await.md | 82 | 2026-11-12 | 4 | STALE | Defer Await Until Needed |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-dependencies.md | 51 | 2026-11-12 | 0 | ORPHAN,STALE | Dependency-Based Parallelization |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-parallel.md | 28 | 2026-11-12 | 4 | STALE | Promise.all() for Independent Operations |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/async-suspense-boundaries.md | 99 | 2026-11-12 | 0 | ORPHAN,STALE | Strategic Suspense Boundaries |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-analyzable-paths.md | 63 | 2026-11-12 | 0 | ORPHAN,STALE | Prefer Statically Analyzable Paths |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-barrel-imports.md | 60 | 2026-11-12 | 2 | STALE | Avoid Barrel File Imports |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-conditional.md | 31 | 2026-11-12 | 0 | ORPHAN,STALE | Conditional Module Loading |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-defer-third-party.md | 49 | 2026-11-12 | 0 | ORPHAN,STALE | Defer Non-Critical Third-Party Libraries |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-dynamic-imports.md | 35 | 2026-11-12 | 0 | ORPHAN,STALE | Dynamic Imports for Heavy Components |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/bundle-preload.md | 50 | 2026-11-12 | 0 | ORPHAN,STALE | Preload Based on User Intent |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/client-event-listeners.md | 74 | 2026-11-12 | 0 | ORPHAN,STALE | Deduplicate Global Event Listeners |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/client-localstorage-schema.md | 71 | 2026-11-12 | 0 | ORPHAN,STALE | Version and Minimize localStorage Data |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/client-passive-event-listeners.md | 48 | 2026-11-12 | 0 | ORPHAN,STALE | Use Passive Event Listeners for Scrolling Performance |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/client-swr-dedup.md | 56 | 2026-11-12 | 0 | ORPHAN,STALE | Use SWR for Automatic Deduplication |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-batch-dom-css.md | 107 | 2026-11-12 | 0 | ORPHAN,STALE | Avoid Layout Thrashing |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-cache-function-results.md | 80 | 2026-11-12 | 0 | ORPHAN,STALE | Cache Repeated Function Calls |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-cache-property-access.md | 28 | 2026-11-12 | 0 | ORPHAN,STALE | Cache Property Access in Loops |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-cache-storage.md | 70 | 2026-11-12 | 0 | ORPHAN,STALE | Cache Storage API Calls |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-combine-iterations.md | 32 | 2026-11-12 | 0 | ORPHAN,STALE | Combine Multiple Array Iterations |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-early-exit.md | 50 | 2026-11-12 | 0 | ORPHAN,STALE | Early Return from Functions |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-flatmap-filter.md | 60 | 2026-11-12 | 0 | ORPHAN,STALE | Use flatMap to Map and Filter in One Pass |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-hoist-regexp.md | 45 | 2026-11-12 | 0 | ORPHAN,STALE | Hoist RegExp Creation |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-index-maps.md | 37 | 2026-11-12 | 0 | ORPHAN,STALE | Build Index Maps for Repeated Lookups |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-length-check-first.md | 49 | 2026-11-12 | 0 | ORPHAN,STALE | Early Length Check for Array Comparisons |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-min-max-loop.md | 82 | 2026-11-12 | 0 | ORPHAN,STALE | Use Loop for Min/Max Instead of Sort |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-request-idle-callback.md | 105 | 2026-11-12 | 0 | ORPHAN,STALE | Defer Non-Critical Work with requestIdleCallback |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-set-map-lookups.md | 24 | 2026-11-12 | 0 | ORPHAN,STALE | Use Set/Map for O(1) Lookups |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/js-tosorted-immutable.md | 57 | 2026-11-12 | 0 | ORPHAN,STALE | Use toSorted() Instead of sort() for Immutability |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-activity.md | 26 | 2026-11-12 | 0 | ORPHAN,STALE | Use Activity Component for Show/Hide |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-animate-svg-wrapper.md | 47 | 2026-11-12 | 0 | ORPHAN,STALE | Animate SVG Wrapper Instead of SVG Element |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-conditional-render.md | 40 | 2026-11-12 | 0 | ORPHAN,STALE | Use Explicit Conditional Rendering |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-content-visibility.md | 38 | 2026-11-12 | 0 | ORPHAN,STALE | CSS content-visibility for Long Lists |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-hoist-jsx.md | 46 | 2026-11-12 | 0 | ORPHAN,STALE | Hoist Static JSX Elements |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-hydration-no-flicker.md | 82 | 2026-11-12 | 0 | ORPHAN,STALE | Prevent Hydration Mismatch Without Flickering |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-hydration-suppress-warning.md | 30 | 2026-11-12 | 0 | ORPHAN,STALE | Suppress Expected Hydration Mismatches |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-resource-hints.md | 85 | 2026-11-12 | 0 | ORPHAN,STALE | Use React DOM Resource Hints |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-script-defer-async.md | 68 | 2026-11-12 | 0 | ORPHAN,STALE | Use defer or async on Script Tags |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-svg-precision.md | 28 | 2026-11-12 | 0 | ORPHAN,STALE | Optimize SVG Precision |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rendering-usetransition-loading.md | 75 | 2026-11-12 | 0 | ORPHAN,STALE | Use useTransition Over Manual Loading States |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-defer-reads.md | 39 | 2026-11-12 | 0 | ORPHAN,STALE | Defer State Reads to Usage Point |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-dependencies.md | 45 | 2026-11-12 | 0 | ORPHAN,STALE | Narrow Effect Dependencies |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-derived-state-no-effect.md | 40 | 2026-11-12 | 0 | ORPHAN,STALE | Calculate Derived State During Rendering |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-derived-state.md | 29 | 2026-11-12 | 0 | ORPHAN,STALE | Subscribe to Derived State |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-functional-setstate.md | 74 | 2026-11-12 | 0 | ORPHAN,STALE | Use Functional setState Updates |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-lazy-state-init.md | 58 | 2026-11-12 | 0 | ORPHAN,STALE | Use Lazy State Initialization |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-memo-with-default-value.md | 38 | 2026-11-12 | 0 | ORPHAN,STALE | Extract Default Non-primitive Parameter Value from Memoized Component to Constant |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-memo.md | 44 | 2026-11-12 | 0 | ORPHAN,STALE | Extract to Memoized Components |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-move-effect-to-event.md | 45 | 2026-11-12 | 0 | ORPHAN,STALE | Put Interaction Logic in Event Handlers |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-no-inline-components.md | 82 | 2026-11-12 | 0 | ORPHAN,STALE | Don't Define Components Inside Components |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-simple-expression-in-memo.md | 35 | 2026-11-12 | 0 | ORPHAN,STALE | Do not wrap a simple expression with a primitive result type in useMemo |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-split-combined-hooks.md | 64 | 2026-11-12 | 0 | ORPHAN,STALE | Split Combined Hook Computations |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-transitions.md | 40 | 2026-11-12 | 0 | ORPHAN,STALE | Use Transitions for Non-Urgent Updates |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-use-deferred-value.md | 59 | 2026-11-12 | 0 | ORPHAN,STALE | Use useDeferredValue for Expensive Derived Renders |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/rerender-use-ref-transient-values.md | 73 | 2026-11-12 | 0 | ORPHAN,STALE | Use useRef for Transient Values |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-after-nonblocking.md | 73 | 2026-11-12 | 0 | ORPHAN,STALE | Use after() for Non-Blocking Operations |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-auth-actions.md | 96 | 2026-11-12 | 0 | ORPHAN,STALE | Authenticate Server Actions Like API Routes |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-cache-lru.md | 41 | 2026-11-12 | 0 | ORPHAN,STALE | Cross-Request LRU Caching |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-cache-react.md | 76 | 2026-11-12 | 0 | ORPHAN,STALE | Per-Request Deduplication with React.cache() |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-dedup-props.md | 65 | 2026-11-12 | 0 | ORPHAN,STALE | Avoid Duplicate Serialization in RSC Props |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-hoist-static-io.md | 149 | 2026-11-12 | 4 | STALE | Hoist Static I/O to Module Level |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-no-shared-module-state.md | 50 | 2026-11-12 | 0 | ORPHAN,STALE | Avoid Shared Module State for Request Data |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-parallel-fetching.md | 83 | 2026-11-12 | 0 | ORPHAN,STALE | Parallel Data Fetching with Component Composition |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-parallel-nested-fetching.md | 34 | 2026-11-12 | 0 | ORPHAN,STALE | Parallel Nested Data Fetching |
| wattprint-nextjs/.agents/skills/vercel-react-best-practices/rules/server-serialization.md | 38 | 2026-11-12 | 0 | ORPHAN,STALE | Minimize Serialization at RSC Boundaries |
| wattprint-nextjs/.agents/skills/vn-law-check/SKILL.md | 27 | 2026-11-09 | 27 | STALE | VN Web Compliance Audit |
| wattprint-nextjs/.agents/skills/vn-law-check/examples/sample-audit-report.md | 81 | 2026-11-09 | 2 | STALE | Mẫu báo cáo audit pháp lý website |
| wattprint-nextjs/.agents/skills/vn-law-check/references/00-triage.md | 58 | 2026-11-09 | 6 | STALE | Bước 0: Phân loại mức độ trước khi audit |
| wattprint-nextjs/.agents/skills/vn-law-check/references/01-personal-data-protection.md | 79 | 2026-11-09 | 4 | STALE | Checklist 1: Bảo vệ dữ liệu cá nhân |
| wattprint-nextjs/.agents/skills/vn-law-check/references/02-ecommerce.md | 66 | 2026-11-09 | 2 | STALE | Checklist 2: Thương mại điện tử |
| wattprint-nextjs/.agents/skills/vn-law-check/references/03-cybersecurity.md | 30 | 2026-11-09 | 0 | ORPHAN,STALE | Checklist 3: An ninh mạng & lưu trữ dữ liệu |
| wattprint-nextjs/.agents/skills/vn-law-check/references/04-consumer-protection.md | 35 | 2026-11-09 | 2 | STALE | Checklist 4: Bảo vệ người tiêu dùng |
| wattprint-nextjs/.agents/skills/vn-law-check/references/05-advertising.md | 50 | 2026-11-09 | 2 | STALE | Checklist 5: Quảng cáo trực tuyến |
| wattprint-nextjs/.agents/skills/vn-law-check/references/06-electronic-transactions.md | 24 | 2026-11-09 | 2 | STALE | Checklist 6: Giao dịch điện tử / hợp đồng điện tử |
| wattprint-nextjs/.agents/skills/vn-law-check/references/07-ai-transparency.md | 41 | 2026-11-09 | 2 | STALE | Checklist 7: Minh bạch AI (site có chatbot hoặc nội dung do AI tạo) |
| wattprint-nextjs/.agents/skills/vn-law-check/references/08-penalties-reference.md | 45 | 2026-11-09 | 2 | STALE | Checklist 8: Khung xử phạt tham khảo |
| wattprint-nextjs/.agents/skills/vn-law-check/references/09-mobile-app.md | 82 | 2026-11-09 | 2 | STALE | Checklist 9: Mobile app (Android, iOS, React Native, Flutter) |
| wattprint-nextjs/.agents/skills/vn-law-check/sources/legal-references.md | 65 | 2026-11-09 | 3 | STALE | Nguồn pháp luật |
| wattprint-nextjs/AGENTS.md | 52 | 2026-11-13 | 55 | DUPLICATE,STALE | This is NOT the Next.js you know |
| wattprint-nextjs/CLAUDE.md | 43 | 2026-11-23 | 3 | DUPLICATE | Working guidelines |
| wattprint-nextjs/CONTRIBUTING.md | 28 | 2026-11-09 | 4 | STALE | Contributing |
| wattprint-nextjs/README.md | 113 | 2026-11-30 | 86 | - | WattPrint web |
| wattprint-nextjs/REVIEW.md | 25 | 2026-11-23 | 13 | DUPLICATE | Review instructions |
| wattprint-nextjs/apps/dashboard/AGENTS.md | 9 | 2026-11-09 | 55 | DUPLICATE,STALE | This is NOT the Next.js you know |
| wattprint-nextjs/apps/dashboard/README.md | 47 | 2026-11-26 | 85 | - | apps/dashboard |
| wattprint-nextjs/apps/dashboard/config/README.md | 3 | 2026-11-09 | 86 | STALE | config/ |
| wattprint-nextjs/apps/dashboard/features/README.md | 31 | 2026-11-09 | 86 | STALE | features/ |
| wattprint-nextjs/apps/dashboard/lib/README.md | 14 | 2026-11-09 | 86 | STALE | lib/ |
| wattprint-nextjs/apps/keycloak-theme/README.md | 23 | 2026-11-26 | 86 | - | apps/keycloak-theme |
| wattprint-nextjs/apps/web/AGENTS.md | 9 | 2026-11-09 | 55 | DUPLICATE,STALE | This is NOT the Next.js you know |
| wattprint-nextjs/apps/web/README.md | 22 | 2026-11-26 | 86 | - | apps/web |
| wattprint-nextjs/docs/adding-a-feature.md | 198 | 2026-11-11 | 15 | STALE | Adding a Feature: the Playbook |
| wattprint-nextjs/docs/advanced-patterns.md | 460 | 2026-11-09 | 12 | STALE | Advanced Data Fetching, Caching & Production Patterns |
| wattprint-nextjs/docs/authentication.md | 59 | 2026-11-24 | 13 | - | Authentication |
| wattprint-nextjs/docs/client-state.md | 381 | 2026-11-09 | 25 | STALE | Client state with Zustand |
| wattprint-nextjs/docs/data-fetching.md | 448 | 2026-11-09 | 43 | STALE | Data fetching, caching and mutation |
| wattprint-nextjs/docs/debt.md | 228 | 2026-11-30 | 28 | STALE | Debt |
| wattprint-nextjs/docs/demo-video.md | 63 | 2026-11-25 | 4 | - | Demo và video: debt cần trả, checklist, kịch bản |
| wattprint-nextjs/docs/design-system.md | 645 | 2026-11-26 | 66 | DUPLICATE | Design system |
| wattprint-nextjs/docs/handoff.md | 22 | 2026-11-30 | 5 | - | Bàn giao WattPrint |
| wattprint-nextjs/docs/internationalization.md | 28 | 2026-11-13 | 9 | STALE | Internationalization (vi / en) |
| wattprint-nextjs/docs/performance-optimization.md | 309 | 2026-11-11 | 4 | STALE | Frontend Performance, Bundle Optimization & Hydration UX |
| wattprint-nextjs/docs/project-structure.md | 322 | 2026-11-14 | 14 | STALE | Project Structure and Monorepo Architecture |
| wattprint-nextjs/docs/providers.md | 37 | 2026-11-19 | 26 | STALE | Provider: Keycloak + FastAPI |
| wattprint-nextjs/docs/routing-and-layouts.md | 499 | 2026-11-11 | 13 | STALE | Routing, Layouts & Route Segments |
| wattprint-nextjs/docs/superpowers/plans/2026-10-27-keycloak-provider.md | 453 | 2026-11-09 | 0 | ORPHAN,STALE | Keycloak Auth Provider & Docker Stack Implementation Plan |
| wattprint-nextjs/docs/superpowers/specs/2026-10-27-keycloak-provider-design.md | 236 | 2026-11-09 | 1 | STALE | Keycloak Auth Provider & Standalone Docker Stack Design |
| wattprint-nextjs/docs/work/2026-11-20-copilot-widgets/intent.md | 31 | 2026-11-22 | 15 | - | Intent: Wappi's answer widgets, one contract that does not break |
| wattprint-nextjs/docs/work/2026-11-20-copilot-widgets/plan.md | 149 | 2026-11-22 | 4 | - | Wappi answer widgets Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-20-copilot-widgets/spec.md | 68 | 2026-11-22 | 26 | - | Spec: Wappi's answer widgets, one contract that does not break |
| wattprint-nextjs/docs/work/2026-11-21-ai-forecast-anomaly/intent.md | 31 | 2026-11-22 | 15 | - | Intent: Dự báo và phát hiện bất thường bằng AI theo ngữ cảnh |
| wattprint-nextjs/docs/work/2026-11-21-ai-forecast-anomaly/plan.md | 448 | 2026-11-22 | 4 | - | AI forecast and anomaly, wave 1: Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-21-ai-forecast-anomaly/spec.md | 258 | 2026-11-22 | 26 | - | PRD: Dự báo và phát hiện bất thường theo ngữ cảnh (AI) cho WattPrint |
| wattprint-nextjs/docs/work/2026-11-21-alert-settings/intent.md | 32 | 2026-11-22 | 15 | - | Intent: Set and manage alerts by hand or through Wappi |
| wattprint-nextjs/docs/work/2026-11-21-alert-settings/plan.md | 152 | 2026-11-22 | 4 | - | Alert settings Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-21-alert-settings/spec.md | 75 | 2026-11-22 | 26 | - | Spec: Set and manage alerts by hand or through Wappi |
| wattprint-nextjs/docs/work/2026-11-21-alerts-v2/plan.md | 45 | 2026-11-22 | 4 | - | Alerts v2 Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-21-alerts-v2/spec.md | 74 | 2026-11-22 | 26 | - | Spec: Alerts v2: one place, money first, device on/off, a designed builder |
| wattprint-nextjs/docs/work/2026-11-22-alerts-v3/intent.md | 41 | 2026-11-22 | 15 | - | Intent: Alerts v3, a page with one flow |
| wattprint-nextjs/docs/work/2026-11-22-alerts-v3/plan.md | 121 | 2026-11-22 | 4 | - | Alerts v3 Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-22-alerts-v3/spec.md | 87 | 2026-11-22 | 26 | - | Spec: Alerts v3, what happened, what is watched, add one |
| wattprint-nextjs/docs/work/2026-11-22-public-domains/dns-request.md | 22 | 2026-11-22 | 0 | ORPHAN | Yêu cầu tạo bản ghi DNS cho dự án WattPrint |
| wattprint-nextjs/docs/work/2026-11-22-public-domains/intent.md | 22 | 2026-11-22 | 15 | - | Intent: public domains for WattPrint |
| wattprint-nextjs/docs/work/2026-11-22-public-domains/plan.md | 46 | 2026-11-22 | 4 | - | Plan: public domains for WattPrint |
| wattprint-nextjs/docs/work/2026-11-22-public-domains/spec.md | 30 | 2026-11-22 | 26 | - | Spec: public domains for WattPrint |
| wattprint-nextjs/docs/work/2026-11-23-debt-watch-status/review.md | 15 | 2026-11-23 | 7 | - | Review: three debt items (lane M) |
| wattprint-nextjs/docs/work/2026-11-23-debt-watch-status/spec.md | 18 | 2026-11-23 | 26 | - | Spec: pay three debt items (lane M) |
| wattprint-nextjs/docs/work/2026-11-23-device-ai/intent.md | 32 | 2026-11-24 | 15 | - | Intent: Bất thường và dự báo theo từng thiết bị |
| wattprint-nextjs/docs/work/2026-11-23-device-ai/plan-change2.md | 22 | 2026-11-24 | 0 | ORPHAN | Plan: Change 2 — dự báo, lý do, độ chắc chắn và lời khuyên theo thiết bị |
| wattprint-nextjs/docs/work/2026-11-23-device-ai/plan-change3.md | 27 | 2026-11-24 | 0 | ORPHAN | Plan: Change 3 — giải thích dự báo thiết bị "so với bình thường" |
| wattprint-nextjs/docs/work/2026-11-23-device-ai/plan.md | 80 | 2026-11-24 | 4 | - | Device AI, change 1 (device anomaly): Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-23-device-ai/spec.md | 106 | 2026-11-24 | 26 | - | Spec: Bất thường và dự báo theo từng thiết bị |
| wattprint-nextjs/docs/work/2026-11-23-indoor-sensors/intent.md | 28 | 2026-11-24 | 15 | - | Intent: Cảm biến trong nhà (gói Pro) cho dự báo và bất thường |
| wattprint-nextjs/docs/work/2026-11-23-indoor-sensors/plan.md | 18 | 2026-11-24 | 4 | - | Plan: Cảm biến trong nhà (gói Pro) |
| wattprint-nextjs/docs/work/2026-11-23-indoor-sensors/spec.md | 98 | 2026-11-24 | 26 | - | Spec: Cảm biến trong nhà (gói Pro) cho dự báo và bất thường |
| wattprint-nextjs/docs/work/2026-11-23-voice-wappi-chat-fixes/intent.md | 14 | 2026-11-24 | 15 | - | Intent: Wappi in voice mode, chat fixes, watch-status debt |
| wattprint-nextjs/docs/work/2026-11-23-voice-wappi-chat-fixes/plan.md | 13 | 2026-11-24 | 4 | DUPLICATE | Plan |
| wattprint-nextjs/docs/work/2026-11-23-voice-wappi-chat-fixes/review.md | 17 | 2026-11-24 | 7 | DUPLICATE | Review |
| wattprint-nextjs/docs/work/2026-11-23-voice-wappi-chat-fixes/spec.md | 27 | 2026-11-24 | 26 | DUPLICATE | Spec |
| wattprint-nextjs/docs/work/2026-11-24-ci-build-no-backend/review.md | 7 | 2026-11-24 | 7 | - | Review: CI build without a backend |
| wattprint-nextjs/docs/work/2026-11-24-ci-build-no-backend/spec.md | 22 | 2026-11-24 | 26 | - | CI build without a backend (lane M, bug fix) |
| wattprint-nextjs/docs/work/2026-11-24-demo-flow/review.md | 16 | 2026-11-24 | 7 | - | Review: demo flow, sidebar demo row, fetch at request time |
| wattprint-nextjs/docs/work/2026-11-24-demo-flow/spec.md | 28 | 2026-11-24 | 26 | - | Shorter demo flow, demo row in the sidebar, fetch at request time |
| wattprint-nextjs/docs/work/2026-11-24-demo-readiness/intent.md | 30 | 2026-11-25 | 15 | - | Intent: demo readiness |
| wattprint-nextjs/docs/work/2026-11-24-demo-readiness/plan.md | 165 | 2026-11-25 | 4 | - | Demo Readiness Implementation Plan |
| wattprint-nextjs/docs/work/2026-11-24-demo-readiness/review.md | 21 | 2026-11-25 | 7 | - | Review: demo readiness |
| wattprint-nextjs/docs/work/2026-11-24-demo-readiness/spec.md | 33 | 2026-11-25 | 26 | - | Spec: demo readiness |
| wattprint-nextjs/docs/work/2026-11-24-device-cost-disclosure/review.md | 14 | 2026-11-24 | 7 | - | Review: cost by device, forecast on demand |
| wattprint-nextjs/docs/work/2026-11-24-device-cost-disclosure/spec.md | 29 | 2026-11-24 | 26 | - | Cost by device: forecast on demand (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-echo-shape/review.md | 3 | 2026-11-24 | 7 | - | Review: echo shape trim (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-echo-shape/spec.md | 13 | 2026-11-24 | 26 | - | Spec (lane M): echo_run repeats join into one run |
| wattprint-nextjs/docs/work/2026-11-24-expect-mean-centre/review.md | 24 | 2026-11-24 | 7 | - | Review: the expected-usage model's centre is the hour's mean |
| wattprint-nextjs/docs/work/2026-11-24-expect-mean-centre/spec.md | 56 | 2026-11-24 | 26 | - | Spec: the expected-usage model's centre is the hour's mean |
| wattprint-nextjs/docs/work/2026-11-24-forecast-tile-and-card-links/review.md | 12 | 2026-11-24 | 7 | - | Review: bill forecast tile compact, card links |
| wattprint-nextjs/docs/work/2026-11-24-forecast-tile-and-card-links/spec.md | 25 | 2026-11-24 | 26 | - | Bill forecast tile compact; card links redesigned (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-plan-builder-compact/review.md | 24 | 2026-11-24 | 7 | - | Review: plan builder compact |
| wattprint-nextjs/docs/work/2026-11-24-plan-builder-compact/spec.md | 34 | 2026-11-24 | 26 | - | Plan builder made compact (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-plan-device-weather/review.md | 34 | 2026-11-24 | 7 | - | Review: a plan's device results against the device's weather-aware expectation |
| wattprint-nextjs/docs/work/2026-11-24-plan-device-weather/spec.md | 36 | 2026-11-24 | 26 | - | Spec: a plan's device results against the device's weather-aware expectation |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/intent.md | 46 | 2026-11-24 | 15 | - | Intent: savings plan (kế hoạch tiết kiệm) |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/plan-change2.md | 15 | 2026-11-24 | 0 | ORPHAN | Plan, change 2: plans on the backend |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/plan-change3.md | 18 | 2026-11-24 | 0 | ORPHAN | Plan, change 3 |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/plan.md | 24 | 2026-11-24 | 4 | - | Plan: savings plan |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/research.md | 82 | 2026-11-24 | 3 | - | Research: savings plan from NILM data only |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/review.md | 105 | 2026-11-24 | 7 | - | Review: savings plan |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/spec-change2.md | 90 | 2026-11-24 | 2 | - | Spec, change 2: savings plans stored on the backend |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/spec-change3.md | 59 | 2026-11-24 | 1 | - | Spec, change 3: plan history, demo plans, UX pass |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/spec-debt.md | 34 | 2026-11-24 | 1 | - | Spec, debt pass (lane L): pay the savings-plan, change-3 and audit debt |
| wattprint-nextjs/docs/work/2026-11-24-savings-plan/spec.md | 147 | 2026-11-24 | 26 | - | Spec: savings plan (kế hoạch tiết kiệm) |
| wattprint-nextjs/docs/work/2026-11-24-skeletons-and-nilm-accuracy/review.md | 22 | 2026-11-24 | 7 | - | Review: skeletons at real size, NILM accuracy per device, NILM-only guard |
| wattprint-nextjs/docs/work/2026-11-24-skeletons-and-nilm-accuracy/spec.md | 33 | 2026-11-24 | 26 | - | Skeletons at real size; NILM accuracy per device; device figures from NILM only (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-statistics-money-tiles/review.md | 14 | 2026-11-24 | 7 | - | Review: statistics money tiles |
| wattprint-nextjs/docs/work/2026-11-24-statistics-money-tiles/spec.md | 29 | 2026-11-24 | 26 | - | Statistics: money tiles tidied (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-wappi-plan-handoff/review.md | 29 | 2026-11-24 | 7 | - | Review: Wappi's plans hand off to the plan page |
| wattprint-nextjs/docs/work/2026-11-24-wappi-plan-handoff/spec.md | 28 | 2026-11-24 | 26 | - | Spec: Wappi's plans hand off to the plan page |
| wattprint-nextjs/docs/work/2026-11-24-weather-source/review.md | 7 | 2026-11-24 | 7 | - | Review, weather source (lane M) |
| wattprint-nextjs/docs/work/2026-11-24-weather-source/spec.md | 11 | 2026-11-24 | 26 | - | Spec (lane M): say where and from whom the demo home's weather comes |
| wattprint-nextjs/docs/work/2026-11-25-landing-redesign/handoff.md | 56 | 2026-11-25 | 5 | - | Handoff: landing rebuild and what is still open (2026-11-25) |
| wattprint-nextjs/docs/work/2026-11-25-landing-redesign/intent.md | 36 | 2026-11-25 | 15 | - | Intent: landing, auth rail and legal pages, rebuilt |
| wattprint-nextjs/docs/work/2026-11-25-landing-redesign/plan.md | 16 | 2026-11-25 | 4 | - | Plan: landing rebuild |
| wattprint-nextjs/docs/work/2026-11-25-landing-redesign/review.md | 60 | 2026-11-25 | 7 | - | Review: landing rebuild |
| wattprint-nextjs/docs/work/2026-11-25-landing-redesign/spec.md | 50 | 2026-11-25 | 26 | - | Spec: landing rebuild (apps/web) |
| wattprint-nextjs/docs/work/2026-11-26-citation-order/spec.md | 6 | 2026-11-26 | 26 | - | Citation order |
| wattprint-nextjs/docs/work/2026-11-26-copilot-delete/review.md | 23 | 2026-11-26 | 7 | - | Review: copilot delete (lane M) |
| wattprint-nextjs/docs/work/2026-11-26-copilot-delete/spec.md | 28 | 2026-11-26 | 26 | - | Deleting a Wappi chat must stick (lane M) |
| wattprint-nextjs/docs/work/2026-11-28-privacy-consent-ui/plan.md | 7 | 2026-11-28 | 4 | DUPLICATE | Plan |
| wattprint-nextjs/docs/work/2026-11-28-privacy-consent-ui/review.md | 15 | 2026-11-28 | 7 | DUPLICATE | Review |
| wattprint-nextjs/docs/work/2026-11-28-privacy-consent-ui/spec.md | 19 | 2026-11-28 | 26 | STALE | Privacy consent UI (Đ3-W1..W6), lane L |
| wattprint-nextjs/docs/work/2026-11-28-privacy-page/notes.md | 24 | 2026-11-28 | 1 | STALE | Privacy page (Đ6), spec and plan |
| wattprint-nextjs/packages/auth/README.md | 9 | 2026-11-26 | 86 | - | @workspace/auth |
| wattprint-nextjs/packages/eslint-config/README.md | 3 | 2026-11-09 | 86 | STALE | `@workspace/eslint-config` |
| wattprint-nextjs/packages/typescript-config/README.md | 3 | 2026-11-09 | 86 | STALE | `@workspace/typescript-config` |
| wattprint-nextjs/packages/ui-patterns/README.md | 5 | 2026-11-26 | 86 | - | @workspace/ui-patterns |
| wattprint-nextjs/packages/ui/README.md | 12 | 2026-11-26 | 86 | - | @workspace/ui |

## wattprint-expo

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-expo/.agents/skills/wattprint-base/SKILL.md | 9 | 2026-11-30 | 26 | - | WattPrint Expo conventions |
| wattprint-expo/.superpowers/sdd/2026-10-24-expo-base/finish-report.md | 13 | untracked | 0 | ORPHAN | Finish report |
| wattprint-expo/.superpowers/sdd/uniwind-fix/audit.md | 70 | untracked | 5 | - | Audit: Uniwind native-compat of wattprint-expo UI (reviewer report, condensed; evidence = skill docs + installed sources) |
| wattprint-expo/AGENTS.md | 116 | 2026-11-30 | 55 | - | Agent instructions |
| wattprint-expo/CLAUDE.md | 32 | 2026-10-26 | 3 | DUPLICATE,STALE | Working guidelines |
| wattprint-expo/README.md | 279 | 2026-11-30 | 86 | - | Wattprint |
| wattprint-expo/REVIEW.md | 26 | 2026-11-23 | 13 | DUPLICATE | Review instructions |
| wattprint-expo/claude-config-summary.md | 33 | 2026-10-24 | 6 | STALE | Cấu hình Claude global (tóm tắt) |
| wattprint-expo/docs/architecture.md | 59 | 2026-11-01 | 24 | STALE | Architecture |
| wattprint-expo/docs/client-state.md | 263 | 2026-11-09 | 25 | STALE | Client state |
| wattprint-expo/docs/components.md | 259 | 2026-10-26 | 20 | STALE | Components and composition |
| wattprint-expo/docs/data-fetching.md | 34 | 2026-11-24 | 43 | - | Data fetching |
| wattprint-expo/docs/design-system.md | 407 | 2026-10-30 | 66 | DUPLICATE,STALE | Design system |
| wattprint-expo/docs/performance.md | 159 | 2026-11-09 | 15 | STALE | Performance |
| wattprint-expo/docs/superpowers/HANDOFF.md | 109 | 2026-10-26 | 10 | STALE | HANDOFF: wattprint-expo (refreshed 2026-10-26) |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-auth-session-store.md | 38 | 2026-11-01 | 2 | STALE | Auth and session store |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-chat-streaming.md | 32 | 2026-10-25 | 1 | STALE | Chat streaming |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-design-system-findings.md | 53 | 2026-10-25 | 2 | STALE | Design-system findings |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-per-tab-error-boundary.md | 31 | 2026-10-26 | 1 | STALE | Per-tab ErrorBoundary |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-production-env-build-check.md | 30 | 2026-10-26 | 1 | STALE | Production-env build check |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-query-persistence-spike.md | 35 | 2026-10-26 | 1 | STALE | Query persistence spike |
| wattprint-expo/docs/superpowers/backlog/2026-10-25-release-first-frame-theme-flash.md | 33 | 2026-10-25 | 1 | STALE | First-frame theme flash in a release build |
| wattprint-expo/docs/superpowers/backlog/2026-10-26-cmake-policy-env-option.md | 27 | 2026-10-26 | 1 | STALE | CMake policy environment variable |
| wattprint-expo/docs/superpowers/backlog/2026-10-26-font-scale-and-dark-switch-findings.md | 28 | 2026-10-26 | 1 | STALE | Font scale and dark Switch findings |
| wattprint-expo/docs/superpowers/backlog/2026-10-26-phase-bc-review-deferred.md | 31 | 2026-10-26 | 1 | STALE | Phase B and C review: deferred nice-to-have items |
| wattprint-expo/docs/superpowers/backlog/2026-10-26-victory-native-43-upgrade.md | 26 | 2026-10-26 | 4 | STALE | victory-native 43 upgrade |
| wattprint-expo/docs/superpowers/backlog/README.md | 33 | 2026-10-26 | 86 | STALE | Backlog |
| wattprint-expo/docs/superpowers/reports/2026-10-25-base-and-data-layer.md | 74 | 2026-11-30 | 2 | - | Base and data layer report |
| wattprint-expo/docs/superpowers/reports/2026-10-25-vercel-rn-audit.md | 95 | 2026-10-26 | 1 | STALE | Vercel RN / React / composition skills audit (2026-10-25) |
| wattprint-expo/docs/superpowers/reports/2026-10-25-wave-c.md | 64 | 2026-11-30 | 2 | - | Wave C report |
| wattprint-expo/docs/superpowers/reports/2026-10-26-smarthome-ui-demo.md | 113 | 2026-11-30 | 2 | - | Smarthome UI demo report |
| wattprint-expo/docs/superpowers/reports/2026-11-01-fastapi-jwt-auth.md | 74 | 2026-11-01 | 2 | STALE | FastAPI JWT auth migration (report) |
| wattprint-expo/docs/superpowers/reports/README.md | 44 | 2026-11-30 | 86 | - | Reports |
| wattprint-expo/docs/superpowers/specs/2026-10-24-expo-base-design.md | 109 | 2026-10-24 | 1 | STALE | Expo base project: design |
| wattprint-expo/docs/superpowers/specs/2026-10-25-data-architecture-design.md | 73 | 2026-10-26 | 7 | STALE | Data layer, architecture and benchmarks: design |
| wattprint-expo/docs/superpowers/specs/2026-10-26-smarthome-ui-demo-design.md | 71 | 2026-10-26 | 2 | STALE | Smarthome dashboard and energy tracking: UI-only demo (design) |
| wattprint-expo/docs/work/2026-11-23-scheme-per-env/review.md | 11 | 2026-11-24 | 7 | - | Review (lane M) |
| wattprint-expo/docs/work/2026-11-23-scheme-per-env/spec.md | 18 | 2026-11-24 | 26 | - | Spec (lane M): a URL scheme per build, the public realm by default |

## wattprint-agent

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-agent/AGENTS.md | 53 | 2026-11-30 | 55 | - | Hướng dẫn làm việc với AI Agent Superset Standalone |
| wattprint-agent/CLAUDE.md | 1 | 2026-11-23 | 3 | - | @AGENTS.md |
| wattprint-agent/README.md | 143 | 2026-11-27 | 85 | - | AI Agent Superset Standalone |
| wattprint-agent/REVIEW.md | 24 | 2026-11-23 | 13 | DUPLICATE | Review instructions |
| wattprint-agent/backend/README.md | 36 | 2026-11-27 | 85 | - | backend/ |
| wattprint-agent/docs/handbook/README.md | 29 | 2026-11-20 | 85 | - | Handbook |
| wattprint-agent/docs/handbook/docker.md | 68 | 2026-11-20 | 2 | - | Chạy stack bằng Docker Compose |
| wattprint-agent/docs/handbook/du-lieu-va-migration.md | 33 | 2026-11-20 | 6 | - | Dữ liệu và migration |
| wattprint-agent/docs/handbook/frontend/README.md | 140 | 2026-11-20 | 85 | DUPLICATE | Frontend |
| wattprint-agent/docs/handbook/hanh-vi-api.md | 32 | 2026-11-20 | 6 | - | Hành vi chung của API |
| wattprint-agent/docs/handbook/kien-truc.md | 43 | 2026-11-20 | 4 | - | Kiến trúc ứng dụng |
| wattprint-agent/docs/handbook/modules/agent_package.md | 26 | 2026-11-20 | 4 | - | Gói agent dùng chung (`backend/agent_package`) |
| wattprint-agent/docs/handbook/modules/business_model/README.md | 22 | 2026-11-20 | 85 | - | Module `business_model` |
| wattprint-agent/docs/handbook/modules/business_model/api-canvas.md | 5 | 2026-11-14 | 1 | STALE | API lưu canvas |
| wattprint-agent/docs/handbook/modules/business_model/api-doc-mo-hinh.md | 9 | 2026-11-14 | 4 | STALE | API đọc mô hình nghiệp vụ |
| wattprint-agent/docs/handbook/modules/business_model/api-lineage.md | 12 | 2026-11-14 | 1 | STALE | API cạnh lineage |
| wattprint-agent/docs/handbook/modules/business_model/api-mien-nghiep-vu.md | 12 | 2026-11-20 | 4 | - | API miền nghiệp vụ |
| wattprint-agent/docs/handbook/modules/business_model/api-tang-du-lieu.md | 16 | 2026-11-14 | 1 | STALE | API tầng dữ liệu |
| wattprint-agent/docs/handbook/modules/business_model/du-lieu.md | 18 | 2026-11-14 | 16 | STALE | Mô hình dữ liệu của `business_model` |
| wattprint-agent/docs/handbook/modules/conversation/README.md | 39 | 2026-11-20 | 85 | - | Conversation |
| wattprint-agent/docs/handbook/modules/conversation/api-danh-gia.md | 12 | 2026-11-16 | 1 | STALE | API đánh giá lượt |
| wattprint-agent/docs/handbook/modules/conversation/api-hoi-thoai.md | 29 | 2026-11-16 | 1 | STALE | API hội thoại |
| wattprint-agent/docs/handbook/modules/conversation/api-luot-hoi-dap.md | 30 | 2026-11-20 | 6 | - | API lượt hỏi đáp |
| wattprint-agent/docs/handbook/modules/conversation/du-lieu.md | 53 | 2026-11-20 | 16 | - | Dữ liệu conversation |
| wattprint-agent/docs/handbook/modules/conversation/ghi-luot-tu-pipeline.md | 60 | 2026-11-20 | 7 | - | Ghi lượt từ pipeline chat |
| wattprint-agent/docs/handbook/modules/data_dictionary/README.md | 35 | 2026-11-14 | 85 | STALE | Module `data_dictionary` |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-doc-tu-dien.md | 40 | 2026-11-14 | 4 | STALE | API đọc từ điển của bảng |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-luu-tu-dien-bang.md | 44 | 2026-11-13 | 1 | STALE | API lưu từ điển mức bảng |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-luu-tu-dien-cot.md | 44 | 2026-11-13 | 1 | STALE | API lưu từ điển mức cột |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-thong-ke-ket-noi.md | 34 | 2026-11-14 | 2 | STALE | API thống kê từ điển của một kết nối |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-tong-quan-ket-noi.md | 23 | 2026-11-14 | 3 | STALE | API tổng quan từ điển của một kết nối |
| wattprint-agent/docs/handbook/modules/data_dictionary/api-tu-dong-dien.md | 53 | 2026-11-13 | 4 | STALE | API tự động điền từ điển bằng AI |
| wattprint-agent/docs/handbook/modules/data_dictionary/du-lieu.md | 113 | 2026-11-14 | 16 | STALE | Mô hình dữ liệu của `data_dictionary` |
| wattprint-agent/docs/handbook/modules/data_lineage/README.md | 16 | 2026-11-14 | 85 | STALE | Module `data_lineage` |
| wattprint-agent/docs/handbook/modules/data_lineage/api-do-thi.md | 7 | 2026-11-14 | 2 | STALE | Đọc đồ thị Data Lineage |
| wattprint-agent/docs/handbook/modules/data_lineage/api-quan-ly.md | 15 | 2026-11-14 | 5 | STALE | Quản lý phép biến đổi |
| wattprint-agent/docs/handbook/modules/data_lineage/api-xem-truoc.md | 9 | 2026-11-14 | 2 | STALE | Xem trước SQL và đọc SQL view |
| wattprint-agent/docs/handbook/modules/data_lineage/du-lieu.md | 15 | 2026-11-14 | 16 | STALE | Dữ liệu Data Lineage |
| wattprint-agent/docs/handbook/modules/database_connection/README.md | 23 | 2026-11-14 | 86 | STALE | Module `database_connection` |
| wattprint-agent/docs/handbook/modules/database_connection/api-cap-nhat-xoa-ket-noi.md | 13 | 2026-11-14 | 1 | STALE | API cập nhật hoặc xóa kết nối |
| wattprint-agent/docs/handbook/modules/database_connection/api-dang-ky-ket-noi.md | 27 | 2026-11-14 | 1 | STALE | API đăng ký kết nối database nguồn |
| wattprint-agent/docs/handbook/modules/database_connection/api-doc-metadata.md | 22 | 2026-11-14 | 1 | STALE | API đọc kết nối và metadata |
| wattprint-agent/docs/handbook/modules/database_connection/api-dong-bo-metadata.md | 25 | 2026-11-14 | 1 | STALE | API đồng bộ schema, bảng và cột |
| wattprint-agent/docs/handbook/modules/database_connection/api-kiem-tra-ket-noi.md | 22 | 2026-11-13 | 1 | STALE | API kiểm tra kết nối database nguồn |
| wattprint-agent/docs/handbook/modules/database_connection/api-pham-vi-metadata.md | 20 | 2026-11-14 | 6 | STALE | Phạm vi metadata của kết nối |
| wattprint-agent/docs/handbook/modules/database_connection/du-lieu.md | 23 | 2026-11-14 | 16 | STALE | Mô hình dữ liệu của `database_connection` |
| wattprint-agent/docs/handbook/modules/expert_rule_management/README.md | 9 | 2026-11-20 | 86 | - | Expert Rule Management |
| wattprint-agent/docs/handbook/modules/expert_rule_management/api-quan-ly.md | 20 | 2026-11-20 | 5 | - | API quản lý expert rule |
| wattprint-agent/docs/handbook/modules/expert_rule_management/du-lieu.md | 15 | 2026-11-20 | 16 | - | Dữ liệu expert rule |
| wattprint-agent/docs/handbook/modules/glossary_management/README.md | 9 | 2026-11-20 | 86 | - | Glossary Management |
| wattprint-agent/docs/handbook/modules/glossary_management/api-quan-ly.md | 21 | 2026-11-20 | 5 | - | API quản lý thuật ngữ |
| wattprint-agent/docs/handbook/modules/glossary_management/du-lieu.md | 18 | 2026-11-20 | 15 | - | Dữ liệu glossary và quan hệ ngữ nghĩa |
| wattprint-agent/docs/handbook/modules/metric_management/README.md | 9 | 2026-11-14 | 85 | STALE | Metric Management |
| wattprint-agent/docs/handbook/modules/metric_management/api-dong-bo-superset.md | 16 | 2026-11-14 | 2 | STALE | API đồng bộ Superset |
| wattprint-agent/docs/handbook/modules/metric_management/api-quan-ly.md | 15 | 2026-11-20 | 5 | - | API quản lý metric |
| wattprint-agent/docs/handbook/modules/metric_management/du-lieu.md | 12 | 2026-11-20 | 16 | - | Dữ liệu và migration Metric Management |
| wattprint-agent/docs/handbook/modules/own_knowledge/README.md | 11 | 2026-11-14 | 86 | STALE | Own Knowledge |
| wattprint-agent/docs/handbook/modules/own_knowledge/api-admin.md | 16 | 2026-11-14 | 2 | STALE | API admin review và chuyển thành hệ thống |
| wattprint-agent/docs/handbook/modules/own_knowledge/api-agent.md | 18 | 2026-11-14 | 1 | STALE | API AI Agent push và đọc kho riêng |
| wattprint-agent/docs/handbook/modules/own_knowledge/du-lieu.md | 15 | 2026-11-14 | 16 | STALE | Dữ liệu own knowledge |
| wattprint-agent/docs/handbook/modules/text2sql/README.md | 47 | 2026-11-20 | 85 | - | Text2SQL: chỉ mục tri thức và truy hồi |
| wattprint-agent/docs/handbook/modules/text2sql/api-chat.md | 334 | 2026-11-20 | 11 | - | Hỏi đáp: `POST /api/v1/text2sql/chat` và `POST /api/v1/text2sql/chat/stream` |
| wattprint-agent/docs/handbook/modules/text2sql/api-ingestion-jobs.md | 43 | 2026-11-16 | 5 | STALE | API job ingestion của Text2SQL |
| wattprint-agent/docs/handbook/modules/text2sql/api-ingestion-retrieve.md | 35 | 2026-11-16 | 4 | STALE | API ingestion và retrieve của Text2SQL |
| wattprint-agent/docs/handbook/modules/text2sql/bieu-do.md | 113 | 2026-11-20 | 7 | - | Biểu đồ của kết quả truy vấn |
| wattprint-agent/docs/handbook/modules/text2sql/danh-gia-chay-that.md | 93 | 2026-11-20 | 6 | - | Text2SQL: chạy đánh giá trên database nguồn và LLM thật |
| wattprint-agent/docs/handbook/modules/text2sql/du-lieu.md | 48 | 2026-11-20 | 16 | - | Dữ liệu của text2sql |
| wattprint-agent/docs/handbook/modules/text2sql/embed-retrieve.md | 115 | 2026-11-20 | 3 | - | Embed và retrieve metric cho Text2SQL |
| wattprint-agent/docs/handbook/modules/text2sql/worker-ingestion.md | 74 | 2026-11-16 | 8 | STALE | Worker và hàng đợi ingestion |
| wattprint-agent/docs/handbook/quy-uoc-code.md | 28 | 2026-11-20 | 7 | - | Quy ước code và tài liệu |
| wattprint-agent/docs/reports/2026-11-19-ket-qua-chay-that-text2sql.md | 272 | 2026-11-20 | 2 | - | Kết quả chạy thật route chat text2sql (database nguồn và LLM thật) |
| wattprint-agent/docs/reports/2026-11-19-taxonomy-cau-hoi-benchmark.md | 942 | 2026-11-30 | 3 | - | Taxonomy câu hỏi cho benchmark hỏi đáp số liệu (kho thời tiết) |
| wattprint-agent/docs/reports/2026-11-20-nghien-cuu-tool-docs-bang-doc-va-context.md | 1180 | 2026-11-20 | 0 | ORPHAN | Nghiên cứu: tài liệu công cụ, giải mã lỗi, bảng dọc và mở rộng context cho agent text2sql |
| wattprint-agent/docs/reports/2026-11-20-thiet-ke-tra-loi-stream-bieu-do.md | 1491 | 2026-11-30 | 6 | - | Thiết kế: câu trả lời tự nhiên, stream câu trả lời và bộ biểu đồ cho agent (tab "Hỏi dữ liệu") |
| wattprint-agent/docs/reports/README.md | 9 | 2026-11-20 | 86 | - | Báo cáo |
| wattprint-agent/frontend/AGENTS.md | 9 | 2026-11-13 | 55 | DUPLICATE,STALE | This is NOT the Next.js you know |
| wattprint-agent/frontend/README.md | 32 | 2026-11-27 | 85 | DUPLICATE | Frontend |
| wattprint-agent/simulation/airflow/README.md | 17 | 2026-11-13 | 86 | STALE | Airflow weather warehouse |

## wattprint-document

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-document/AI26C0062/final-review/AI26C0062 - WattPrint - Final.pdf | - | no git | 0 | DUPLICATE,ORPHAN | AI26C0062 - WattPrint - Final |
| wattprint-document/AI26C0062/final-review/AI26C0062 - WattPrint - Final.pptx | - | no git | 0 | DUPLICATE,ORPHAN | AI26C0062 - WattPrint - Final |
| wattprint-document/AI26C0062/wappi-assets/avatar-core-LICENSE.txt | 21 | no git | 0 | ORPHAN | MIT License |

## wattprint-video

| path | lines | last commit | refs | flags | title |
|---|---:|---|---:|---|---|
| wattprint-video/KICH-BAN.md | 136 | 2026-11-29 | 1 | STALE | WattPrint – Video giới thiệu sản phẩm (3:00) – KỊCH BẢN v1 |
| wattprint-video/remotion/README.md | 16 | 2026-11-29 | 86 | STALE | Video giới thiệu WattPrint |

## Duplicate pairs (>80% line overlap)

- wattprint-agent/frontend/AGENTS.md <-> wattprint-nextjs/apps/dashboard/AGENTS.md (Jaccard 1.0)
- wattprint-agent/frontend/AGENTS.md <-> wattprint-nextjs/apps/web/AGENTS.md (Jaccard 1.0)
- wattprint-nextjs/apps/dashboard/AGENTS.md <-> wattprint-nextjs/apps/web/AGENTS.md (Jaccard 1.0)

## Superseded map

- wattprint-fastapi/docs/superpowers/plans/2026-11-17-nilm-pipeline-multi-home.md -> docs/work/2026-11-30-nilm-* (later NILM folders)
- wattprint-fastapi/docs/superpowers/specs/2026-11-28-privacy-data-flow.md -> docs/work/2026-11-28-privacy-load-data (final-proposal 2026-11-29)
- wattprint-fastapi/docs/superpowers/specs/2026-11-28-privacy-data-flow.pdf -> docs/work/2026-11-28-privacy-load-data (final-proposal 2026-11-29)
