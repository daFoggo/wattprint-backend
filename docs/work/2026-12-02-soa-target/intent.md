# Intent: kiến trúc đích SOA cho WattPrint
Author: Nguyễn Trường Giang. Status: accepted (người dùng giao quyền quyết, "m xem hướng nào chuẩn nhất, không chắp vá").
Source: hội thoại 2026-12-02. Record: none

## Problem
Đề bài lớn SOA đòi microservice thật: ≥3 service nghiệp vụ, mỗi service có mã và dữ liệu riêng, một gateway, timeout/retry, saga hoặc PENDING, Docker một lệnh. Hiện chỉ có một backend FastAPI modular monolith dùng chung một DB cùng agent Text2SQL. Chưa có kiến trúc đích nào đáp ứng đề.

## Proposed outcome
Một tài liệu kiến trúc đích (`docs/system/architecture/target.md`), hai sơ đồ (`docs/diagrams/target-architecture.*`, `target-data.*`) và kế hoạch theo mốc từ hiện trạng. Không viết mã, không viết báo cáo cuối.

## Affected users and systems
Cả bốn repo (backend, agent, web, expo) ở các mốc sau; phiên này chỉ đổi tài liệu trong wattprint-fastapi.

## Constraints
- Stack linh hoạt (đề chỉ gợi ý Node/Express, Envoy, RabbitMQ). Không chắp vá: mỗi service sở hữu dữ liệu của nó.
- Text2SQL là service chính thức của hệ thống.
- Nhóm 3 người; bảo vệ bằng demo một lệnh và vấn đáp.
- Ngoài phạm vi: báo cáo, slide, triển khai.

## Open questions
- Có chấp nhận read model cho text2sql không (người dùng: giao quyền quyết).
