# Spec: kiến trúc đích SOA
Intent: intent.md. Status: approved (quyền quyết được người dùng giao). Record: none

## Requirements
1. Ít nhất 3 service nghiệp vụ, mỗi service có mã, DB và OpenAPI riêng; không service nào đọc, ghi hay có khóa ngoại sang DB của service khác (kể cả text2sql).
2. Một gateway là điểm vào duy nhất, chỉ định tuyến và chính sách (JWT, authz, rate limit, breaker, bulkhead).
3. Mọi lời gọi giữa service có timeout, thử lại, phân biệt 4xx với 503/504; URL từ env; mỗi service có `GET /health`.
4. Một luồng qua ≥2 service có hoàn tác hoặc trạng thái chờ; một luồng phụ RabbitMQ có consumer idempotent và DLQ.
5. Kế hoạch theo mốc, mỗi mốc kết thúc bằng hệ thống chạy được và nêu yêu cầu đề nào đạt thêm.

## Design
Thân thiết kế là `docs/system/architecture/target.md` (nguồn duy nhất; không chép lại ở đây). Tóm tắt: giữ Python/FastAPI và Keycloak; Envoy; RabbitMQ; bốn service account, energy, copilot, text2sql; mỗi service một database; text2sql nhận số liệu từ energy qua sự kiện vào read model riêng; saga xóa tài khoản do account điều phối.

## Approaches considered
- **DB:** một instance nhiều schema (rẻ, nhưng vẫn dùng chung DB: bị loại); mỗi service một database (chọn).
- **Text2SQL đọc dữ liệu energy:** view chỉ đọc trên energy-db (chia sẻ DB trá hình: loại); route đọc của energy (agent sinh SQL tự do nên không dùng được: loại); read model riêng nuôi bằng sự kiện (chọn).
- **Số service:** tách nhỏ billing/insight/nilm khỏi energy (mỗi lần làm mới hóa đơn thành lời gọi mạng trong vòng lặp: loại); ba service nghiệp vụ cộng text2sql (chọn).

## Areas of concern
- Khối lượng phát lần đầu cho dữ liệu replay; chưa đo.
- Bộ lọc đồng ý/độ chi tiết ở `copilot_ro` hiện nằm ở đâu; quyết việc áp trước khi phát.
- Web có chấp nhận 202 ở `DELETE /users/me` không; compose của agent có `include:` được không; NILM có chung giao dịch ghi với energy không.
- Ước lượng ngày công chưa tính lại sau khi thêm D2.

## Open questions carried forward
Xem Areas of concern.
