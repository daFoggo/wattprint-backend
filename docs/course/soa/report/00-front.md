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

WattPrint cho một hộ gia đình xem điện năng tiêu thụ theo thời gian thực và theo từng thiết bị, quy ra tiền theo biểu giá bậc thang của EVN, nhận cảnh báo khi dùng bất thường và hỏi trợ lý Wappi bằng tiếng Việt. Báo cáo mô tả hệ thống đúng như nó chạy ngày 04/12/2026, đối chiếu từng yêu cầu của đề bài với mã nguồn và với các lần đo.

Backend gồm năm service sau một gateway Envoy. Account giữ danh tính, thành viên và saga xóa tài khoản. Energy (`services/core`: api, insight, nilm, replay) giữ nhà, số đo, hóa đơn và cảnh báo. Copilot chạy trợ lý Wappi. Notification gửi thư và Telegram. Text2sql là service sinh SQL, nằm ở repo `wattprint-agent` và chỉ đọc một bản sao dữ liệu của riêng nó. Mỗi service có mã, Dockerfile và database riêng. Các service gọi nhau qua HTTP có timeout, thử lại và breaker, và báo sự kiện qua RabbitMQ (outbox ở bên phát, inbox ở bên nhận, hàng chết sau 5 lần giao). Xóa tài khoản là một saga qua năm bên, có trạng thái, bù trừ và chạy tiếp sau lỗi.

Kết quả đối chiếu 8 yêu cầu bắt buộc và 4 điểm cộng nằm ở chương 6: 6 yêu cầu bắt buộc đạt đủ, 2 đạt một phần (OpenAPI của text2sql chưa khai lỗi 4xx; chưa có một lệnh dựng cả hệ thống gồm text2sql). Cả 4 điểm cộng có làm, riêng CI còn đỏ ở lần chạy gần nhất đã kiểm. Bốn bộ Postman (60 request, 88 assertion) chạy qua gateway, 0 lỗi. Phép thử lỗi trước khi tách (K1 đến K6, 02/12/2026) và sau khi tách (03/12/2026) nằm ở `docs/course/soa/api/`. Mọi con số trong báo cáo lấy từ các tệp đó hoặc từ mã. Số nào chưa đo ghi "chưa đo".

Cách đọc: chương 2 và 3 cho kiến trúc và API, chương 4 cho độ tin cậy, chương 5 cho triển khai và kiểm thử, chương 7 và 8 mô tả chi tiết gateway, sự kiện và saga, chương 6 đánh giá toàn bộ.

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
| Mô hình ngôn ngữ qua OpenRouter | Là một thành phần của sản phẩm: trợ lý Wappi, bộ lọc an toàn, sinh SQL của text2sql | Chạy trong hệ thống, không phải công cụ viết mã |

Cách nhóm kiểm soát phần do AI viết.

| Biện pháp | Nội dung |
|---|---|
| Đối chiếu với hệ thống chạy | Mọi con số trong báo cáo lấy từ mã nguồn, `docker-compose.yml`, `envoy/envoy.yaml`, tệp OpenAPI xuất từ mã, hoặc từ kết quả đo trong `docs/course/soa/api/`. Số nào chưa đo ghi rõ là chưa đo |
| Bằng chứng theo dòng | `requirement-map.md` và chương 6 ghi tệp và số dòng cho từng yêu cầu để giảng viên mở ra kiểm |
| Kiểm thử | Lần chạy pytest đầy đủ gần nhất ghi trong `AGENTS.md`: 1276 passed, 7 skipped, 26 deselected (04/12/2026). Các kiểm tra tĩnh (`ruff`, kiểm ranh giới mô-đun, kiểm sở hữu dữ liệu) chạy trong CI |
| Giải thích được | Mỗi thành viên chịu trách nhiệm giải thích một nhóm thành phần theo bảng phân công bên dưới và phải trả lời vấn đáp về mã của phần đó |

Phân công giải thích khi vấn đáp.

| Thành viên | Thành phần chịu trách nhiệm giải thích |
|---|---|
| [Sinh viên 1] | [Ví dụ: Envoy, account, Keycloak, saga xóa tài khoản] |
| [Sinh viên 2] | [Ví dụ: energy: số đo, hóa đơn, insight, nilm; RabbitMQ và outbox] |
| [Sinh viên 3] | [Ví dụ: copilot, notification, text2sql, Docker và Postman] |

Nhóm ghi thẳng một điều: phần lớn dòng mã do Claude Code viết theo yêu cầu của nhóm, nhóm chọn kiến trúc, đặt quy tắc nghiệp vụ, xem xét và nghiệm thu từng thay đổi. Việc phân công ở bảng trên là cam kết giải thích, không phải mô tả ai gõ phím.
