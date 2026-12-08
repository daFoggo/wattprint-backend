# Intent: hoàn thiện sản phẩm và tài liệu cho hai môn SOA và Web nâng cao

Ngày: 2026-12-09. Lane L (nhiều module, ba repo). Người duyệt: Giang (trưởng nhóm).

## Vấn đề

Nhóm nộp hai bài lớn bằng một sản phẩm duy nhất, WattPrint:

| | SOA | Web nâng cao |
|---|---|---|
| Môn, lớp | Phát triển phần mềm hướng dịch vụ, INT1448-20261-01 | Lập trình Web nâng cao, RIPT1411-20261-02 |
| Giảng viên | Nguyễn Việt Dũng | ThS. Ngô Văn Nhận |
| Đề gốc | `wattprint-fastapi/docs/course/soa/de-bai-soa.pdf` | `wattprint-nextjs/docs/course/web/de-bai-web.pdf` |
| Nộp | Báo cáo PDF ≥30 trang, mã nguồn, OpenAPI, Postman, slide ≤10, demo trực tiếp và vấn đáp từng người | Báo cáo PDF ≤20 trang nội dung (không tính bìa, mục lục, tài liệu tham khảo), video 5-10 phút, repo `<MãNhóm>_LTWNC_CuoiKy`, README tài khoản demo từng vai trò và script seed |
| Domain | https://wattprint-dashboard.vercel.app/ | cùng domain |

Năm bản audit (thư mục `audit/`) cho thấy ba nhóm việc:
1. Chỗ đề bắt buộc mà code chưa đạt: state toàn cục, test component, coverage, `loading.tsx`, phân trang hoặc virtualization, hook generic, lỗi 4xx/503/504 chưa đồng bộ, demo một lệnh.
2. Chỗ code lệch quy chuẩn của chính repo (khoảng 75 việc sửa code, nhỏ).
3. Docs tự mâu thuẫn hoặc lỗi thời (khoảng 100 việc sửa docs). Khoảng 48 phát hiện của audit đầu bị bác, vì docs đã ghi lý do (xem `audit/verify-*.md`).

## Kết quả mong muốn

1. Mọi yêu cầu của hai đề đạt, mỗi yêu cầu có bằng chứng chạy lại được bằng một lệnh.
2. Mọi kỹ thuật đã áp dụng được áp đúng phạm vi, đúng chuẩn, theo docs repo và docs chính thức.
3. Hai báo cáo viết từ bản trắng, trên `docs/course/template/bao-cao-ptit.docx`, kèm bảng so sánh trước và sau.
4. Hà và Trang viết tài liệu theo cột "Tài liệu phụ trách" của `docs/course/phan-cong.md`. Giang soát lại.

## Ràng buộc

Xem `decisions.md` mục Quy trình.
