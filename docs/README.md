# Mục lục tài liệu backend

Mục lục này chỉ dẫn tới các tài liệu của repo `wattprint-fastapi`. Mỗi tài liệu giữ một chủ đề và không lặp nội dung của tài liệu khác. Câu lệnh chạy thử và cấu hình nằm ở [README](../README.md).

| Chủ đề | Đọc | Loại |
|---|---|---|
| Kiến trúc: container, tác vụ nền, luồng Wappi | [architecture/README.md](architecture/README.md) | Giải thích |
| Kiến trúc đích chốt (5 service, 5 database, Envoy, RabbitMQ, saga) và lộ trình M0-M7 | [architecture/target.md](architecture/target.md) | Thiết kế; M0-M7 đã làm |
| Triển khai lên server: cấu hình, nginx, sao lưu | [deploy.md](deploy.md) | Hướng dẫn |
| Cơ sở dữ liệu: thiết kế | [database/design.md](database/design.md) | Tham chiếu |
| Cơ sở dữ liệu: kiểm định hiệu năng | [database/audit.md](database/audit.md), số gốc [audit-results.json](database/audit-results.json) | Số đo tại một thời điểm |
| Đăng nhập và phân quyền | [auth/keycloak.md](auth/keycloak.md) | Tham chiếu |
| Pháp lý: căn cứ biểu giá và VAT | [legal/basis.md](legal/basis.md) | Tham chiếu |
| Pháp lý: văn bản nguồn nạp vào RAG | [legal/sources/](legal/sources/) | Dữ liệu |
| Quyền riêng tư, mối đe dọa, sự cố | [legal/privacy.md](legal/privacy.md), bằng chứng trong [legal/privacy/](legal/privacy/) | Tham chiếu |
| NILM: pipeline as-built, hướng nghiên cứu | [nilm/README.md](nilm/README.md) | Giải thích |
| NILM: bộ dữ liệu | [nilm/datasets.md](nilm/datasets.md) | Tham chiếu |
| NILM: cách đánh giá và kết quả | [nilm/eval.md](nilm/eval.md) | Số đo tại một thời điểm |
| Wappi: đánh giá chất lượng | [wappi/eval.md](wappi/eval.md), kết quả thô [wappi/results/](wappi/results/) | Số đo tại một thời điểm |
| Wappi: tìm kiếm văn bản (RAG) | [wappi/rag.md](wappi/rag.md) | Tham chiếu |
| Sơ đồ SVG | [diagrams/](diagrams/) | Hình |
| Spec, kế hoạch, kết quả từng thay đổi | [work/](work/) | Lịch sử |
| Môn SOA: báo cáo, slide, Postman | [course/soa/README.md](course/soa/README.md) | Bàn giao |
| Môn Lập trình Web nâng cao: đối chiếu đề với code | [course/web/requirement-map.md](course/web/requirement-map.md) | Bàn giao |
| Môn BA: luồng nghiệp vụ | [course/ba/business-flows.md](course/ba/business-flows.md) | Bàn giao |
| Slide cuối kỳ AI26C0062, tài nguyên Wappi, ảnh tham khảo Sense | [course/deliverables/](course/deliverables/) | Bàn giao |
| Module, script, quy tắc cho agent | [modules README](../services/core/app/modules/README.md), [scripts README](../services/core/scripts/README.md), [AGENTS.md](../AGENTS.md) | Tham chiếu |

Thư mục `work/` là lịch sử, không sửa và không coi là mô tả hiện tại. Đường dẫn cũ (tên file ở gốc thư mục docs trước ngày 2026-12-02) còn xuất hiện trong đó là đúng với thời điểm viết. Bảng đổi tên: [work/2026-12-02-docs-rebuild/moved.md](work/2026-12-02-docs-rebuild/moved.md).
