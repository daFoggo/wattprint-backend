# Kiểm kê nghiệp vụ và màn hình WattPrint: intent, spec, plan

Lane L (nhiều module), chỉ viết tài liệu, không sửa code. Người dùng giao Claude tự quyết cách nhóm (2026-12-05).

## Intent
Làm nốt bản mobile (`wattprint-expo`). Trước đó cần danh sách đầy đủ mọi nghiệp vụ, màn hình, chức năng đang có.

## Cấu trúc đầu ra (`D:\Dev_Projects\project-wattprint\docs\business\`)

| Thư mục | Phạm vi | Worker |
|---|---|---|
| `01-tai-khoan-xac-thuc` | account service (user, demo), Keycloak + keycloak-theme (login, register, reset, email), sign-in, settings account/privacy, privacy/export của người dùng | A |
| `02-ho-gia-dinh` | account home routes, core `home` module, mời thành viên, onboarding, settings | B |
| `03-nang-luong-thiet-bi` | core `energy` (dashboard, devices, weather, internal), `tools` (export), `ops`, NILM/replay; màn tổng quan, statistics, devices | B |
| `04-hoa-don-tien-dien` | core `billing`, màn bill | C |
| `05-ke-hoach-canh-bao` | core `insight` (plans, watches, alerts, cohort), `expect`; màn plan, alerts | C |
| `06-thong-bao` | notification service, preferences, settings notifications, email, push | A |
| `07-tro-ly-copilot` | copilot service, màn copilot | D |
| `08-text2sql` | text2sql service (admin API, ingestion, chat, chart); ghi rõ API nào không có UI | D |
| `09-cong-khai-landing` | `apps/web` (landing, privacy, terms), layout chung, route 404 | D |

`00-tong-quan/` do coordinator viết: mục lục, bản đồ route, ma trận API ↔ màn, khoảng thiếu của mobile.

## Mỗi thư mục gồm
- `README.md`:
  1. Tóm tắt nhóm, actor, service liên quan.
  2. Bảng nghiệp vụ: mã `<NN>-NV-01`, tên, actor, quy tắc nghiệp vụ (validate, quyền, trạng thái, giới hạn, lỗi), API, màn.
  3. Bảng API: `METHOD /path đầy đủ` | file handler | quyền | màn/component gọi (hoặc "không có UI"). **Mọi endpoint** trong phạm vi, kể cả internal.
  4. Bảng màn hình: mã `<NN>-MH-01`, route, file page/layout, component chính, hành động, trạng thái (loading, rỗng, lỗi, quyền, demo), dialog/sheet/tab con.
  5. Mobile (`wattprint-expo`): đã có / thiếu / đang dùng mock, theo từng mã MH và NV.
  6. Điểm lệch phát hiện được (API không ai gọi, UI không có API, mock).
- `diagrams/*.html`: chỉ những sơ đồ thêm được thông tin so với bảng (thường: flow/sequence nghiệp vụ chính, state machine nếu có trạng thái, sơ đồ điều hướng màn). README link tới từng file.

## Quy tắc bắt buộc
- Đọc từ code thật: bắt đầu ở API (router, service, schema, model, event, job), rồi tới component, layout, route FE. Không suy ra từ docs cũ. Mỗi khẳng định dẫn được về file.
- Sơ đồ: gọi skill `diagram-design` và tuân thủ 100%: profile `wattprint` (file `.diagram-design` ở root workspace), đọc type reference trước khi vẽ, ngân sách tối đa 9 node / 12 mũi tên (vượt thì tách), chạy `python3 scripts/self_check.py` và `python3 scripts/verify_geometry.py` đến khi sạch, rồi `export_png.py` ra thư mục tạm và xem ảnh. Không dùng Mermaid. Không hỏi lại trước khi vẽ.
- Văn bản tiếng Việt, ngắn, dùng bảng thay danh sách dài (skill `technical-writing`, `unslop`).
- ponytail: không viết thứ người đọc không cần. superpowers `verification-before-completion`: chỉ báo xong khi đã chạy kiểm tra.
- Chỉ ghi trong thư mục được giao. Không sửa code, không commit, không khôi phục docs đã xoá, không đọc giá trị secret trong `.env`.

## Kiểm chứng
Worker: đếm endpoint trong router thuộc phạm vi = số dòng bảng API; số page = số màn; hai script diagram sạch. Báo cáo các con số đó.
Coordinator: đối chiếu toàn bộ endpoint và page với README, chạy lại hai script trên mọi diagram, một vòng review.

## Bổ sung cho worker không phải Claude (Codex, Antigravity)
- Skill nằm trên đĩa, đọc file trực tiếp rồi làm theo:
  - diagram-design: `C:\Users\Foggo\.claude\skills\diagram-design\SKILL.md` và `references/` cạnh nó (style-guide, profile `wattprint`, type reference, primitives-core). Chạy script từ thư mục skill đó.
  - technical-writing, unslop: tìm `SKILL.md` trong `C:\Users\Foggo\.claude\skills\` hoặc `C:\Users\Foggo\.agents\`.
- Đếm endpoint bằng cách grep decorator trong phạm vi và ghi số đếm đó vào README, để bảng API đối chiếu được (số dòng bảng = số decorator).
- Rà FE theo từng file: mọi `page.tsx`, `layout.tsx`, `route.ts`, và mọi component dialog/sheet/tab trong `features/` thuộc phạm vi.
- Dùng đường dẫn Windows. Không sửa spec.md.
