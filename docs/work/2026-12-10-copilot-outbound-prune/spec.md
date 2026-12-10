# Copilot dọn nhật ký gửi ra ngoài sau 90 ngày

Lane M. File này thuộc `services/copilot`, nằm trong `riskyPaths`.

## Vấn đề

Trang quyền riêng tư công khai ghi nhật ký gửi ra ngoài được giữ 90 ngày. Core và Notification có dọn. Copilot không gọi `outbound.prune()`, nên `public.tb_outbound_log` của Copilot giữ mãi.

## Yêu cầu

- R1. Upkeep của Copilot xóa dòng `tb_outbound_log` quá 90 ngày, không phụ thuộc `RETENTION_TIERS`.
- R2. Dòng trong 90 ngày được giữ.
- R3. Tài liệu lưu giữ mô tả đúng hành vi mới.

## Thiết kế

Gọi `wattprint_common.outbound.prune()` có sẵn trong `copilot_service/services/upkeep.py`. Không thêm job, bảng hay cấu hình.
