# Spec: kiến trúc đích chốt
Intent: intent.md. Status: approved (quyền quyết được giao). Record: none

## Requirements
1. Mỗi quyết định kiến trúc dẫn một bằng chứng file:line từ mã hiện tại (research.md) hoặc nói rõ là chưa kiểm.
2. Năm service (account, energy, copilot, notification, text2sql), mỗi service có mã, database, OpenAPI riêng; không khóa ngoại, SQL hay quyền ghi chéo database.
3. RabbitMQ chỉ chở việc có bên phát và bên nhận không chờ nhau; mỗi việc còn lại dùng cơ chế khớp hơn, nói rõ lý do.
4. Hợp đồng đủ để viết mã: danh sách route nội bộ, sự kiện, bảng sở hữu, thứ tự route ở gateway, timeout/thử lại từng lời gọi.
5. Lộ trình: mỗi mốc có việc, tệp chính, test chứng minh, phụ thuộc, cỡ, yêu cầu đề đạt được và điểm dừng.
6. Đối chiếu từng yêu cầu bắt buộc và điểm cộng của đề với phần tử của thiết kế.

## Design
Thân là docs/system/architecture/target.md (nguồn duy nhất). Bằng chứng: research.md.

## Approaches considered
- Thông báo ở lại insight (bảo thủ) vs tách service riêng: chọn tách vì SMTP chạy trong giao dịch có khóa dòng (mail.py:217-250), claim trước khi gửi, Telegram không kiểm đồng ý, mail đọc thô bảng của account và energy.
- Tách nilm/insight khỏi energy: loại vì NILM ghi ước tính và checkpoint cùng một giao dịch (runner.py:260-278) và bốn mô-đun đọc ước tính.
- Số đo qua broker cho text2sql: loại; kéo theo watermark bằng worker nạp có sẵn của agent.
- Một DB nhiều schema: loại (người dùng chọn mỗi service một database).

## Areas of concern
Xem mục 12 của target.md: các mục chưa kiểm (home/privacy, mart ai, create_watch chống trùng, khối lượng kéo lần đầu, bill lookback, include compose agent, 202 ở web, SMTP của Keycloak).

## Open questions carried forward
Không.
