# Đảm bảo chất lượng phần mềm

| Tệp | Nội dung |
|---|---|
| [yeu-cau-thi-sqa.pdf](yeu-cau-thi-sqa.pdf) | Yêu cầu tiểu luận và bài thi. Báo cáo nhóm tối đa 4 trang A4, phụ lục cá nhân 1 trang/người, nộp trước 12h 19/12/2026 |
| [bai-giang-sqa-ript.pdf](bai-giang-sqa-ript.pdf), [bai-giang-sqa-studocu.pdf](bai-giang-sqa-studocu.pdf) | Bài giảng |
| [chon-chuc-nang.md](chon-chuc-nang.md) | Tiêu chí và xếp hạng chức năng ứng viên, chức năng đã chọn |
| [report/](report/) | Báo cáo: mục lục, `00-mo-dau.md`, mục `01` đến `05`. Nhóm một người nên phần cá nhân gộp vào Bảng 0.1 |
| [report-tien-dien/](report-tien-dien/) | Bản song song để đối chiếu: tính tiền điện theo bậc, giá trị biên và phủ nhánh trên `_tier_split`. Build: `uv run build_docx.py ../report-tien-dien` trong `report/` |

`report/build_docx.py` dựng tệp Word theo mẫu của trường và in số trang thân bài (không tính bìa, phụ lục) để kiểm giới hạn 4 trang. Chạy `uv run build_docx.py` trong `report/`, máy cần có Word.
