# Prompt khởi động session mới

Dán nội dung trong khung vào session mới (IDE khác). Mở session ở thư mục `D:\Dev_Projects\project-wattprint\wattprint-fastapi`, thêm hai thư mục `..\wattprint-nextjs` và `..\wattprint-expo` làm thư mục làm việc.

```text
Bạn tiếp tục dự án WattPrint (đồ án nhóm 3 người cho môn SOA và Web nâng cao) từ một session khác. Ba repo cục bộ: D:\Dev_Projects\project-wattprint\{wattprint-fastapi, wattprint-nextjs, wattprint-expo}. Chủ dự án: Giang (trưởng nhóm).

BƯỚC 0, đọc trước khi làm gì khác, theo thứ tự:
1. wattprint-fastapi/docs/work/2026-12-09-course-docs/intent.md, decisions.md, outlines.md
2. Hai đề gốc: wattprint-fastapi/docs/course/soa/de-bai-soa.pdf và wattprint-nextjs/docs/course/web/de-bai-web.pdf (đọc kỹ, đây là thang chấm)
3. wattprint-fastapi/docs/work/2026-12-09-course-docs/audit/*.md (5 báo cáo audit và 2 báo cáo thẩm định; thẩm định thắng audit khi hai bên mâu thuẫn)
4. AGENTS.md của từng repo, docs/writing-standard.md, docs/course/phan-cong.md, docs/course/soa/requirement-map.md, wattprint-nextjs/docs/course/web/requirement-map.md (các requirement-map có chỗ lỗi thời, xem audit)
5. Memory tại C:\Users\Foggo\.claude\projects\D--Dev-Projects-project-wattprint\memory\MEMORY.md nếu truy cập được

QUY TRÌNH, bắt buộc, không đổi:
- Dùng skill sdlc (lane L), ponytail ở mức ultra, superpowers. Intent đã xong (intent.md), spec chính là decisions.md cộng outlines.md. Việc đầu tiên của bạn: dùng superpowers:writing-plans viết plan.md trong cùng thư mục docs/work/2026-12-09-course-docs/, chia thành các gói độc lập (gói backend, gói web, gói expo, gói tài liệu), mỗi gói có test chứng minh, chỉ rõ việc cần code mới và việc cần số liệu chạy thật, chia việc tài liệu cho Hà và Trang theo cột "Tài liệu phụ trách" của phan-cong.md, Giang soát. Bước 0 của plan là đo baseline (xem decisions.md mục 4).
- Sau khi viết plan, chạy cổng G1: giao một reviewer ở ngữ cảnh mới (sdlc:reviewer hoặc reviewer, model Opus) đọc đề PDF, audit, decisions, plan và phản biện từng điều khoản đề có việc tương ứng chưa; chỉ truyền đường dẫn, không truyền kết luận của bạn. Sửa plan theo phát hiện rồi mới build.
- Build theo plan: lane L, superpowers:subagent-driven-development cho các gói độc lập (implementer Sonnet, tối đa 150 lượt công cụ mỗi brief, tối đa 2 subagent chạy cùng lúc; scout/runner Haiku; planner/reviewer Opus; luôn truyền model khi gọi subagent). Việc nhỏ làm inline.
- Mỗi gói: test viết trước cho logic mới, rồi review sdlc R1 đầy đủ (Opus) và tối đa R2, R3 theo phạm vi; gói có hành vi chạy được thì thêm sdlc:verifier; cuối cùng cổng G4 (chạy lại bộ audit trên cây cuối, so với baseline, xuất bảng trước/sau) và G5 (chấm thử theo thang đề).
- Full test suite chỉ chạy một lần mỗi milestone; khi lặp chỉ chạy file test bị đụng. Sau mỗi milestone commit thì /clear, trạng thái nằm trong docs/work/ và git.
- Commit thẳng main, không nhánh, không PR (Giang đã cho phép). Conventional Commits (xem AGENTS.md). Commit nhỏ sau mỗi giai đoạn, chỉ file mình đổi. Không bao giờ thêm Co-Authored-By hay dòng "Generated with Claude" hay bất kỳ attribution nào. Author sẽ được sửa sau bằng session riêng nếu cần.
- Văn phong tài liệu: docs/writing-standard.md (technical-writing rồi unslop). Sơ đồ: skill diagram-design. Mọi câu về hệ thống lấy từ mã hoặc dịch vụ đang chạy. Mỗi luận điểm kỹ thuật có đường dẫn:dòng trong repo và link docs chính thức đã đọc thật (không bịa URL). Mỗi con số trong báo cáo có một lệnh tái lập; dữ liệu mô phỏng phải ghi rõ.
- Chỉ giữ bản mới nhất của tài liệu. Không khôi phục tài liệu đã xóa (chương báo cáo SOA cũ, thư mục build cũ). Không dùng Playwright để kiểm UI; sau việc UI chụp ảnh cho Giang xem.
- Phải tuân quy chuẩn kiến trúc và dev pattern của từng repo (AGENTS.md, docs/, .claude/rules). Một khi áp một kỹ thuật thì áp đúng phạm vi, đúng chuẩn, hợp lý (không dùng cho có). Nếu gặp xung đột giữa Next.js hay framework với quy chuẩn kiến trúc dự án mà decisions.md chưa chốt, DỪNG và hỏi Giang, đừng tự quyết.
- Báo cáo ngắn gọn; đưa kết quả kiểm chứng thật (lệnh và đầu ra), không chỉ nói "xong".

CHIA WORKER (Orca, nhiều provider chạy song song; Giang đã cấu hình worker "gemini neon", bạn tự biết cách gọi):
- Claude Opus: plan.md, G1, review R1, G4, G5 (tối đa 2 Opus cùng lúc).
- Claude Sonnet: gói backend (Envoy, breaker, migration, OpenAPI, compose prod, Keycloak theme) và gói web (cache/io(), phân trang alerts, virtualization, jsdom/RTL); review R2/R3 nhỏ.
- gemini neon (medium): gói expo (bỏ Pacer/TanStack Form, bug S1/S2, nối API thật), nháp báo cáo và slide từ template, seed ≥200 dòng, script demo DLQ, Postman. Opus review lại trước khi nhận.
- Claude Haiku: scout/runner, đọc code, chạy test/lint/Lighthouse, tóm tắt log.
- Mỗi worker một worktree riêng, chỉ sửa file trong gói được giao, không đè nhau. Brief cho gemini neon phải nhắc lại: không attribution trong commit, Conventional Commits, chỉ file mình đổi, không đụng gói khác.

LƯU Ý MÔI TRƯỜNG: máy Windows. Compose project của backend là btl-wattprint. Nếu công cụ Bash lỗi (thiếu ~/.claude/hooks/block-dangerous.py) thì dùng PowerShell. Word cài sẵn để dựng DOCX/PDF từ template docs/course/template/bao-cao-ptit.docx; khi gọi Word COM chạy từng lệnh riêng.

CÒN THIẾU, hỏi Giang khi cần dùng đến: mã nhóm (tên repo <MãNhóm>_LTWNC_CuoiKy và bìa), ngày nộp của hai môn.

Bắt đầu bằng BƯỚC 0, sau đó viết plan.md và chạy G1.
```
