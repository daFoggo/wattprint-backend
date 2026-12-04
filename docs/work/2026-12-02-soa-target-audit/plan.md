# Plan: áp dụng đúng vào ca dùng thật
Spec: spec.md. Approved by: Nguyễn Trường Giang (giao quyền quyết), 2026-12-02. Record: none

## Global constraints
Mỗi service một database; bốn service; sơ đồ theo diagram-design.

## Tasks
### 1. Sửa target.md theo audit
- Files: docs/system/architecture/target.md
- Test that proves it: mỗi tham chiếu file:line mới đối chiếu với mã; không còn câu mâu thuẫn (grep RabbitMQ, text2sql, 125, ext_authz)
- Standards: technical-writing
### 2. Sơ đồ
- Files: docs/diagrams/target-architecture.{html,svg}, target-data.{html,svg}
- Test that proves it: self_check, verify_geometry 0 lỗi, xem ảnh

## Risks
Trích dẫn file:line sai; mốc mới (C3, E4, D2 kéo) thiếu kiểm.

## Review focus
Có chỗ nào vẫn đặt cơ chế cho đủ điểm; kéo text2sql có khả thi; saga khách demo có lỗ.
