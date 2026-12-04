# Plan: kiến trúc đích chốt
Spec: spec.md. Approved by: Nguyễn Trường Giang (giao quyền quyết), 2026-12-02. Record: none

## Global constraints
Năm service, mỗi service một DB; Envoy; RabbitMQ quorum + outbox + inbox; sơ đồ theo diagram-design (profile wattprint).

## Tasks
### 1. Hồ sơ nghiên cứu
- Files: docs/work/2026-12-02-soa-final/research.md
- Test that proves it: mỗi dòng có file:line; các phát hiện quan trọng tự đọc lại mã
### 2. Tài liệu chốt
- Files: docs/system/architecture/target.md (viết lại), docs/system/architecture/README.md (liên kết)
- Test that proves it: không mâu thuẫn số route (15+2+30+9=56 công khai, +2 mới), số FK (15), tên bảng; liên kết kiểm bằng script liên kết của repo
### 3. Ba sơ đồ
- Files: docs/diagrams/target-architecture.*, target-data.*, target-alert-flow.*
- Test that proves it: self_check và verify_geometry 0 lỗi; xem ảnh

## Risks
Bằng chứng từ trợ lý đọc mã có thể sai; các phát hiện quyết định đã tự kiểm lại.

## Review focus
Chỗ nào vẫn gắn cơ chế cho đủ điểm; luồng thông báo hai pha có lỗ; ownership có bảng nào lọt; lộ trình có phụ thuộc vòng.
