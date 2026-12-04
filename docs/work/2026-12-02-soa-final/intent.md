# Intent: kiến trúc đích chốt cho SOA
Author: Nguyễn Trường Giang. Status: accepted (giao quyền quyết: "nghiên cứu kỹ các bài toán, chốt kiến trúc final, tài liệu rõ để triển khai"). Source: hội thoại 2026-12-02. Record: none

## Problem
Bản kiến trúc đích trước chọn stack theo đề rồi tìm chỗ gắn vào dự án (RabbitMQ chỉ có việc "thành viên rời nhà", gateway nhiều chính sách không có ca thật). Cần một kiến trúc rút ra từ các bài toán thật của sản phẩm, đủ rõ để triển khai.

## Proposed outcome
`docs/system/architecture/target.md` viết lại thành bản chốt: dịch vụ, dữ liệu, hợp đồng, sự kiện, gateway, luồng, vận hành, lộ trình có việc, tệp, test, kích cỡ. Ba sơ đồ. Hồ sơ nghiên cứu `research.md` làm bằng chứng. Vẫn đạt đủ yêu cầu đề.

## Constraints
Linh hoạt stack; mỗi service một database riêng (giữ); Text2SQL là service chính thức; không chắp vá; chưa viết mã; không viết báo cáo cuối.

## Open questions
Không (các mục chưa kiểm nằm trong spec.md, Areas of concern).
