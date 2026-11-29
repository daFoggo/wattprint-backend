# Chuyển tài liệu SOA sang kiến trúc WattPrint hiện tại

Lane M. Thay đổi thuộc một mảng tài liệu và các bản xuất tương ứng. Mốc kiểm tra là cây làm việc tại ngày 30/11/2026, với commit nền FastAPI `5ae67bf`, agent `6157dd2`, Next.js `a1c91af`, Expo `381ca61` và video `38ff603`.

## Yêu cầu

- Đối chiếu đề xuất môn học với mã nguồn và cấu hình của các repo WattPrint trước khi sửa.
- Diễn giải kiến trúc vận hành theo ranh giới thật. API và worker FastAPI dùng chung kho nghiệp vụ. Text2SQL chạy riêng và truy vấn dữ liệu qua giao diện chỉ đọc được cấp quyền.
- Cập nhật tài liệu kiến trúc, báo cáo Word/PDF và slide PowerPoint/PDF. Các sơ đồ và bản nháp cũ của học phần chỉ còn dùng để truy vết phương án đề xuất.
- Đối chiếu yêu cầu môn học với bằng chứng hiện có. Các mục dự kiến, thử nghiệm chưa chạy, trạng thái production và số đo phải được ghi đúng mức bằng chứng.

## Kế hoạch kiểm tra

1. Đọc Compose và điểm vào của API, worker và ứng dụng khách. Theo dấu luồng số đo, kế hoạch tiết kiệm và Wappi đến nơi ghi hoặc đọc dữ liệu.
2. Viết nguồn hiện trạng và bảng đối chiếu. Cập nhật các nguồn xuất hiện có, giữ định dạng báo cáo, bìa và tài sản hình ảnh phù hợp.
3. Dựng lại bốn bản xuất. Kiểm tra nội dung đã xuất, bố cục, liên kết, kết quả lint/format/boundary của repo và review độc lập.
