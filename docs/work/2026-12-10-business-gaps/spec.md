# Spec: tám lỗi nghiệp vụ

Intent: [intent.md](intent.md). Người dùng duyệt ngày 2026-12-10 và giao mọi quyết định tiếp theo. Hai repo: `wattprint-fastapi` và `wattprint-nextjs`.

## Yêu cầu

| ID | Hiện tại | Sau khi sửa | Nơi sửa |
|---|---|---|---|
| R1 | Mức chi tiết của email cảnh báo chốt lúc tạo thư | Lúc gửi, người nhận đang ở mức `daily` thì nhận bản chung | notification `sender.py`, account `internal.py` |
| R3 | Nhận lời mời xong, Core lỗi thì web báo thất bại | Lỗi `energy_unavailable` hoặc `energy_timeout` chỉ xảy ra sau khi đã gia nhập, nên web vào dashboard | dashboard `features/home/actions.ts` |
| R5 | Khách demo thấy nút phản hồi ở trang thiết bị, bấm thì 403 | Không hiện nút, giống trang cảnh báo | dashboard `devices/[id]/page.tsx` |
| R6 | Xóa tài khoản còn lại dòng gửi thử email trong `tb_idempotency` | `forget_user` xóa luôn | notification `consumers.py` |
| R7 | Lỗi `needs_hourly` hiện thành lỗi chung | Có câu riêng, tiếng Việt và Anh | dashboard `features/insight` |
| R8 | Landing khai `Web, iOS, Android` | Khai `Web` | `apps/web` `structured-data.tsx` |
| R9 | Web chặn diện tích dưới 1 m², backend nhận | Cả hai chặn dưới 1 m² | core `schema_home.py`, dashboard `schemas.ts` |
| R10 | Hai chú thích ghi sai số ngày giữ dữ liệu | Chú thích đúng | core `jobs.py`, `replay_refit.py` |

## Cách làm đã chọn

| Chỗ | Chọn | Bỏ |
|---|---|---|
| R1 | Thư lưu cả hai bản, lúc gửi chọn theo mức hiện tại | Dựng lại thư lúc gửi, vì phải giữ thêm dữ liệu sự kiện |
| R3 | Sửa ở web | Đổi API trả 204, vì đổi hợp đồng với mọi client |

## Areas of concern

- R1: người được nâng từ `daily` lên `hourly` vẫn nhận bản chung nếu thư tạo trước đó. Chấp nhận, vì lệch về phía kín hơn.
- R1: thư đang chờ lúc triển khai chỉ có một bản. Thư đó giữ cách gửi cũ.
- R9: dữ liệu cũ dưới 1 m² vẫn đọc được, chỉ không lưu mới.

## Mục đã loại

R2 (nút xóa chat khi chưa có nhà) không phải lỗi. `copilot_service/consumers.py` xóa chat của nhà khi thành viên rời hoặc bị xóa, và API chat đòi phải có nhà.

R4 (lưu cài đặt nhà nửa chừng) cũng không phải lỗi. Không màn nào gửi trường nhà và tùy chọn thư trong một lần lưu. Phát hiện ở review R1.

## Docs

Cập nhật các chương trong `docs/business` có nhắc những hành vi trên.
