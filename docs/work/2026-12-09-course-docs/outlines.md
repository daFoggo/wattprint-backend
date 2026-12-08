# Dàn ý hai báo cáo

Hai báo cáo viết theo kiểu tài liệu kỹ thuật (bài toán, thiết kế, quyết định, bằng chứng), không đi theo thứ tự các mục của đề. Chương 1 là phần TL;DR: bảng bản đồ yêu cầu (yêu cầu của đề → trạng thái → chương chứa bằng chứng) và 5-6 con số chính. Đầu mỗi mục ở các chương sau ghi mã yêu cầu mà nó đáp ứng (ví dụ "Đáp ứng M5, B3"). Mỗi luận điểm có đường dẫn:dòng trong repo và link docs chính thức. Dùng template `docs/course/template/bao-cao-ptit.docx`. Bìa, lời cam đoan, khai báo AI, tóm tắt, mục lục, danh mục hình, bảng, từ viết tắt đã có trong template.

## Web nâng cao (≤20 trang nội dung)

| Chương | Mục đề | Trang | Nội dung | Người viết |
|---|---|---|---|---|
| 1. Tổng quan và bản đồ yêu cầu | a | 3 | Giới thiệu, 5 vai trò, danh sách chức năng đã làm (đánh dấu chưa hoàn thành), 8 nhóm yêu cầu → trạng thái → chương | Hà |
| 2. Kiến trúc | b | 3 | Kiến trúc C và lý do chọn, sơ đồ, cấu trúc thư mục, sơ đồ CSDL | Hà |
| 3. Phân quyền và bảo vệ | c | 2 | Ma trận vai trò, các lớp bảo vệ (`proxy.ts`, DAL, backend) | Trang |
| 4. Lựa chọn kỹ thuật | d | 4 | State (Zustand và Context, thí nghiệm rò state SSR), pattern React, bảng chiến lược render từng trang | Hà, Trang |
| 5. Hiệu năng và kiểm thử | e | 3 | Lighthouse và Profiler trước/sau, danh sách phân trang và virtualization, test, coverage | Trang, số liệu từ Giang |
| 6. Giao diện | f | 2 | Ảnh chụp các màn chính, desktop và 375 px | Hà |
| 7. Phân công và đóng góp | g | 1 | Bảng công việc cụ thể và % mỗi người, đối chiếu lịch sử commit | Hà |
| 8. Kết luận | h | 1 | Kết quả, hạn chế, hướng phát triển | Trang |

Bìa theo đề: tên đề tài, mã nhóm, họ tên và MSV. Ngoài báo cáo: video 5-10 phút, README tài khoản demo từng vai trò kèm script seed, link triển khai (điểm cộng).

## SOA (≥30 trang)

| Chương | Yêu cầu | Nội dung | Người viết |
|---|---|---|---|
| 1. Tổng quan và bản đồ yêu cầu | tất cả | WattPrint trong một trang, 5 số liệu chính, bảng 12 dòng (8 bắt buộc + 4 bonus) trỏ tới mục và trạng thái, khai báo dùng AI, cách đọc | Hà, Giang soát |
| 2. Bài toán và quy tắc nghiệp vụ | M1 | Người dùng, 10 quy tắc có mã lỗi, luồng chính | Hà |
| 3. Kiến trúc | M2, M7 | Sơ đồ trong 1 trang, bảng service – dữ liệu – trách nhiệm, vì sao chia, công nghệ sử dụng, triển khai, bảng quyết định thiết kế (chọn gì, bỏ gì, vì sao) | Hà |
| 4. Thiết kế API và gateway | M3, M4, B2 | REST, OpenAPI từng service và 4xx nghiệp vụ, Envoy (JWT, `ext_authz`, không chứa luật nghiệp vụ) | Trang, Hà vẽ sơ đồ |
| 5. Giao tiếp và luồng nhiều bước | M5, M6, B1, B3 | Lời gọi đồng bộ (timeout, thử lại, breaker), sự kiện RabbitMQ (outbox, inbox, DLQ), saga xóa tài khoản, khách demo, chat Wappi gọi công cụ | Trang, Hà |
| 6. Độ tin cậy và thí nghiệm lỗi | M5, M8 | Bảng timeout, tình huống down và chậm, mỗi tình huống có số trước, trong, sau, phân tích | Trang, số liệu từ Giang |
| 7. Triển khai và kiểm thử | M7, M8, B4 | `docker compose up` hai chế độ, CI, Postman 4 bộ, pytest | Trang |
| 8. Đánh giá và hạn chế | | Đối chiếu thật, nợ kỹ thuật, việc làm tiếp | Trang |
| Phụ lục | M3, M8 | Bảng Postman, hướng dẫn chạy, phân công giải thích khi vấn đáp, OpenAPI | Trang |

Slide ≤10 (không tính bìa), Hà làm. Thứ tự theo các mục chấm bảo vệ: demo một lệnh, kịch bản tắt một service, giải thích thiết kế. Kịch bản tắt service chọn energy hoặc text2sql, không chọn account (account sập thì mọi route cần đăng nhập trả 503, đây là fail-closed có chủ ý, ghi trong báo cáo).
