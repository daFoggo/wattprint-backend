# Intent: áp dụng đúng saga, RabbitMQ, gateway vào ca dùng thật
Author: Nguyễn Trường Giang. Status: accepted. Source: hội thoại 2026-12-02 ("áp dụng đúng vào usecase của dự án, không máy móc, làm triệt để; vẫn đáp ứng toàn bộ yêu cầu đề"). Record: none

## Problem
Bản kiến trúc đích chọn saga, RabbitMQ và gateway chủ yếu vì đề đòi. Chưa kiểm xem dự án có ca dùng thật cho từng cái, hay chỉ đặt vào cho đủ điểm.

## Proposed outcome
Mỗi yêu cầu đề (gateway, saga/PENDING, RabbitMQ, timeout/retry, JWT, breaker) gắn với một ca có thật trong mã, có bằng chứng file:line; chỗ nào mã đã có cơ chế đúng hơn thì không dùng thừa. Vẫn đạt đủ yêu cầu đề. Giữ 4 database.

## Affected users and systems
docs/system/architecture/target.md, hai sơ đồ đích. Chưa đổi mã.

## Constraints
Không giảm yêu cầu đề; không chắp vá; Text2SQL là service chính thức.

## Open questions
Không.
