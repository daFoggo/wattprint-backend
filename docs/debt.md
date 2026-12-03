# Debt

Shortcuts and deferred findings. Each entry: what, why it was left, when to pay it.
Chuyển từ `wattprint-nextjs/docs/debt.md` ngày 2026-12-03; đường dẫn `wattprint-backend ...` là tên cũ của repo này.

## Open

### Tách database (M5, 2026-12-03, docs/work/2026-12-03-soa-m5)

- **Bản cũ của bảng account, copilot còn trong `db`**, và cây alembic core vẫn tạo chúng. Giữ để còn đường lùi (dump trước khi cắt: `backups/wattprint-pre-m5-20261203.dump`, ngoài repo). Trả khi đã chạy ổn một tuần: một revision core xóa chúng; hai test contract đang cho account, copilot đọc DB test của core phải đổi theo.
- **account-db, copilot-db chỉ có một role chủ sở hữu**; service nối bằng role đó, chưa tách quyền migrate và quyền chạy. Trả trước khi triển khai ngoài máy phát triển.
- **Chưa có lịch backup cho account-db, copilot-db.** Trả cùng lúc với backup của `db`.
- **Sơ đồ trong `docs/architecture/README.md` chưa vẽ lại** cho các service và database đã tách. Trả ở M7.4.
- **`split_db.py` giữ từng bảng trong RAM** (`shortcut:` trong script). Trả nếu phải chạy lại trên bảng vài trăm MB.
- **Đề xuất cho `.claude/sdlc.json` (chủ repo quyết):** thêm `services/*/alembic/versions/**` vào `approve` và `riskyPaths`.

### Quyền riêng tư: phần còn hoãn (2026-11-28)

Chi tiết: wattprint-backend `docs/legal/privacy.md` mục "Chưa làm", `docs/legal/privacy/attacks.md` "Còn mở".

- **Người "theo ngày": số hôm nay của từng thiết bị và tiền điện hôm nay vẫn chạy liên tục** (`/energy/devices`,
  `/billing/current`, cảnh báo `bill_*`): đọc ô ngày của `*_1d` nên chưa cắt theo mốc 6 giờ như tổng hôm nay
  (`daily_now`, backend `energy/services/meter.py`). Trả khi cần chặt hơn: đọc phần hôm nay từ `*_1h` tới `daily_now`.

### Backlog backend (cập nhật 2026-11-26)

| # | Việc | Ưu tiên | Khó | Hiện trạng (đã kiểm chứng trong code) |
|---|------|---------|-----|----------------------------------------|
| 13 | ~~RAG trên tài liệu~~ | Xong (bản đầu) | Khó | Công cụ `search_documents` trên 6 tài liệu, 16 đoạn (QĐ 2892, QĐ 1279, VAT 8%, luật dữ liệu cá nhân/AI, tiết kiệm năng lượng gồm NĐ 30/2026, trích Thông tư 60/2025 về nhà thuê); embedding bge-m3 qua OpenRouter, dự phòng AstralX. Nhóm câu pháp lý 2/8 lên 8/8. Còn: toàn văn Thông tư 60/2025 (trang trả phí) và Nghị định 30/2026 (PDF ảnh, cần OCR) mới có phần trích; Nghị định 174/2025 (hướng dẫn VAT, mục 4) chỉ có bản quét, chưa nạp; lịch kiểm tra văn bản mới; đo lại ngưỡng khoảng cách khi kho lớn (xem `wattprint-backend/docs/wappi/rag.md`) |
| 14 | Nhận diện tên, địa chỉ trong PII (NER) | P3 | Khó | Hiện: regex và Luhn, báo trước khi gửi ở trình duyệt, thay bằng nhãn ở backend; không nhận ra tên, địa chỉ (`shortcut:` trong `privacy.py`) |
| 16 | Mô hình dự báo thua ở House 2, khoảng P10-P90 phủ thiếu | P3 | Khó | Người khác đang làm module forecast; xem mục 2026-11-22 |
| 17 | NILM: chỉ 5/18 mô hình thiết bị thắng trung bình; run vỡ vụn; mặt nạ giờ đo | P3 | Khó | Xem các mục 2026-11-23, 2026-11-24 |
| 19 | Nghiên cứu: vì sao Plegma House 1 ra ít tiền, dự báo cuối tháng 11 chỉ ~300K | P3 | Vừa | Đã xem sơ (2026-11-25): bill khớp biểu giá, điện 4,6 kWh/ngày tháng 11 (6,4 / 6,3 / 5,2 các tháng 8-10), nhà ở Athens nên mùa mát ít điều hòa. Chưa làm: so dự báo với số thực khi tháng 11 đóng; lập bảng tháng 8-11 cho cả 4 nhà; kiểm tra mô hình dự báo Plegma với tháng lạnh (debt cũ: phản ứng thời tiết yếu) |

### Chi tiết các mục cũ

- 2026-11-22 (docs/work/2026-11-21-ai-forecast-anomaly, R1 minors and accepted limits; T02 2026-11-23: skipped,
  the forecast module is being worked on by someone else):
  - The usage model still loses its backtest on House 2 (MAPE 14.8 % vs the weekday average's 9.3 %; House 5 now
    wins 5.3 % vs 7.0 %, docs/work/2026-11-24-expect-mean-centre); there the bill forecast falls back to the
    weekday method (`trusted()`). P10–P90 coverage 35–65 % against a 72–88 % target: misses lean upward, a drift
    the frozen 7-day level does not follow (a block bootstrap and the L2 centre did not close it). Pay: a level
    that follows drift, more NILM history.
  - Weak weather response: a −8 °C cold spell raises 3 days' expectation by ~4 % while the simulated heater adds
    ~13 kWh/day; the 7-day level absorbs the season. Pay: with the item above.
  - NILM backfill was cut (House 2 has 170 older days, House 5 none); `presence` is left out where unknown.
  - `refresh_home` ~1.7 s per modelled home per hour, run serially in the insight worker: measure before more
    than a few hundred homes have a model.
- 2026-11-23 (docs/work/2026-11-23-device-ai, change 1):
  - Only 5 of 18 device models beat the weekday-hour mean (D1 runs for those); human-driven devices (dishwasher,
    kettle) lose. Pay: with a better device model (run-count features) in change 2.
  - A run ending between the last analysed time before midnight and midnight is never judged (missed, never wrong);
    during NILM catch-up a whole day can be skipped. Pay: keep a "judged up to" mark per home.
- 2026-11-24 (docs/work/2026-11-24-savings-plan; change 2 moved plans to the backend, frozen hourly):
  - The expected-usage model still under-predicts by 0.8–1.9 kWh/day out of sample (was 2.9–3.7 before the L2
    centre, docs/work/2026-11-24-expect-mean-centre): the drift above. Plans add that mean back
    (`tb_savings_plan.bias`). Pay: with the coverage item above.
- 2026-11-24 (docs/work/2026-11-23-device-ai, change 2, R1 Minors):
  - The weekday fallback's 4-week history keeps demo-event hours (`echo_run`), which training and the holdout drop.
  - `/billing/devices/forecast` is cached per home and hour in each API process (`_CACHE`, shortcut); move it to the
    insight worker's hourly job when there are more than a few dozen homes.
- 2026-11-24 (change 3, explanation, R1 Minors):
  - The usual sums a day's known hours (days with 22+) and keeps demo-event hours; the model's past covers all 24 hours
    of all 28 days, so NILM gaps and scenario windows land in "other". Pay: mask both alike (`excluded_hours`).
  - "Days off" before can be fractional (one holiday in 28 days: 2,25 a week).
  - The sun line's direction comes from radiation alone, while its share also holds cloud cover and day length.
  - The model's past factor shares and level average all 28 days while `model_past` and the usual count measured
    days only: a NILM gap in a cold week moves the temperature share's past and the trend absorbs it. Last week's
    temperature averages all 7 days though the level averages its full-coverage days. Pay: one mask of measured days.
  - The trend line's weather gate (`TEMP_RESPONSE_R`) checks the shape of a device's temperature shares, not their size:
    a device with a tiny but temperature-shaped share can still read "last week was also warmer" (a fact, no cause
    claimed). Pay: also require the implied kWh to reach 5 % of the usual. (R2 Minor)
  - NILM's runs are fragmented and noisy (REFIT dishwashers: ~260 "runs" in 4 weeks, 0.1 kWh each). Advice joins
    pieces within 60 min and ignores joined runs under 300 Wh (`PROGRAM_MIN_WH`, shortcut); change 1's D2 long run
    and D3 odd hour still judge the raw pieces. Pay: join runs into programs once, in `refresh_cycles`.


### NILM datasets and demo homes (2026-11-24)
- `shortcut:` ENERTALK `EXCESS_W = 100` is one fixed margin for the Issues flag (`scripts/enertalk_to_refit.py`); upgrade when a per-device meter error is known.
- `shortcut:` `FP_GAIN`, `W_MAX`, `EXCL_GAIN` in `dataset/research_v4/onoff_v4.py` are untuned; the variants gave no gain, so tune only if that line of work resumes.
- `shortcut:` Plegma's summer-time repeated hour keeps two rows per local time, once a year (`scripts/plegma_to_refit.py`).
- The expected-usage model has little history for the two new homes (120 and 30 days: only a short recording exists
  at the right season): its forecasts there stay weak until the recording has looped. Pay: a longer house, or accept.

## SOA migration debt (wattprint-fastapi, M2, 2026-12-02)
- Container and worker diagrams (`architecture-containers.svg`, `architecture-workers.svg`) still show insight sending mail and no Envoy/RabbitMQ/notification: redraw at M5 when containers are final.
- `/health` for insight, nilm and replay workers: M5.4.
- First green GitHub CI run of the `test` job not yet confirmed (`gh run list`).
- `/internal/authz` runs two queries (consents, demo flag) that no service reads: drop at M4 if still unread (`shortcut:` in code).
- `tb_outbox` rows are never pruned; `consume` handles one message at a time (fine at demo load; revisit with prefetch > 1).
- Notification revision downgrade/upgrade round trip (`-m migrations`) not run.
- OpenAPI JSON and `docs/course` still list moved routes: M7.
- Sender gives up on a parent after 5 non-outage errors without a spec; lease (60 s) is safe only with one notification process.
- Event published just before account deletion can recreate a notification row after erase: closed by the M3.3 saga or a user-existence check at send time.
- `X-Missing-Services` is not in CORS `expose_headers`; browsers cannot read it cross-origin.
- Retention test flake (passes alone, unexplained).
- Tables `tb_user_preference`, `tb_notification_log` in the main DB are dropped at M5.4.
- `DELETE /users/me` can now answer 202 `{saga_id}` (saga not finished in 8 s); the web (`features/auth/server.ts`) still waits for 204 only.
- M3 (backend): `STALE` (15 min) in core `app/common/erase.py` and the 60 s sweeper for ORPHAN/EXPIRING guests are shortcuts; no concurrency test for the join-vs-delete advisory lock; `scripts/eval_wappi.py`, `wappi_eval.py`, `seed_demo_plans.py` read members by raw SQL until M5.

## M6 (2026-12-03, docs/work/2026-12-03-soa-m6)
- Một khóa `TEXT2SQL_SERVICE_KEY` vừa xác thực API text2sql, vừa ký claim cho mọi nhà, vừa mở export: container copilot đọc được export của mọi nhà. Tách khóa export khỏi khóa ký trước khi triển khai ngoài máy phát triển.
- Export nhỏ và `erased` trả toàn bộ mỗi lượt, không phân trang; `tb_erased_home` không được dọn. Trả khi vài chục nghìn dòng.

## M4 (2026-12-03)
- `ctx.report` progress of long energy tools is dropped (`shortcut:` NDJSON streaming if users miss it); `create_watch` dedupe not checked beyond the idempotency key.
- `copilot_service/idempotency.py` copies core's erase helper until M5; `scripts/eval_wappi.py` imports both services (EXEMPT in check_boundaries).

- M7.2: newman is not in CI. The collections need the whole stack plus demo homes, and `seed_demo_homes.py` needs the REFIT CSVs; add a CI job when a small committed seed exists.
- M7: Envoy's own 401/429/503 bodies are `{code, message}`, the services answer `{detail, code}`; align `envoy/envoy.yaml` `local_reply_config`.
- M7: report chapters 00-06 and 99, the slides and the DOCX/PDF still describe the single-app system; rewrite them before building.
- M7: the account and notification images do not mount the source; rebuild them after changing their code (an old image ran without the `notification.guest` consumer).
