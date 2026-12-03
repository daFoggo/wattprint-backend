# M6 review

Base: fastapi `fa0f7a7`, agent `dce4aa8`. Snapshot R1: fastapi `62f28c5`, agent `c140bda`. Ngân sách: R1 full + tối đa 2 vòng scoped; đã dùng R1, R2.

## R1 (full, sdlc:reviewer): must=2 should=0 minor=3

| # | Mức | Phát hiện | Sửa |
|---|---|---|---|
| 1 | Must | View `_1d` của agent để lộ `last_w` cho mức `daily` | revision `d2f8a4c61b95`, test fail trước |
| 2 | Must | Mốc xóa xóa cả ô giờ/ngày chứa số đo mới | chỉ xóa ô kết thúc trước mốc, test fail trước |
| 3 | Minor | Có thể chồng hai lượt kéo | bỏ qua khi lượt trước chưa xong |
| 4 | Minor | Test cột export rỗng với tập không có dòng | đọc cột từ chính câu SQL |
| 5 | Minor | Docstring `claims.py` cũ | sửa |

Reviewer không phán xét: một khóa `TEXT2SQL_SERVICE_KEY` cho cả API, claim và export (spec chọn vậy; ghi trong `docs/debt.md`).

## R2 (scoped): ship, must=0 should=0 minor=0

## Kiểm chứng (2026-12-03)

- fastapi full suite trong container api: `1268 passed, 4 skipped, 24 deselected` (726 s).
- agent: `398 tests OK (skipped=17)` trước bản sửa; sau sửa chạy `test_analytics_sync`, `test_analytics_views` trên PostgreSQL thật: 12 OK; upgrade, downgrade, upgrade được.
- Stack thật: cột, kiểu và số dòng 12 view khớp giữa hai database; `query_data` mức `daily` không lấy được dòng giờ, mức `hourly` trả lời được; SQL theo dõi sinh trên bản đọc chạy được trên `copilot_ro` của energy; tắt `api` thì text2sql vẫn trả lời; xóa một nhà tạm thì bản đọc sạch sau lượt kéo; sau bản sửa, `daily` thấy 371 ô ngày, 0 `last_w`.
- Sự kiện `account.member.removed` đi từ account-db qua RabbitMQ tới energy và copilot (nợ kiểm của M5).
- Verifier: bỏ, đã kiểm tay trên stack. Chưa đo: hiệu năng lượt kéo toàn bộ ở dữ liệu lớn hơn demo.
- Dump trước khi đổi: `backups/wattprint-agent-pre-m6-20261203.dump` (ngoài repo).

## Quyết định được ủy quyền

- View nằm trong schema `copilot_ro` (không phải `analytics`) để SQL không đổi tên.
- Cổng host của account-db, copilot-db đổi sang 11112, 11113 (M5 đã trùng cổng với agent).
- Khóa của agent nằm ở `.env.wattprint` (không sửa `.env`); connection mới `wattprint`, `TEXT2SQL_CONNECTION_ID` mới đã ghi vào `.env` của fastapi (id cũ không tồn tại trong metadata của agent).
