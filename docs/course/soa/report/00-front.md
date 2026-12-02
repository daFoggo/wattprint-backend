# BÁO CÁO BÀI TẬP LỚN

**Học phần:** Kiến trúc hướng dịch vụ (SOA)

**Đề tài:** WattPrint, hệ thống theo dõi điện năng hộ gia đình theo kiến trúc nhiều thành phần

| Mục | Nội dung |
|---|---|
| Trường, khoa | [Tên trường, khoa] |
| Giảng viên | [Họ tên giảng viên] |
| Nhóm | 3 sinh viên |
| Sinh viên 1 | [Họ tên], [MSSV], [vai trò] |
| Sinh viên 2 | [Họ tên], [MSSV], [vai trò] |
| Sinh viên 3 | [Họ tên], [MSSV], [vai trò] |
| Mã nguồn | [Địa chỉ kho Git của backend, của agent Text2SQL và của web] |
| Ngày nộp | [dd/mm/yyyy] |

## Mục lục

[MỤC LỤC: sinh tự động khi dựng PDF từ các chương 01 đến 08 và phụ lục 99]

## Danh mục hình

[DANH MỤC HÌNH: sinh tự động khi dựng PDF. Nguồn các hình: thư mục `figures/`]

## Danh mục bảng

[DANH MỤC BẢNG: sinh tự động khi dựng PDF]

## Tóm tắt

WattPrint cho một hộ gia đình xem điện năng tiêu thụ theo thời gian thực, theo từng thiết bị, quy ra tiền theo biểu giá bậc thang của EVN, nhận cảnh báo khi dùng bất thường và hỏi trợ lý Wappi bằng tiếng Việt. Báo cáo này mô tả hệ thống đúng như nó chạy ngày 02/12/2026, đối chiếu từng yêu cầu của đề bài với mã nguồn và với hệ thống đang chạy.

Hệ thống gồm một API FastAPI, ba tiến trình nền dùng chung ảnh Docker với API (phát lại số đo, phân tích, tách điện năng theo thiết bị), một cơ sở dữ liệu TimescaleDB, máy chủ danh tính Keycloak và một dịch vụ Text2SQL độc lập ở repo riêng. Chưa có API gateway và chưa có hàng đợi thông điệp. Envoy là phương án đề xuất, trình bày ở chương 7 và ở tệp `envoy-gateway-design.md`. Chương 8 đề xuất kiến trúc mục tiêu gồm ba service (account, energy, copilot) sau Envoy, nối bằng HTTP nội bộ và RabbitMQ, kèm saga xóa tài khoản. Chương 8 là đề xuất, chưa triển khai: các chương 1 đến 6 mô tả hệ thống đang chạy, chương 7 và 8 mô tả điều chưa có. Báo cáo ghi rõ yêu cầu nào đã đạt, đạt một phần hoặc chưa đạt (chương 6), kèm đường dẫn tệp và số dòng làm bằng chứng.

Phép thử lỗi (tắt hoặc làm chậm một dịch vụ) đã đo ngày 02/12/2026 cho sáu kịch bản K1 đến K6, và bộ Postman 14 request đã chạy (14/14 đạt, 28 assertion). Số liệu thô nằm ở `docs/course/soa/api/`. Không có con số nào trong báo cáo được ước lượng. Số nào chưa đo được ghi rõ "chưa đo" kèm lý do.

## Lời cam đoan

Nhóm cam đoan báo cáo này và mã nguồn kèm theo do nhóm thực hiện. Mọi nguồn bên ngoài đều được ghi rõ: bộ dữ liệu REFIT dùng cho nhà demo, biểu giá điện theo các quyết định của Bộ Công Thương, các thư viện và dịch vụ nêu ở mục 2.5. Nhóm không sao chép bài của nhóm khác.

| Họ tên | Chữ ký | Ngày |
|---|---|---|
| [Sinh viên 1] | | |
| [Sinh viên 2] | | |
| [Sinh viên 3] | | |

## Khai báo sử dụng công cụ AI

Quy định 6 của đề bài cho phép dùng công cụ AI để lập trình hoặc làm slide, với điều kiện khai báo trong báo cáo và mọi thành viên giải thích được cách làm cùng từng phần mã. Nhóm khai báo như sau.

| Công cụ | Dùng cho | Phạm vi |
|---|---|---|
| Claude Code (Anthropic) | Viết và sửa mã nguồn backend, web và agent trong quá trình phát triển, kể cả bộ kiểm thử | Phần lớn mã của hệ thống |
| Claude Code | Viết tài liệu kỹ thuật trong thư mục `docs/` và các chương của báo cáo này | Văn bản, bảng, đối chiếu mã nguồn |
| Claude Code, kỹ năng diagram-design | Vẽ các sơ đồ trong thư mục `figures/` (SVG và HTML) | Toàn bộ sơ đồ |
| Mô hình ngôn ngữ qua OpenRouter | Là một thành phần của sản phẩm: trợ lý Wappi, bộ lọc an toàn, sinh SQL của Text2SQL | Chạy trong hệ thống, không phải công cụ viết mã |

Cách nhóm kiểm soát phần do AI viết.

| Biện pháp | Nội dung |
|---|---|
| Đối chiếu với hệ thống chạy | Mọi con số trong báo cáo được kiểm lại với `/openapi.json`, `docker compose config`, `docker ps`, truy vấn cơ sở dữ liệu hoặc mã nguồn. Số nào chưa kiểm được ghi rõ là chưa kiểm |
| Bằng chứng theo dòng | Chương 6 ghi tệp và số dòng cho từng yêu cầu để giảng viên mở ra kiểm |
| Kiểm thử | Bộ kiểm thử pytest có 1073 ca được thu thập (đếm ngày 02/12/2026). Các kiểm tra tĩnh (`ruff`, kiểm ranh giới mô-đun) chạy trong CI |
| Giải thích được | Mỗi thành viên chịu trách nhiệm giải thích một nhóm thành phần theo bảng phân công bên dưới và phải trả lời vấn đáp về mã của phần đó |

Phân công giải thích khi vấn đáp.

| Thành viên | Thành phần chịu trách nhiệm giải thích |
|---|---|
| [Sinh viên 1] | [Ví dụ: xác thực Keycloak, tài khoản khách, xóa tài khoản] |
| [Sinh viên 2] | [Ví dụ: ghi số đo, tổng hợp, hóa đơn, tác vụ nền insight và nilm] |
| [Sinh viên 3] | [Ví dụ: trợ lý Wappi, agent Text2SQL, triển khai Docker] |

Nhóm ghi thẳng một điều: phần lớn dòng mã do Claude Code viết theo yêu cầu của nhóm, nhóm chọn kiến trúc, đặt quy tắc nghiệp vụ, xem xét và nghiệm thu từng thay đổi. Việc phân công ở bảng trên là cam kết giải thích, không phải mô tả ai gõ phím.
