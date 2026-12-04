# Spec: áp dụng đúng vào ca dùng thật
Intent: intent.md. Status: approved (quyền quyết giao cho người làm). Record: none

## Requirements
1. Saga/PENDING áp vào hai luồng có lỗi nửa chừng thật: xóa tài khoản và tạo khách demo (mỗi luồng ≥2 service), kèm hoàn tác và trạng thái chờ quan sát được.
2. RabbitMQ chỉ chở sự kiện dọn dữ liệu cá nhân (rời nhà, hạ mức, khách hết hạn); mỗi việc còn lại dùng cơ chế mã đã có hoặc kéo qua HTTP, có lý do bằng file:line.
3. Text2SQL không chạm DB của energy; số liệu kéo qua HTTP có watermark vào read model riêng.
4. Gateway: mọi chính sách gateway nhận có ca thật; chính sách cần danh tính ở lại service; chi phí `ext_authz` nêu rõ và đo.
5. Mọi POST thử lại có `Idempotency-Key`; timeout khớp mã (120 s).
6. Vẫn đạt: ≥3 service, OpenAPI+4xx, gateway, timeout/retry/4xx-503-504, health, luồng hoàn tác, Docker một lệnh, Postman, RabbitMQ+DLQ, JWT, breaker/bulkhead, CI.

## Design
`docs/system/architecture/target.md` §2-§7 (nguồn duy nhất); bằng chứng ở audit.md.

## Approaches considered
- Event-per-row qua RabbitMQ cho text2sql (loại: khối lượng, agent đã có worker) vs kéo theo watermark (chọn).
- Thư cảnh báo qua broker (loại: cơ chế claim đã đủ) vs sửa khe hở bằng claim→gửi→SENT (chọn).
- `member_ref` chiếu thành viên vs gọi account có cache (giữ gọi, đóng khi lỗi).
- `ext_authz` gom quyền vs quyền ở từng service (giữ ext_authz; nêu chi phí).

## Areas of concern
`create_watch` chống trùng chưa kiểm; khối lượng kéo lần đầu chưa đo; account chết làm mọi route có đăng nhập 503; Web chấp nhận 202 chưa kiểm.

## Open questions carried forward
Không.
