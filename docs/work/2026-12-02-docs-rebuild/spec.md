# Spec: dựng lại tài liệu WattPrint

**Intent.** Mỗi repo chỉ giữ một bộ tài liệu, là bản mới nhất. Mọi câu về hệ thống phải có nguồn là code hoặc service đang chạy. Có ba bảng đối chiếu yêu cầu cho ba môn: SOA, Lập trình Web nâng cao và BA. Các file thừa có kiểm chứng bị xóa, xóa xong không để lại link gãy.
Duyệt: user giao quyền, 2026-12-02. Lane L. Chuẩn viết: memory `documentation-writing-standard` (technical-writing + unslop, ngắn, bảng và sơ đồ, chỉ giữ bản cuối).

## Giả định

| # | Giả định |
|---|---|
| G1 | Chỉ bắt đầu khi lane remove-old-provider qua R1. Không sửa file mà lane đó đang sửa |
| G2 | Giữ tên file có nhiều link trỏ vào (`keycloak-auth.md`, `database-design.md`, `nilm-datasets.md`) và viết lại nội dung tại chỗ |
| G3 | `docs/work/**` và `docs/superpowers/**` ở mọi repo là lịch sử, không sửa. Nhắc tên file dạng chữ trong lịch sử thì được; link markdown thật không được gãy |
| G4 | File do script sinh ra giữ nguyên; chỉ thêm ghi chú ở doc trỏ tới |
| G5 | Repo GitHub `daFoggo/wattprint-backend`, thư mục local `wattprint-fastapi`; README ghi cả hai tên |
| G6 | Mọi con số (route, test, revision) lấy từ service đang chạy: `/openapi.json`, `pytest -q`, `alembic history`; không chép từ audit |

## Bộ tài liệu đích

| Repo | Doc | Việc | Nguồn sự thật (đọc khi audit) |
|---|---|---|---|
| fastapi | `README.md` | sửa | `docker-compose.yml`, `app/main.py`, `app/config.py`, `.env.example`, `keycloak/realm/*.json` |
| fastapi | `AGENTS.md`, `.claude/rules/{data,copilot}.md`, `app/modules/README.md`, `scripts/README.md` | sửa | `.claude/sdlc.json`, `scripts/check_boundaries.py`, import trong `app/modules/*`, `insight/worker.py`, `scripts/` |
| fastapi | `docs/README.md` | mới: mục lục | bảng này |
| fastapi | `docs/system/architecture/README.md` | viết lại (C4 container mermaid, bảng job) | `docker-compose.yml`, `app/main.py`, `*/worker.py`, `copilot/services/tools.py`, agent `compose.yaml` |
| fastapi | `docs/database-design.md` | gộp `database-design-guide.md` vào, có ER rút gọn | `app/modules/*/models`, `alembic/versions/**`, `billing/services/bill.py` |
| fastapi | `docs/keycloak-auth.md` | viết lại: backend, web, mobile, khóa agent | `auth/dependencies.py`, `home/dependencies.py`, realm json, `packages/auth/src/keycloak/*`, expo `src/lib/auth-*.ts`, agent `router_chat.py` |
| fastapi | `docs/nilm.md` | mới, ngắn | `nilm/worker.py`, `nilm/services/runner.py`, `work/2026-12-02-nilm-self-discovery/decision.md`, `work/2026-12-02-nilm-e0/results.json` |
| fastapi | `docs/nilm-datasets.md` | sửa | `dataset/`, `scripts/*_to_refit.py` |
| fastapi | `docs/soa/requirement-map.md`, `docs/web/requirement-map.md`, `docs/ba/business-flows.md` | mới | các bảng dưới |
| fastapi | `docs/deliverables/AI26C0062/` | chuyển từ wattprint-document | bản cuối pptx/pdf, wappi-assets |
| fastapi | `chatbot-eval.md`, `rag-research.md`, `PROJECT_CONTEXT.md`, `WattPrint Pitch Deck.md`, `evidence/privacy*.md` | thêm một dòng ghi chú mốc thời gian | spec remove-old-provider |
| nextjs | `README.md`, `docs/handoff.md`, `docs/authentication.md`, `docs/providers.md`, `docs/data-fetching.md`, `docs/advanced-patterns.md` (bỏ Redis), `.claude/rules/dashboard-data.md`, skill `caching.md`, `AGENTS.md` | sửa | `compose.yaml`, `apps/*/next.config.ts`, `proxy.ts`, `lib/{http,dal}.ts`, `features/auth/actions.ts`, `packages/auth/src/*` |
| nextjs | `docs/client-state.md` | xóa (AFTER) | không có user zustand nào |
| expo | `README.md`, `docs/architecture.md`, `docs/data-fetching.md` | sửa | `package.json`, `src/app/**`, `auth-client.ts` |
| agent | `README.md`, `AGENTS.md`, `docs/handbook/{hanh-vi-api,kien-truc,du-lieu-va-migration}.md` | sửa | `backend/main.py`, `router_chat.py`, `connection_service.py`, migrations, `compose.yaml` |
| tất cả | `docs/work/**`, `docs/superpowers/**` | giữ làm lịch sử | |

Quy tắc viết: câu đầu nói doc để làm gì; có bảng "Nguồn" path:line; mermaid (C4 container, sequence, ER rút gọn); không lặp nội dung doc khác, chỉ dẫn link; không chép số cũ.

## Bản đồ yêu cầu SOA (`docs/soa/requirement-map.md`)

Hai cột: "Báo cáo" (phương án đề xuất Envoy/RabbitMQ) và "Code" (hiện trạng thật).

| # | Yêu cầu | Code (bằng chứng) | Trạng thái | Cần audit thêm |
|---|---|---|---|---|
| M1 | ≥5 BR, có người dùng | 1 nhà/người (`uq_home_member_user_id`); viewer không ghi (`WritableMembership`); member daily chỉ thấy bucket ngày; owner còn thành viên không xóa được tài khoản (`account.py:34-40`); mã mời 7 ngày, 10 lần/15 phút (`members.py`); khách demo 24 h, tối đa 500 (`demo.py:228-260`); phải đồng ý trước khi gửi dữ liệu cho AI (`outbound.py`) | Có | mã HTTP từng lần từ chối |
| M2 | ≥3 service nghiệp vụ, không tính gateway | tiến trình tách: `api`, `insight`, `nilm`, `replay`, text2sql agent; api/insight/nilm dùng chung một TimescaleDB | Một phần | ghi rõ "modular monolith + worker + 1 service độc lập" |
| M3 | REST + OpenAPI, ≥4 endpoint/service, ≥1 lỗi 4xx theo BR | `/openapi.json`, ~62 route; agent ~90 route | Có | đếm từ `/openapi.json`; liệt kê 4xx theo BR |
| M4 | Gateway | không có; route handler Next.js chỉ proxy Wappi | Chưa | |
| M5 | Timeout, retry, 4xx vs 503/504, env, `/health` | `GET /health`; `app/config.py`; timeout trong `llm.py`, `tools.py`, `weather.py`, `notify.py`; cooldown provider LLM; voice 503 `voice_unavailable` | Một phần | retry ở đâu; text2sql lỗi map ra 503 hay 504 |
| M6 | Luồng nhiều bước | Wappi: đồng ý, che PII, guard, tool loop, text2sql, lưu (`chat.py:308-473`); xóa tài khoản DB rồi Keycloak (`account.py:22-73`) | Có | |
| M7 | Container, `compose up` | `docker-compose.yml` (8 service), agent `compose.yaml` | Có | |
| M8 | Postman ≥10 request, ≥2 ca lỗi | không có collection; có pytest | Chưa | |
| B1 | RabbitMQ + consumer idempotent + DLQ | không có broker; ingest dedupe qua staging (`ingest.py:47-60`) | Chưa | |
| B2 | JWT ở gateway | JWT kiểm ở FastAPI (`get_claims`) | Chưa | |
| B3 | Circuit breaker/bulkhead | cooldown và chuyển provider LLM | Một phần | |
| B4 | CI hoặc log tập trung | `.github/workflows/ci.yml`: ruff + boundary, không chạy pytest | Có (hẹp) | |

## Bản đồ yêu cầu Web (`docs/web/requirement-map.md`)

Lệch đã được chấp nhận: FastAPI thay NestJS, Keycloak thay Auth.js; ghi rõ ở đầu doc.

| # | Nhóm | As-built | Trạng thái | Cần audit thêm |
|---|---|---|---|---|
| 1 | TypeScript strict, generic, utility type, type guard | Zod parse ở `features/*/server.ts` | ? | `tsconfig*.json` strict; `grep ": any"`; generic tự viết |
| 2 | Thư mục theo feature, ≥2 hook generic, HOC/Render Props/Compound | `apps/dashboard/features/*` | Một phần | hook generic, compound component |
| 3 | State: Redux Toolkit/Zustand + Context | không có thư viện state; có Context Wappi | Chưa | |
| 4 | Code-splitting, memo, list ≥200 dòng, Lighthouse | chưa có bằng chứng | ? | `dynamic(`, `React.lazy`; báo cáo Lighthouse |
| 5 | Vitest + RTL ≥15 ca, coverage ≥50% | 56 file vitest, 2 spec Playwright | ? | `pnpm test --coverage` |
| 6 | Đăng ký/đăng nhập, ≥2 vai trò RBAC, chặn nhiều lớp | Keycloak (`registrationAllowed: true`); owner/member/viewer + daily/hourly ở backend; `proxy.ts` + `requirePermission`; web chỉ kiểm `account:view` | Một phần | ma trận quyền từ `home/dependencies.py` |
| 7 | Validate ở server, 400/401/403/404, lỗi thống nhất | Zod ở route handler; Pydantic ở FastAPI | ? | body lỗi trong `/openapi.json` |
| 8 | Render/SEO | Cache Components, Suspense, `"use cache: private"`, sitemap, robots, JSON-LD, hreflang | Một phần | bảng render theo trang; `loading.tsx`/`error.tsx` |
| + | Git theo tính năng, `.env.example`, không commit secret, mobile | `.mcp.json`, `opencode.json` đang được track | ? | dò secret trong history |
| Đề tự chọn | ≥3 vai trò kể cả khách; ≥5 thực thể; ≥1 nghiệp vụ khó | khách, khách demo, owner, member, viewer; tb_home, tb_home_member, tb_meter, tb_device, tb_bill; giá bậc thang có VAT, chia theo ngày (`bill.py:78-102`) | Có | giảng viên duyệt đề xuất |
| Nộp bài | README có tài khoản demo từng vai trò, seed, báo cáo, video | `scripts/seed_demo_homes.py`, khách demo | Một phần | commit theo từng thành viên |

## Bản đồ luồng nghiệp vụ BA (`docs/ba/business-flows.md`)

B = luồng backend (B1–B23, `audit/backend.md` mục 2). C = luồng client (C1–C15, `audit/clients.md` mục 2).

| Luồng client | Tác nhân | Luồng backend | Ghi chú |
|---|---|---|---|
| C1 Landing, CTA | khách vãng lai | (không có) | nội dung tĩnh |
| C2 Đăng nhập Google/email | người dùng | B1 | |
| C3 Xem nhà demo bằng khách | khách vãng lai | B2 | |
| C4 Xem demo từ tài khoản thật | người dùng | B3 | member thật bị từ chối |
| C5 Tổng quan, thống kê, thiết bị | owner/member/viewer | B6, B5, B8, B12, B21 | member daily chỉ thấy bucket ngày |
| C6 Hóa đơn, dự báo | owner/member/viewer | B7 | |
| C7 Cảnh báo, watch | owner/member | B8, B9, B10 | |
| C8 Kế hoạch tiết kiệm | owner/member | B11 | |
| C9 Wappi | owner/member/viewer | B13–B17 | voice tạm dừng (503) |
| C10 Cài đặt nhà, tùy chọn | owner | `/homes/current`, `/users/me/preferences` | |
| C11 Quyền riêng tư, thành viên | owner/member | B17, B18, B19 | |
| C12 Xóa tài khoản | người dùng | B20 | còn thành viên thì bị từ chối |
| C13 Đăng xuất, hết phiên | người dùng | B1 | |
| C14 Mobile: đăng nhập, hồ sơ | người dùng | B1 (`/users/me`) | chỉ Google |
| C15 Mobile: tab dữ liệu giả | người dùng | (không có) | khoảng trống |
| (không có UI) | job hệ thống, vận hành | B4 số đo vào, B5 NILM, B22 cảnh báo vận hành, B23 quản trị agent | |
| (chưa làm) | owner | tạo nhà, gắn công tơ, nhận số đo thật | khoảng trống as-built |

Doc BA có: sơ đồ tác nhân và luồng (mermaid), sequence cho luồng khó (B13, B18, B20), bảng BR lấy từ hàng M1.

## Sửa câu sai mà audit nêu

Mỗi dòng xử lý ở task ghi bên phải. Nguồn đầy đủ: `audit/backend.md` mục 4 (E1–E29), `audit/clients.md` (X1–X15).

| ID | Doc | Sai → Đúng | Task |
|---|---|---|---|
| E1 | fastapi `AGENTS.md` | "512 passed" → số thật từ `pytest -q` | T3 |
| E2–E3 | `README.md` | architecture/soa "đích" → as-built; repo `wattprint-text2sql-mcp` → `wattprint-agent` | T3 |
| E4–E6 | `README.md` | voice → tạm dừng; migration ở `versions/{public,ai,updates}` → 3 revision ở gốc; cây thư mục thiếu `app/ml`, `common`, `core`, `models` | T3 |
| E7 | `README.md` | self-registration tắt → bật; thêm client web, demo-admin | T5 |
| E8–E11 | `README.md`, `app/modules/README.md`, `.claude/rules/*` | câu bị cắt; đồ thị import; thiếu job cleanup, nilm_lag; ngoại lệ `meter.py`; tên mục "Trợ lý Wappi" | T3 |
| E12 | `keycloak-auth.md` | AI service dùng chung JWKS → `X-Service-Key`; "319 test"; "web chỉ gọi Overview" | T5 |
| E13–E21 | `database-design*.md` | path `app/services/*` → `app/modules/<m>/services/*`; poll → SSE; series_id uuid; 3 phiên bản giá có chia ngày, VAT đã xác nhận; executor SQL do agent làm; "26 revision" → đếm thật; thiếu 11 bảng; role owner/member/viewer | T4 |
| E22–E23 | `rag-research.md`, `chatbot-eval.md`, Pitch Deck | thêm dòng mốc: nhà cung cấp cũ gỡ 2026-12-02; 5 bậc giá từ 2026-11-01 | T8 |
| E24–E29 | agent README, handbook, AGENTS | schema `technical` vs `public`; mã hóa đã làm; chat gọi cả `/chat`; `iso_datetime`; 10 module; `alembic check` kết quả thật | T7 |
| X1–X4, X6 | nextjs `authentication.md`, `providers.md` | `signInWithKeycloakAction` → `signInWithGoogleAction`/`signInWithEmailAction`; `SignOutMenuItem` → `SignOutButton`; editor/admin → chỉ `account:view`; role `user` → `customer`; web chỉ kiểm `azp` | T5 |
| X5, X7–X15 | nextjs/expo docs, landing | `lib/clock.ts`/`getToday` → `getTodayUsual`; `/api/copilot/voice/*`; tên repo; Plegma vs REFIT; Pro/nhãn nguồn chưa có; expo "base"/auth đã xong/pin version; "admin shell" | T6 |

Không chép vào doc mới: vai trò ngoài `customer` ở web, Redis, Zustand (ở web), voice (trừ câu "tạm dừng"), gói giá, câu "base app".
