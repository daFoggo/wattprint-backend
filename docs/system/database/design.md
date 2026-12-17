# Thiết kế database WattPrint

Tài liệu này mô tả database as-built của backend: lưu gì, dữ liệu đi qua đâu, quy tắc vận hành và giới hạn còn mở. Số đo hiệu năng nằm ở [audit.md](audit.md), số liệu gốc ở [audit-results.json](audit-results.json). Luồng giữa các container nằm ở [architecture/README.md](../architecture/README.md).

## Database theo service (từ M5, 2026-12-03)

| Database | Service | Cây alembic | Bảng |
|---|---|---|---|
| `db` | energy (`api`, `replay`, `insight`, `nilm`) | `services/core/alembic` | mọi bảng còn lại |
| `account-db` | account | `services/account/alembic` | `tb_users`, `tb_consent`, `tb_account_codes`, `tb_account_audit`, `tb_home_member`, `tb_home_invite`, `tb_deletion_saga`, `tb_guest_provision`, `tb_outbox`, `tb_processed_message` |
| `copilot-db` | copilot | `services/copilot/alembic` | `ai.ai_*`, `tb_document`, `tb_chunk`, `tb_outbound_log`, `tb_outbox`, `tb_processed_message`, `tb_idempotency` |
| `notification-db` | notification | `services/notification/alembic` | tùy chọn, hàng chờ, sổ gửi |
| `text2sql-db`, `qdrant` | text2sql (`text2sql`, `text2sql-worker`) | `services/text2sql/alembic` | metadata, từ điển, bản đọc `analytics`; vector nằm ở Qdrant |

Phần còn lại của tài liệu này nói về `db` (energy), trừ chỗ ghi tên database khác. Bản cũ của các bảng account, copilot và notification đã bị xóa khỏi `db` bởi revision `a8d3f6b1c4e7` và `c5e9a2d7f1b8` ngày 2026-12-09. Không có khóa ngoại giữa các database; dọn dữ liệu bằng route `erase` và sự kiện `account.*`. Đổi lược đồ của service nào thì thêm revision ở cây của service đó.

## Nguồn

| Nội dung | Nguồn |
|---|---|
| Bảng, cột, ràng buộc | `services/core/app/modules/*/models/`, `services/core/app/models/`; service khác: `services/<tên>/<tên>_service/models/` |
| Lịch sử schema | `services/core/alembic/versions/{,public,ai,updates}/` |
| Ghi số đo | `services/core/app/modules/ops/services/ingest.py` |
| Aggregate, đọc biểu đồ | `services/core/app/modules/energy/services/{aggregates,meter}.py` |
| Hóa đơn | `services/core/app/modules/billing/services/bill.py` |
| Retention theo bậc | `services/core/scripts/apply_retention.py`, `services/core/app/modules/energy/services/retention.py` |

## Hiện trạng

Database `db`, đếm ngày 2026-12-04.

| Hạng mục | Giá trị | Đếm bằng |
|---|---|---|
| Engine | PostgreSQL 18.6, TimescaleDB 2.31.0, pgvector 0.8.1, unaccent, pg_trgm | `select extname, extversion from pg_extension`; image `timescale/timescaledb:2.31.0-pg18` |
| Bảng ORM | 40 | `rg "__tablename__" services/core/app` |
| Bảng có trong database | 59, cộng `alembic_version` (`public` 50, `ai` 8, `etl` 1) | `pg_tables` |
| Bảng không có model ORM | 19: `tb_reading`, `tb_device_estimate`, `ai.dim_home`, `ai.dim_device`, `ai.dim_tariff_plan`, `ai.metric_definition`, `etl.tb_watermark`, và 12 bản cũ của bảng account, copilot | so `pg_tables` với model |
| Hypertable | 3: `tb_reading` (chunk 1 ngày), `tb_device_estimate` (1 ngày), `tb_device_cycle` (30 ngày) | `timescaledb_information.dimensions` |
| Continuous aggregate | 6: `reading_{1m,1h,1d}`, `device_estimate_{1m,1h,1d}` | `timescaledb_information.continuous_aggregates` |
| Policy job | 14: 4 nén, 6 refresh, 4 retention | `timescaledb_information.jobs` |
| Revision Alembic | 64 file: 3 ở gốc, 32 ở `services/core/alembic/versions/public/`, 9 ở `services/core/alembic/versions/ai/`, 20 ở `services/core/alembic/versions/updates/` | `ls services/core/alembic/versions` |
| Head | `b4e1c7a9d302`, một head duy nhất; database dev đang ở head | `alembic heads`, `select version_num from alembic_version` |

Chuỗi revision là một đường thẳng. Thư mục con chỉ phân loại file, không tạo nhánh. Revision mới đặt ở `services/core/alembic/versions/updates/` (đổi đối tượng đã có) hoặc `services/core/alembic/versions/public/` và `services/core/alembic/versions/ai/` (đối tượng mới), `down_revision` là head hiện tại. Không sửa revision đã áp.

## Vì sao energy giữ một database

Billing, NILM, cảnh báo và các màn hình đều cần join chuỗi thời gian với dữ liệu quan hệ (home, device, tariff). Một instance cho phép join bằng SQL, và kWh, VND chỉ được tính ở một chỗ. Đã loại InfluxDB cộng PostgreSQL (join phải làm trong code), và Redis hoặc object storage cho dữ liệu lạnh (chưa cần). Vector của tài liệu pháp luật nằm trong pgvector ở `copilot-db`: `public.tb_chunk.embedding` là `vector(1024)` với index HNSW.

Image pin cứng. Lên PG18 ngày 2026-11-10 để dùng I/O bất đồng bộ cho quét tuần tự, refresh và vacuum. Compose đặt `timescaledb.enable_cagg_reorder_groupby=off` để tránh lỗi timescale/timescaledb#10500 (PG18, một số truy vấn `DISTINCT` hoặc `GROUP BY` cộng `ORDER BY` trên continuous aggregate).

## Quan hệ giữa các bảng

`tb_home` là trung tâm của `db`: mọi bảng có `home_id` trong database này đều `ON DELETE CASCADE` về đây, trừ `tb_meter` (không cascade) và `tb_ingest_batch` (`SET NULL`). Sơ đồ chỉ vẽ các bảng chính. Hai hypertable `tb_reading` và `tb_device_estimate` không có khóa ngoại, chúng trỏ mềm tới `tb_series` qua `series_id`.

![Mọi bảng nhà đều trỏ về tb_home: thành viên, lời mời, công tơ và thiết bị; mỗi người dùng chỉ có một dòng thành viên](../diagrams/db-er-home-devices.svg)

*Hình 1. Nhà, thành viên, lời mời, công tơ và thiết bị; `tb_meter` không cascade. `tb_users`, `tb_home_member`, `tb_home_invite` ở `account-db`: đường đứt, không có khóa ngoại tới `tb_home`.*

![tb_series nhận công tơ, nhà và thiết bị, còn hai hypertable chỉ trỏ mềm tới series qua series_id](../diagrams/db-er-measurements.svg)

*Hình 2. Series và hai hypertable số đo; đường đứt là liên kết mềm, không có khóa ngoại.*

![Nhà có hóa đơn; mỗi hóa đơn tính theo một version biểu giá có nhiều bậc và có các mục chi phí thiết bị](../diagrams/db-er-billing.svg)

*Hình 3. Hóa đơn, biểu giá và mục chi phí thiết bị.*

![Nhà có cảnh báo, người dùng đánh giá cảnh báo; mỗi người dùng trong nhà có hội thoại Wappi ở copilot-db gồm tin nhắn và lệnh gọi công cụ](../diagrams/db-er-alerts-wappi.svg)

*Hình 4. Cảnh báo, đánh giá cảnh báo và hội thoại Wappi; đường đứt nối sang database khác, không có khóa ngoại.*

Các khóa ngoại khác (đọc từ `pg_constraint`):

- `tb_device.merged_into_id` tự trỏ vào `tb_device` khi gộp thiết bị.
- `tb_home.tariff_plan_code` trỏ `tb_tariff_plan.code`, `SET NULL`.
- `tb_series.device_id`, `tb_series.home_id` cascade. `tb_series.meter_id` là `SET NULL`, nên thay meter không mất series.
- Không có ràng buộc chặn chéo home: `tb_series.device_id`, `tb_bill_item.device_id` và `tb_suggestion.alert_id` có thể trỏ sang id của home khác. Chỉ lộ số ID, view không trả dòng nào.

## Các bảng theo nhóm

Revision `b7e3c1a84d20` của `account` tạo `tb_account_codes` để lưu mã xác minh và token step-up đã băm, cùng `tb_account_audit` để ghi thao tác bảo mật. Revision `7f4c2a8e9b10` của `notification` tạo `tb_device_token` và thêm nội dung hiển thị, đích điều hướng và `read_at` vào `tb_notification`; revision `5a9d3e1c7b42` thêm `conversation_id` và đích `wappi`. Revision `4c1e8a7d2b95` của `copilot` tạo `ai.ai_action` và chuyển các phần tử `reply.actions[]` cũ sang bảng mới.

Tên bảng của account (`tb_users`, `tb_consent`, thành viên, lời mời) và của copilot (`ai.ai_*`, `tb_document`, `tb_chunk`) nay sống ở database riêng. Cột ID dùng `uuid`, mặc định `uuidv7()` (ID lộ thời điểm tạo nên không phải bí mật). `tb_scope_token.token` cố ý là `gen_random_uuid()` (v4) vì là bearer token. Tiền là `numeric`, công suất `real` (W), năng lượng suy ra `double precision`, thời gian là `timestamptz` UTC, ngày cắt theo `Asia/Ho_Chi_Minh`.

| Nhóm | Bảng | Ghi chú |
|---|---|---|
| Người dùng | `tb_outbound_log` | `tb_outbound_log` ghi mỗi lần gửi dữ liệu ra ngoài, không ghi nội dung. Tài khoản, đồng ý và thành viên (`tb_users`, `tb_consent`, `tb_account_codes`, `tb_account_audit`, `tb_home_member`, `tb_home_invite`) ở account-db; `tb_consent` chỉ ghi thêm trong mã (`services/account/account_service/services/consent.py` chỉ INSERT); vai CSDL `account_app` vẫn có thể sửa. `notification` lưu thông báo email, FCM và Telegram trong notification-db (`tb_preference`, `tb_notification`, `tb_device_token`, `tb_outbound_log` riêng). Các bảng cũ của account, copilot và notification đã bị xóa khỏi energy (revision `a8d3f6b1c4e7` và `c5e9a2d7f1b8`, 2026-12-09); xóa tài khoản gọi từng service xóa hàng của người đó |
| Nhà | `tb_home`, `tb_meter`, `tb_device`, `tb_device_alert_rule`, `cat_province`, `cat_device_type`, `cat_metric` | Một tài khoản một nhà (`UNIQUE (user_id)` ở account-db). Mã ghép cặp meter chỉ lưu hash. `tb_home.timezone` có CHECK bằng `Asia/Ho_Chi_Minh` |
| Số đo | `tb_series`, `tb_reading`, `tb_device_estimate`, `tb_inference_run`, `tb_nilm_model`, `tb_weather_hourly`, `tb_home_weather_hourly` | `tb_series.kind` là `main` (công tơ tổng), `plug` (ổ cắm đo riêng) hoặc `device` (kết quả NILM). `tb_reading.quality` là bit cờ, bit 1 là lỗi nguồn và bị loại khỏi aggregate |
| Hóa đơn | `tb_tariff_plan`, `tb_tariff_version`, `tb_tariff_tier`, `tb_bill`, `tb_bill_item` | Home trỏ vào mã plan. EVN đổi giá thì thêm một version có ngày hiệu lực |
| Phân tích | `tb_device_cycle`, `tb_alert`, `tb_alert_feedback`, `tb_watch`, `tb_savings_plan`, `tb_forecast_snapshot`, `tb_cohort_stat`, `tb_expect_hourly`, `tb_expect_model` | `tb_cohort_stat` có CHECK `n_homes >= 10`. `tb_watch` là nhắc theo ngưỡng. `tb_savings_plan` là kế hoạch tiết kiệm |
| Wappi | `tb_scope_token`, `tb_suggestion`, `tb_suggestion_feedback`, `tb_savings_measure` | `tb_suggestion*` không còn được ghi từ 2026-11-24: kế hoạch của Wappi mở trang Kế hoạch (`tb_savings_plan`). Hội thoại (`ai.ai_*`) và kho văn bản (`tb_document`, `tb_chunk`) ở copilot-db; `ai_action` giữ từng thẻ hành động của Wappi (trạng thái, nội dung `Action`), `ai_tool_call` lưu SQL và đơn vị của từng con số, `ai_speech` là cache âm thanh giọng nói OpenRouter trong 30 ngày |
| Vận hành | `tb_ingest_batch`, `tb_ingest_checkpoint`, `tb_demo_scenario`, `etl.tb_watermark` | `etl.tb_watermark` lưu tiến độ nạp seed REFIT từng đoạn |
| Data mart AI | `ai.dim_home`, `ai.dim_device`, `ai.dim_tariff_plan`, `ai.metric_definition`; view `ai.fact_reading_1m`, `ai.fact_estimate_1m`, `ai.fact_energy` | Dimension đồng bộ từ `public` qua hàm `ai.sync_dim_*` |
| View | `public.series_daily_coverage`, `public.stale_series`; 12 view `copilot_ro.*` | `stale_series` dựa vào checkpoint nên series chưa từng báo dữ liệu không xuất hiện |

## Đường ghi và đường đọc

![Số đo vào bảng gốc qua hàm nạp, xếp tầng aggregate 1m, 1h, 1d; màn hình đọc aggregate, chỉ điểm mới nhất và luồng SSE đọc thẳng bảng gốc](../diagrams/db-write-read-path.svg)

*Hình 5. Đường ghi và đường đọc số đo.*

**Ghi.** Mọi nguồn số đo đi qua `ingest_readings`: tra `series_id` từ (meter, kênh), COPY các dòng hợp lệ vào bảng TEMP staging, rồi `INSERT ... ON CONFLICT (series_id, ts) DO NOTHING` và cập nhật `tb_ingest_checkpoint`. Mỗi lần gọi ghi một dòng `tb_ingest_batch` với `rows_in = rows_new + rows_dup + rows_bad`, nên nạp lại cùng file không đổi dữ liệu. Caller chia input 50k đến 500k dòng mỗi lần gọi. Kết quả NILM đi qua `ingest_estimates` (upsert, lần chạy mới nhất thắng). Seed REFIT nạp ở revision `b2183c4aca1c`, ghi thẳng vào `tb_reading` và bỏ qua khi `SEED_REFIT=0` (mặc định trong compose). Chưa có endpoint cho meter thật gửi số đo.

**Aggregate.** Xếp tầng 1m, 1h, 1d. Mỗi tầng có `avg_w, min_w, max_w, last_w, n, energy_wh`, tầng 1h và 1d thêm `covered_minutes`. Ở tầng 1m, phút có ít nhất một mẫu tốt tính `avg_w × 60 / 3600` Wh. Tầng trên cộng `energy_wh` của bucket con, phút thiếu tính 0 Wh và không bao giờ được lấp. Bucket ngày cắt ở 17:00 UTC. Real-time aggregation bật.

**Đọc.** Màn hình đọc aggregate, không quét raw. Có hai ngoại lệ trong `meter.py`: điểm mới nhất và luồng SSE `GET /energy/stream` đọc `tb_reading` (poll 3 giây, keep-alive mỗi 15 giây, mỗi kết nối tối đa 10 phút). `meter_series` chọn bước nhỏ nhất trong `1m, 5m, 15m, 30m, 1h, 3h, 6h, 1d` sao cho chuỗi không vượt `max_points`. Màn hình thiết bị và `tb_bill_item` chỉ đọc series `kind = 'device'`, nên nhà chỉ có series `plug` thấy danh sách thiết bị rỗng.

**NILM và tổng kWh.** `reading_1m` chỉ tính mẫu tốt (`quality & 1 = 0`), `device_estimate_1m` không lọc, nên tổng kWh thiết bị có thể lớn hơn kWh công tơ. `compute_bill` chuẩn hóa và không tạo mục `other` khi đó.

## Hóa đơn

`compute_bill` tính lại `tb_bill` idempotent theo `(home, period_start)` từ `reading_1d` và `billing_cycle_day` (1 đến 28). Coverage dưới 0.95 cho trạng thái `partial`. Chi phí thiết bị bằng tỉ lệ kWh nhân tiền trước VAT.

| Version | Hiệu lực | Số bậc | VAT |
|---|---|---|---|
| Quyết định 1279/QĐ-BCT | 2025-05-10 | 6 | 8% |
| Quyết định 2892/QĐ-BCT | 2026-11-01 | 5 | 8% |
| Quyết định 2892/QĐ-BCT, giá giữ nguyên | 2027-01-01 | 5 | 10% |

Nguồn: `select valid_from, vat_rate, count(tier_no) from tb_tariff_version join tb_tariff_tier`. Căn cứ pháp lý và việc xác nhận VAT nằm ở [basis.md](../../eval/legal/basis.md). Một kỳ vắt qua ngày đổi giá được chia theo ngày: đoạn N ngày trên tổng T ngày lấy kWh nhân N/T và bậc rộng N/T (`bill.py` `_parts`, `_scaled`), mỗi đoạn dùng VAT riêng, và `tariff_straddle` đánh dấu kỳ đó. Chưa có ràng buộc chống chồng lấn ngày hiệu lực giữa các version.

## Quy tắc vận hành

**Hypertable.** Hypertable là nơi ghi, aggregate là nơi đọc. Khóa chính phải chứa cột thời gian: `(series_id, ts)`, và `(device_id, start_ts)` cho `tb_device_cycle`. Hypertable chỉ mang `series_id`, không lặp home hay device. Không có index phụ nếu chưa đo thấy cần. Nén theo `segmentby series_id` sau 2 ngày, `ON CONFLICT` vẫn chạy trên chunk đã nén. Aggregate 1m nén sau 14 ngày, con số này phải lớn hơn `start_offset` 7 ngày của refresh 1m.

**Refresh.** 1m mỗi phút (cửa sổ 7 ngày), 1h mỗi giờ (30 ngày), 1d mỗi giờ (60 ngày). Aggregate tạo `WITH NO DATA`. `refresh_continuous_aggregate` không chạy trong transaction hay hàm, nên migration dùng `autocommit_block()` và backfill là hàm Python `backfill_aggregates` (kết nối AUTOCOMMIT).

**Retention.** Retention của hypertable luôn là `drop_chunks` qua policy, không `DELETE` từng dòng.

| Dữ liệu | Policy sau migration (đo trên database dev) | Sau `apply_retention --apply` |
|---|---|---|
| `tb_reading`, `tb_device_estimate` | 400 ngày | 30 ngày |
| `reading_1m`, `device_estimate_1m` | 400 ngày | 90 ngày |
| `reading_1h`, `device_estimate_1h` | không có | 400 ngày |
| `reading_1d`, `device_estimate_1d` | không có | 800 ngày |
| `tb_device_cycle` | không có | 90 ngày |

`scripts/apply_retention.py` là script, không phải migration, vì không thể lấy lại dữ liệu đã drop. Chạy không cờ là dry run. `--apply` áp bậc, `--revert` trả policy về như cũ nhưng không trả dòng đã drop. Ngày 2026-12-02 database dev vẫn ở 400 ngày. Doc cũ ghi database dùng chung đã áp bậc ngày 2026-11-28: chưa kiểm lại.

Việc dọn bảng thường của insight worker (`services/core/app/modules/insight/services/jobs.py`) có hai job:

| Job | Điều kiện | Việc |
|---|---|---|
| `cleanup` | chỉ khi `RETENTION_TIERS=true` (mặc định `false` trong compose) | Xóa `tb_expect_hourly` và `tb_alert` quá 400 ngày, `tb_inference_run` và `tb_ingest_batch` quá 90 ngày (giữ lượt chạy tốt mới nhất của mỗi nhà) |
| `upkeep` | luôn chạy | Xóa `tb_scope_token` hết hạn, `tb_watch` đã kết thúc lâu, nhật ký gửi ra ngoài quá 90 ngày |

Copilot tự dọn âm thanh cũ, nhật ký gửi ra ngoài quá 90 ngày và, khi `RETENTION_TIERS=true`, `ai_tool_call` quá 30 ngày (`services/copilot/copilot_service/services/upkeep.py`).

Hóa đơn giữ tối đa 25 kỳ (`MAX_CYCLES` ở `billing/services/history.py`).

**Nạp lịch sử cũ.** `alembic upgrade head` bật cả 14 policy. Trước khi nạp dữ liệu cũ hơn hạn đang áp, chạy `python -m scripts.apply_retention --revert` rồi `SELECT public.set_policies(false)` (hàm này không gỡ policy của `_1h`, `_1d` và `tb_device_cycle`). Nạp xong, backfill rồi `set_policies(true)`. CLI nạp REFIT từ chối chạy (mã thoát 2) khi policy sẽ đụng dữ liệu; `--shift-days` dời ngày, `--allow-active-policies` ép chạy.

**Backfill.** Không backfill cửa sổ cũ hơn retention của raw: refresh trên vùng raw đã drop xóa bucket 1h và 1d đang có. `backfill_aggregates` có guard theo từng series và ngày: ngày nào số dòng đã materialize (`n`) lớn hơn số raw còn lại thì bỏ qua và trả `SkippedWindow`. Giới hạn: dòng trễ cùng series có thể che phần đã mất, nên qua guard chưa chứng minh raw còn nguyên. Backfill lịch sử dài nên chạy từ mới về cũ.

**Migration.** Viết tay, mỗi thay đổi một revision. DDL TimescaleDB đặt trong `op.execute`. Database phải dựng lại được từ volume rỗng. File trong `alembic/versions/**` không được format lại.

## Quyền và cô lập Wappi

| Role | Quyền (theo migration và [privacy.md](../../eval/legal/privacy.md)) |
|---|---|
| Login owner (`POSTGRES_USER`) | Chạy migration, sở hữu các view `copilot_ro` |
| `wattprint_app` | DML trên bảng API; quyền cấp ở revision `4d7b1e9a3c52` và các revision `ai`. Revision `cf93b7d8a102` chỉ tạo role |
| `wattprint_ingest` | Đọc `tb_meter`, `tb_series`, `tb_nilm_model`; ghi `tb_reading`, `tb_device_estimate` và bảng ingest |
| `wattprint_copilot_ro` | `SELECT` trên view `copilot_ro` và whitelist `public`; `statement_timeout` 5 giây |
| `wattprint_ai_user` (thuộc `wattprint_ai`) | Chỉ `SELECT` `ai.dim_tariff_plan`, `ai.metric_definition` (thu hẹp ở `7ed04a4f7308`) |

Bốn database riêng (account, copilot, notification, text2sql) có hai role mỗi nơi: chủ sở hữu chạy migration, `*_app` chỉ đọc ghi dòng; xem [deploy.md](../deploy.md), mục Quyền trong database.

Cả năm role có trong database dev (`pg_roles`). Chưa kiểm từng quyền trong lần viết này: `services/core/tests/db/test_roles.py` kiểm chúng.

Wappi không đọc bảng. Câu hỏi dữ liệu tự do đi sang [text2sql](../../../services/text2sql/docs/read-copy.md) kèm claim ký; text2sql trả lời từ bản đọc riêng, không đọc database này. `tb_scope_token` ở đây (uuid ngẫu nhiên, hết hạn sau 5 phút, kèm mức chi tiết `detail`) chỉ còn dùng cho SQL của theo dõi tùy chỉnh trên `copilot_ro.*` (12 view, `security_barrier`). `copilot_ro.current_home()` phân giải token từ `app.copilot_token`: token thiếu, sai định dạng, không tồn tại hoặc hết hạn cho NULL, nên mọi view trả 0 dòng. `copilot_ro.current_detail()` chỉ cho view theo giờ khi mức là `hourly`. Luồng đầy đủ ở [architecture/README.md](../architecture/README.md#sơ-đồ).

Giới hạn còn lại: role có thể tự đổi session setting của nó. Mọi session Wappi dùng chung một role, nên SQL tự do có thể đọc `pg_stat_activity`. `PUBLIC` còn `TEMP` và `EXECUTE` trên `public.set_policies` và `public.immutable_unaccent`. Role đọc được metadata nội bộ của TimescaleDB.

## Kết quả đo

Đo bằng REFIT house 1 đến 3 qua đúng đường ingest, 196,881,280 reading và 177,193,152 dòng `device_estimate` giả lập (harness copy kênh `Appliance1-9`), khoảng 5.1 home-year. Máy audit chạy PostgreSQL 17.11 và TimescaleDB 2.31.0, chưa đo lại trên PG18. Chi tiết ở [audit.md](audit.md); số dưới đây chép từ doc cũ, chưa chạy lại.

| Tiêu chí | Kết quả |
|---|---|
| Idempotency | Nạp lại 1,000,000 reading: 0 mới, 1,000,000 trùng, checksum `reading_1d` không đổi. Đạt |
| Đúng năng lượng, 1% mỗi home-day | Không đạt: 19/512, 16/432, 30/415 ngày vượt 1% (max 4.4%, p95 0.80 đến 1.22%). `test_energy_gate_one_percent` là xfail mang số đo. Chủ spec chưa chọn giữa giữ gate 1% và phát biểu theo p95 |
| Độ trễ đọc p95 | 2.5 đến 52.3 ms tùy truy vấn, mục tiêu 100 ms và 20 ms cho `latest_power`. Đạt |
| Tốc độ nạp | 49,583 reading/s một luồng, 81,141 reading/s hai luồng (bulk, policy tắt) |
| Nén | 17x cho raw (18.8 GB còn 1.1 GB); 0.88 GB mỗi home-year chưa nén |
| Dựng từ database rỗng | Đạt: `alembic upgrade head` rồi nạp 100,000 reading, không bước tay |

## Việc còn mở

| Việc | Ghi chú |
|---|---|
| Đọc series `plug` cho thiết bị và hóa đơn | Hiện chỉ đọc `kind = 'device'`; cần quyết định đọc cả `plug` hay dựng series `device` từ `plug` |
| Ingest dùng bảng TEMP | Phụ thuộc quyền `TEMP` của `PUBLIC`. `REVOKE TEMPORARY ... FROM PUBLIC` làm ingest hỏng nếu `wattprint_ingest` chưa có `TEMP` riêng |
| Mật khẩu role trong migration nền | Đặt bằng literal trong `ALTER ROLE`, lộ trong log khi `log_statement = ddl|all` |
| Ingest đồng thời | Chưa đo batch nhỏ từ nhiều meter cùng nén và refresh |
| Refresh 1d khi backfill toàn bộ | 1,478 đến 1,621 s so với khoảng 21 s cho 1h. Nguyên nhân suy ra từ thời gian đo, chưa chứng minh |
| Nhà REFIT 4 đến 20 | Chưa nạp |
| `alembic check` | Tên index trong model và migration lệch nhau, doc cũ cho là không dùng được. Chưa chạy lại |
| `device_breakdown` | Vẫn trả thiết bị đã xóa hoặc gộp, lọc ở tầng API |
| Migration nén aggregate | Dùng tên option `timescaledb.compress*` cũ, xem lại khi nâng image |
| Dọn migration | TimescaleDB bật ba lần (bootstrap, `a1c3f5b7d9e2`, foundation). Sửa grants bằng revision mới trong `services/core/alembic/versions/updates/`, không sửa lịch sử |
