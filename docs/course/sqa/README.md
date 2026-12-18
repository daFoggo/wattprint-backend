# Đảm bảo chất lượng phần mềm

| Tệp | Nội dung |
|---|---|
| [yeu-cau-bao-cao-sqa.pdf](yeu-cau-bao-cao-sqa.pdf) | Yêu cầu báo cáo Project (bản mới, thay bản cũ). Báo cáo chính 6-10 trang A4, không tính bìa, tài liệu tham khảo, phụ lục cá nhân; nộp trước 12h 19/12/2026 |
| [mau-phu-luc-ca-nhan-sqa.docx](mau-phu-luc-ca-nhan-sqa.docx) | Mẫu phụ lục cá nhân (phiếu khai báo công việc và đóng góp), nộp riêng trong 2 tiếng kể từ khi có thông báo |
| [bai-giang-sqa-ript.pdf](bai-giang-sqa-ript.pdf), [bai-giang-sqa-studocu.pdf](bai-giang-sqa-studocu.pdf) | Bài giảng |
| [chon-chuc-nang.md](chon-chuc-nang.md) | Tiêu chí và xếp hạng chức năng ứng viên, chức năng đã chọn |
| [report/](report/) | Báo cáo: mục lục, `00-mo-dau.md`, mục `01` đến `05`. Viết theo bản yêu cầu cũ, cần dựng lại theo cấu trúc 5 phần của bản mới |

> **Mục VIII (không dùng AI) được miễn.** Đây là quy định chung có trong nhiều file yêu cầu. Nhóm đã xin phép giảng viên và được cho phép, nên bỏ qua mục VIII khi đối chiếu báo cáo và phụ lục. Báo cáo không cần phần khai báo AI.

`report/build_docx.py` dựng tệp Word theo mẫu của trường và in số trang thân bài để kiểm giới hạn trang. Chạy `uv run build_docx.py` trong `report/`, máy cần có Word.
