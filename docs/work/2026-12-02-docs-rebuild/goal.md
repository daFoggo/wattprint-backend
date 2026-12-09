# Goal: overnight run, 2026-12-02

Người dùng ngủ; Claude tự quyết theo sdlc, ponytail, superpowers. Không hỏi lại.

## Quyền đã giao (2026-12-02, trả lời trực tiếp)

| Việc | Quyết định |
|---|---|
| ENERTALK | Tải cả 22 hộ (36,6 GB zip) vào `dataset/external/enertalk/zips` (gitignored); được mở rộng thí nghiệm/kiểm định |
| Xóa | Được xóa theo danh sách đã kiểm chứng (trùng sha256 hoặc không còn tham chiếu); ghi log vào `deleted.md` của từng việc |
| Git | Commit và push thẳng lên main; không có dòng attribution |
| Bài báo | Castangia 2024 và ENB 2026 có PDF trong `../2026-12-02-nilm-self-discovery/papers/`; Pusceddu 2025 chỉ có abstract + intro (người dùng dán) |
| Subagent | Tối đa 3 cùng lúc; planner/reviewer = opus, implementer = sonnet, runner/scout = haiku; không dùng Fable |

## Done khi

1. NILM: đọc 3 bài, ghi phân tích tính mới; E0 chạy trên ENERTALK, áp bảng quyết định trong decision.md; chốt concept + method hoàn chỉnh (spec phương pháp) có số liệu thật.
2. Gỡ nhà cung cấp cũ: stash pop, đối chiếu plan.md, xong backend + web, review R1.
3. Audits: backend, clients, docs inventory.
4. Docs rebuild: spec, plan, xóa theo danh sách, viết lại; requirement maps SOA/Web, business-flow map BA.

## Nhật ký

- 2026-12-02 01:55. Đọc 3 bài xong: `../2026-12-02-nilm-self-discovery/papers/novelty.md`; decision.md đã cập nhật.
- ENERTALK: chạy lại `bash wattprint-fastapi/dataset/external/enertalk/dl_enertalk.sh wattprint-fastapi/dataset/external/enertalk/zips` (bản sao script: xem manifest.json cùng thư mục; mỗi file: bỏ qua nếu md5 khớp, nếu không `curl -sL -C - --retry 10`). Hộ 02 xong; 06 đang tải lúc dừng. Ưu tiên 02 06 11 15 18.
- Gỡ nhà cung cấp cũ: stash đã pop vào wattprint-fastapi (17 file). Implementer (sonnet) bị dừng giữa chừng khi đang làm web: wattprint-nextjs có test đỏ cố ý (apps/web/lib/__tests__/legal.test.ts, apps/dashboard/features/copilot/__tests__/voice.test.ts) chờ code. Việc tiếp: chạy lại implementer với intent/spec/plan trong ../2026-12-02-remove-old-provider/, rồi R1 opus.
- E0: planner (opus) bị dừng, chưa có artifact. Chạy lại: ghi intent/spec/plan vào wattprint-fastapi/docs/work/2026-12-02-nilm-e0/. Định dạng ENERTALK: XX/YYYYMMDD/00_total.parquet.gzip + NN_<máy>.parquet.gzip, 15 Hz. Chỉ mở hộ 02 06 11 15 18.
- Audit docs: runner (haiku) bị dừng; đích `audit/docs-inventory.md`. Audit backend, clients chưa bắt đầu.
- Hook verify đang chạy plugin 0.5.13; khởi động lại để nhận 0.5.14.

- 02:22 (session 2). ENERTALK: 5 hộ dev đã tải và đúng md5; các hộ còn lại vẫn tải nền (process cũ, script dl_enertalk.sh). Cuối cùng chạy lại script để kiểm md5 toàn bộ.
- Gỡ nhà cung cấp cũ: implementer xong cả 2 repo, chưa commit; backend 959 passed, web pnpm check xanh. R1 (opus) đang chạy; sau đó sửa finding, commit.
- E0: spec/plan ở ../2026-12-02-nilm-e0/; scripts/nilm_e0.py + tests đã viết (30 test xanh); --check chạy trên 4 hộ OK; chạy đầy đủ 5 hộ đang tiến hành. Sau E0: áp bảng quyết định, viết spec phương pháp hoặc chuyển bài đo giới hạn.
- Audit: backend.md, clients.md, docs-inventory.md xong trong audit/. Lỗi bảo mật cao ở wattprint-agent (≈90 route không auth, chat mở khi TEXT2SQL_SERVICE_KEY rỗng, IDOR hội thoại): cần báo cáo cho người dùng sáng mai.
- Docs rebuild: spec.md, plan.md, delete-list.md đã viết. Bắt đầu thực hiện sau khi việc gỡ nhà cung cấp cũ qua R1 (cổng T0).

- 03:25. Sửa lỗi quy trình: tài liệu phải dùng skill diagram-design (đọc qua skill-router: ~/.agents/skills-library/diagram-design/SKILL.md; profile 'wattprint' qua .diagram-design ở gốc workspace; xuất SVG vào docs/diagrams/), không dùng mermaid. 10 sơ đồ mermaid đã viết (architecture, keycloak-auth, database-design, ba/business-flows, agent kien-truc) đang được vẽ lại. Mọi doc còn lại (T8 nilm.md…) phải theo cách này.
- Xong: T0–T7, T9, T10 (hard link dataset; A2, A3, A6 giữ lại, lý do trong deleted.md), gỡ nhà cung cấp cũ (commit b8e93a6 backend, 323db14 web; chưa push). Còn: E0 chạy đầy đủ, T8, T11 (chuyển AI26C0062), T12 kiểm tổng, T13 R1 opus rồi commit docs và push main.

- 04:25 (session 2). Xong: wattprint-document đã chuyển vào docs/deliverables (sha256 khớp) và thư mục ngoài đã xóa; docs cũ đã xóa (baocao-chang1, nilm-eval, PROJECT_CONTEXT, pitch deck, concept pdf, superpowers fastapi, excalidraw, báo cáo/slide SOA cũ; xem deleted.md). Giữ phần Envoy: docs/soa/envoy-gateway-design.md. Báo cáo SOA mới viết lại từ hệ thống thật: docs/soa/report/*.md (9 chương, 6 hình diagram-design); Postman 14/14 đạt, OpenAPI 2 file, 6 kịch bản lỗi đo thật (docs/soa/api/). Phát hiện: agent text2sql chưa đăng ký kết nối nào (chat query_data lỗi 404), mất database trả 500 cả /health.
- E0: STOP (0/11), commit 6fe624e; R1 opus: STOP đúng, 2 Should (báo cáo Q mong manh, luật dừng Q chưa cưỡng chế) đang được sửa. Concept/method mới: docs/work/2026-12-02-nilm-limit/{spec,plan}.md (bài đo giới hạn ID-limit) + nilm-self-discovery/decision-update.md. Đang chạy X0–X5, X7 trên 5 hộ dev. L1 (mở 15 hộ khóa) CHỜ người dùng duyệt, không tự mở.
- Còn lại: dựng PDF báo cáo SOA (đang chạy), slide SOA ≤10 trang, cấu trúc lại docs thành thư mục theo chủ đề (+ docs/course), T8 nilm.md, T11 đã làm (deliverables), T12 kiểm tổng, T13 R1 + commit + push main.

- 06:30 (session 2) KẾT THÚC đợt đêm. Đã push main cả 4 repo: backend e399864, nextjs df698fd, expo 6fe380e, agent 496b814.
  - Docs: sắp xếp theo chủ đề (architecture, database, auth, legal, nilm, wappi, course/{soa,web,ba,deliverables}); wattprint-document đã vào docs/course/deliverables; diagram dùng diagram-design; xóa/di chuyển có log (deleted.md, moved.md). R1 opus: 13 finding đã sửa.
  - SOA: báo cáo 80 trang (docx/pdf), slide 10 trang, Postman 14/14, OpenAPI 2 file, 6 kịch bản lỗi đo thật, thiết kế Envoy giữ riêng (docs/course/soa/).
  - NILM: E0 STOP (0/11). Bài đo giới hạn ID-limit xong pha dev, qua 2 vòng review. CHỜ NGƯỜI DÙNG: L1 (duyệt dev-report.md, design-log.md, ngưỡng, rồi tự ký lock.json) trước khi mở 15 hộ khóa. Không agent nào được tự ký.
  - Nhà cung cấp cũ gỡ xong, đã push (backend b8e93a6, web 323db14).
  - Việc tồn: agent text2sql chưa đăng ký kết nối (chat query_data 404); mất DB trả 500 kể cả /health; wattprint-agent ≈90 route không auth (xem docs wattprint-agent README mục Rủi ro bảo mật đã biết); ô [Điền: ...] trong báo cáo/slide SOA (tên, MSSV, giảng viên); đo thêm OpenWeather/Telegram/SMTP chưa làm.
