# Mục lục tài liệu backend

Mục lục này chỉ dẫn tới các tài liệu của repo `wattprint-fastapi`. Mỗi tài liệu giữ một chủ đề và không lặp nội dung của tài liệu khác. Câu lệnh chạy thử và cấu hình nằm ở [README](../README.md).

| Chủ đề | Đọc | Loại |
|---|---|---|
| Kiến trúc: container, tác vụ nền, luồng Wappi | [system/architecture/README.md](system/architecture/README.md) | Giải thích |
| Hành động trong app của Wappi: kiến trúc, sơ đồ, quyết định D1-D15 và D4b | [system/architecture/wappi-actions.md](system/architecture/wappi-actions.md) | Kiến trúc và quyết định |
| Kiến trúc đích chốt (5 service, 5 database, Envoy, RabbitMQ, saga) và lộ trình M0-M7 | [system/architecture/target.md](system/architecture/target.md) | Thiết kế; M0-M7 đã làm |
| Vận hành production: miền, proxy TLS, cấu hình và sao lưu | [system/deploy.md](system/deploy.md) | Hướng dẫn |
| Cơ sở dữ liệu: thiết kế | [system/database/design.md](system/database/design.md) | Tham chiếu |
| Cơ sở dữ liệu: kiểm định hiệu năng | [system/database/audit.md](system/database/audit.md), số gốc [audit-results.json](system/database/audit-results.json) | Số đo tại một thời điểm |
| Đăng nhập và phân quyền | [system/auth/keycloak.md](system/auth/keycloak.md) | Tham chiếu |
| Nghiệp vụ của web và backend theo chín chương, kèm bảng API, bảng màn hình và sơ đồ | [business/00-tong-quan/README.md](business/00-tong-quan/README.md) | Tham chiếu |
| Pháp lý: căn cứ biểu giá và VAT | [eval/legal/basis.md](eval/legal/basis.md) | Tham chiếu |
| Pháp lý: văn bản nguồn nạp vào RAG | [eval/legal/sources/](eval/legal/sources/) | Dữ liệu |
| Quyền riêng tư, mối đe dọa, sự cố | [eval/legal/privacy.md](eval/legal/privacy.md), bằng chứng trong [eval/legal/privacy/](eval/legal/privacy/) | Tham chiếu |
| NILM: pipeline as-built, hướng nghiên cứu | [eval/nilm/README.md](eval/nilm/README.md) | Giải thích |
| NILM: bộ dữ liệu | [eval/nilm/datasets.md](eval/nilm/datasets.md) | Tham chiếu |
| NILM: cách đánh giá và kết quả | [eval/nilm/eval.md](eval/nilm/eval.md) | Số đo tại một thời điểm |
| Wappi: đánh giá chất lượng | [eval/wappi/eval.md](eval/wappi/eval.md), kết quả thô [eval/wappi/results/](eval/wappi/results/) | Số đo tại một thời điểm |
| Wappi: tìm kiếm văn bản (RAG) | [eval/wappi/rag.md](eval/wappi/rag.md) | Tham chiếu |
| Sơ đồ (`.html` nguồn kèm `.svg`) | Cạnh tài liệu dùng nó: [system/diagrams/](system/diagrams/), [eval/legal/diagrams/](eval/legal/diagrams/), [eval/nilm/diagrams/](eval/nilm/diagrams/), [course/ba/diagrams/](course/ba/diagrams/) | Hình |
| Spec, kế hoạch, kết quả từng thay đổi | [work/](work/) | Lịch sử |
| Môn SOA: báo cáo, Postman | [course/soa/README.md](course/soa/README.md) | Bàn giao |
| Môn Lập trình Web nâng cao: đối chiếu đề với code | [requirement-map.md ở repo web](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/course/web/requirement-map.md) | Bàn giao |
| Môn BA: luồng nghiệp vụ | [course/ba/business-flows.md](course/ba/business-flows.md) | Bàn giao |
| Môn Đảm bảo chất lượng phần mềm: yêu cầu, báo cáo | [course/sqa/README.md](course/sqa/README.md) | Bàn giao |
| Cuộc thi AI26C0062: slide cuối kỳ, tài nguyên Wappi | [contest/AI26C0062/](contest/AI26C0062/) | Bàn giao |
| Phân công nhóm: thành viên, module, tài liệu | [course/phan-cong.md](course/phan-cong.md) | Bàn giao |
| Quy chuẩn viết tài liệu (chung cho cả bốn repo) | [writing-standard.md](writing-standard.md) | Quy chuẩn |
| Ảnh tham khảo Sense | [references/sense/](references/sense/) | Tham khảo |
| Module, script, quy tắc cho agent | [modules README](../services/core/app/modules/README.md), [scripts README](../services/core/scripts/README.md), [AGENTS.md](../AGENTS.md) | Tham chiếu |
| text2sql: chạy, API, bản đọc, ingestion | [services/text2sql](../services/text2sql/README.md) | Tham chiếu |

Thư mục `work/` là lịch sử, không coi là mô tả hiện tại; chỉ sửa link khi file đích dời chỗ. Đường dẫn cũ (tên file ở gốc thư mục docs trước ngày 2026-12-02) còn xuất hiện trong đó là đúng với thời điểm viết. Bảng đổi tên: [work/2026-12-02-docs-rebuild/moved.md](work/2026-12-02-docs-rebuild/moved.md).

## Nhóm thực hiện

| STT | Họ tên | Lớp | MSSV | Vai trò |
|---|---|---|---|---|
| 1 | Nguyễn Trường Giang | D23CCPM02 | B23DCCC055 | Trưởng nhóm |
| 2 | Lê Thị Hà | D23CCPM02 | B23DCCC056 | Thành viên |
| 3 | Nguyễn Thị Quỳnh Trang | D23CCPM02 | B23DCCC160 | Thành viên |
