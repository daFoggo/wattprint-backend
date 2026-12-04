# Bản sao đọc

text2sql không đọc database của api. Worker kéo dữ liệu qua HTTP vào schema `analytics` của `text2sql-db`;
agent chỉ thấy 12 view `copilot_ro`, đã lọc theo một nhà.

```mermaid
sequenceDiagram
  participant W as text2sql-worker
  participant A as api
  participant D as text2sql-db
  participant T as text2sql
  W->>A: GET /api/v1/internal/export/{dataset} (TEXT2SQL_EXPORT_KEY)
  W->>D: xóa theo erased, thay dữ liệu (một transaction)
  Note over T: request chat kèm claim
  T->>D: ghi analytics.tb_scope_token
  T->>D: SELECT copilot_ro.* với app.copilot_token (role analytics_ro)
```

| Việc | Cách làm |
|---|---|
| Chu kỳ | `ANALYTICS_PULL_SECONDS` (300); `ENERGY_EXPORT_URL` rỗng thì không kéo |
| Bảng nhỏ (home, device, bill, alert...) | Thay toàn bộ mỗi lượt |
| Chuỗi theo giờ, theo ngày | Kéo lại 30 / 60 ngày gần nhất; thay toàn bộ mỗi 24 giờ |
| Dữ liệu đã xóa | Dataset `erased`, áp dụng trong cùng transaction |
| Số worker | Chỉ một worker được kéo |

Claim: chuỗi ký bằng `TEXT2SQL_SERVICE_KEY` (`wattprint_common.claims`), gồm `home_id`, `detail` (`daily` | `hourly`),
`exp` tối đa 300 giây. Không có token thì view không trả dòng nào; `detail = daily` thì view theo giờ rỗng.

Hợp đồng cột của view: [tests/contract/analytics_contract.json](../../../tests/contract/analytics_contract.json).
Đổi một view là đổi cả file này, phía export của api và migration.

Thiết lập lần đầu: `analytics_setup` trong [README](../README.md#chạy).
