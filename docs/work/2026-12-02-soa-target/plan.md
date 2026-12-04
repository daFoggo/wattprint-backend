# Plan: kiến trúc đích SOA
Spec: spec.md. Approved by: Nguyễn Trường Giang (giao quyền quyết), 2026-12-02. Record: none

## Global constraints
- Cổng ngoài 11093 chỉ còn Envoy.
- Mỗi service một database; không khóa ngoại chéo.
- Sơ đồ theo skill diagram-design, profile wattprint.

## Tasks
### 1. Tài liệu kiến trúc đích và kế hoạch mốc
- Files: docs/system/architecture/target.md
- Interfaces: produces mốc A, B1-B5, C, D (D1 RabbitMQ, D2 read model text2sql), E dùng làm kế hoạch triển khai sau này
- Test that proves it: mọi tham chiếu mã (đường dẫn, dòng, số đếm) kiểm lại bằng grep/đọc mã; liên kết tài liệu qua scripts/check_links
- Standards: docs rules của repo, technical-writing

### 2. Hai sơ đồ
- Files: docs/diagrams/target-architecture.{html,svg}, docs/diagrams/target-data.{html,svg}
- Test that proves it: self_check.py và verify_geometry.py 0 lỗi; xem ảnh render
- Standards: diagram-design (wattprint)

## Risks
Tài liệu sai so với mã hoặc tự mâu thuẫn (số service, DB, text2sql) làm hỏng kế hoạch sau này.

## Review focus
Mâu thuẫn còn sót giữa target.md, sơ đồ và đề; chỗ nào vẫn dùng chung dữ liệu; luồng sự kiện cho text2sql có thực hiện được bằng mã hiện tại.
