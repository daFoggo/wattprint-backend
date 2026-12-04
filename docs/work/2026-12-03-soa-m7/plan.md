# M7: kiểm thử và đo lỗi (lane L)

Record: `docs/system/architecture/target.md`, mục 10, M7 (đây là intent và spec; phê duyệt theo lệnh "tự quyết").

Mỗi bước một commit.

| Bước | Tệp | Kiểm bằng |
|---|---|---|
| 7.1 OpenAPI + 4xx | `libs/wattprint_common/.../exceptions.py` (`ErrorBody`, `errors()`), routes của 4 service | test theo service: mỗi route khai đúng tập mã 4xx |
| 7.2 Postman | `docs/course/soa/api/postman/` (một bộ mỗi service, ≥10 request, có lỗi nghiệp vụ), job newman trong CI nếu stack dựng được từ clone sạch | newman trên stack đang chạy |
| 7.3 Kịch bản lỗi | `docs/course/soa/api/fault-results.md` (thêm số "sau"; số K cũ là "trước") | đo trên stack đang chạy; dừng container cần chủ repo duyệt |
| 7.4 Tài liệu | README, `requirement-map.md`, `report/07`, `08`, `docs/system/architecture/README.md` | đối chiếu với mã |

Standards: `.claude/rules/tests.md`, `auth.md`; skill `fastapi`.

Khai lỗi: `APIRouter(responses=errors(...))` cho mã chung của router, `responses=errors(...)` ở route cho mã riêng. Không đổi hành vi. Route `/internal/*` ẩn khỏi schema nên không khai.
