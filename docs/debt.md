# Debt

Shortcuts and deferred findings. Each entry: what, why it was left, when to pay it.
Chuyển từ `wattprint-nextjs/docs/debt.md` ngày 2026-12-03; đường dẫn `wattprint-backend ...` là tên cũ của repo này.

## Open

### Server sau lần deploy overlay (2026-12-09)

- Proxy TLS ngoài máy (hạ tầng `ript.vn`) chuyền nguyên `X-Forwarded-For` của client: Keycloak ghi `ipAddress` do client tự đặt, nên khóa brute force theo IP và log sự kiện bị giả được. Envoy không bị (`XFF_TRUSTED_HOPS=1` đếm từ phải). Chấp nhận (2026-12-09): nhóm không quản lý domain `ript.vn` nên không sửa được proxy. Trả khi có quyền với proxy đó hoặc chuyển sang proxy tự quản: `proxy_set_header X-Forwarded-For $remote_addr`.
- Thư vẫn vào mailpit (`COMPOSE_PROFILES` có `dev-mail`): đăng ký và quên mật khẩu không gửi thư thật. Trả khi có tài khoản SMTP: đặt `SMTP_*`, bỏ `dev-mail`.

### text2sql nhập vào repo (2026-12-04)

- Copilot gọi text2sql bằng httpx stream, không qua `ServiceClient`, nên không có breaker (`shortcut:` trong `copilot_service/services/tools.py`). Trả khi luồng cần breaker: thêm breaker riêng cho lời gọi mở luồng.
- Chỉ một worker kéo bản đọc (`shortcut:` trong `analytics_sync.py`). Trả khi chạy hơn một `text2sql-worker`: advisory lock quanh lượt kéo.
- Xóa connection không xóa điểm của nó trong Qdrant. Trả khi connection bị xóa, tạo lại thường xuyên.
- Rủi ro bảo mật đã biết: [services/text2sql/README.md](../services/text2sql/README.md#rủi-ro-bảo-mật-đã-biết).

### Giới hạn SOA còn trong code (2026-12-09)

Mỗi dòng có `shortcut:` trong code; đếm lại bằng `rg "shortcut:" services libs`.

- Sự kiện không đặt cờ `mandatory`: sự kiện không có queue gắn bị broker bỏ im lặng (`libs/wattprint_common/wattprint_common/events.py:80`). Trả khi thêm event type mới mà chưa chắc queue đã gắn.
- `created_at` của outbox là giờ bắt đầu transaction, hai transaction đồng thời có thể commit lệch thứ tự (`events.py:97`). Trả khi consumer cần thứ tự chặt.
- Consumer xử lý từng message một (`events.py:243`). Trả khi một handler chậm.
- Giới hạn tần suất đếm theo process API (`account_service/services/demo.py:46`, `account_settings.py`, `members.py:33`, `copilot_service/routes/copilot.py:149`): N worker cho phép gấp N lần. Trả khi chạy nhiều worker API.
- `replay_dlq.py:22`: message không có `x-death` rơi về tên queue. Trả khi phát lại DLQ ngoài quorum queue.

### Quyền riêng tư: phần còn hoãn (2026-11-28)

Chi tiết: wattprint-backend `docs/eval/legal/privacy.md` mục "Chưa làm", `docs/eval/legal/privacy/attacks.md` "Còn mở".

- **Người "theo ngày": số hôm nay của từng thiết bị và tiền điện hôm nay vẫn chạy liên tục** (`/energy/devices`,
  `/billing/current`, cảnh báo `bill_*`): đọc ô ngày của `*_1d` nên chưa cắt theo mốc 6 giờ như tổng hôm nay
  (`daily_now`, backend `energy/services/meter.py`). Trả khi cần chặt hơn: đọc phần hôm nay từ `*_1h` tới `daily_now`.

### Backlog backend (cập nhật 2026-11-26)

| # | Việc | Ưu tiên | Khó | Hiện trạng (đã kiểm chứng trong code) |
|---|------|---------|-----|----------------------------------------|
| 13 | RAG: kho tài liệu còn thiếu | P3 | Khó | Toàn văn Thông tư 60/2025 (trang trả phí) và Nghị định 30/2026 (PDF ảnh, cần OCR) mới có phần trích; Nghị định 174/2025 (hướng dẫn VAT, mục 4) chỉ có bản quét, chưa nạp; lịch kiểm tra văn bản mới; đo lại ngưỡng khoảng cách khi kho lớn (xem `docs/eval/wappi/rag.md`) |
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
- Sender gives up on a parent after 5 non-outage errors without a spec; lease (60 s) is safe only with one notification process.
- Event published just before account deletion can recreate a notification row after erase: closed by the M3.3 saga or a user-existence check at send time.
- M3 (backend): `STALE` (15 min) in core `app/common/erase.py` and the 60 s sweeper for ORPHAN/EXPIRING guests are shortcuts (trigger: more than one deletion worker); `scripts/eval_wappi.py`, `wappi_eval.py`, `seed_demo_plans.py` still read members by raw SQL (offline scripts).

## M6 (2026-12-03, docs/work/2026-12-03-soa-m6)
- Export nhỏ và `erased` trả toàn bộ mỗi lượt, không phân trang; `tb_erased_home` không được dọn. Trả khi vài chục nghìn dòng.

## M4 (2026-12-03)
- `ctx.report` progress of long energy tools is dropped (`shortcut:` NDJSON streaming if users miss it); `create_watch` dedupe not checked beyond the idempotency key.
- `copilot_service/idempotency.py` copies core's erase helper (`app/common/erase.py`); `scripts/eval_wappi.py` imports both services (EXEMPT in check_boundaries).

- M7.2: newman is not in CI. The collections need the whole stack plus demo homes, and `seed_demo_homes.py` needs the REFIT CSVs; add a CI job when a small committed seed exists.

## Prod update (2026-12-11)
- `tests/contract/test_account_admin_client_script.py` covers only `--write-env` with no key in `.env`; the empty-key replace branch and "a rerun keeps a stored secret" are untested (the replace branch ran for real on the server on 2026-12-11).
- The post-update smoke check for real-user endpoints has no script: it needs a temporary Keycloak user, and deleting that user takes a step-up token, since password-grant tokens carry no `auth_time` (`docs/work/2026-12-11-prod-update/notes.md`).

## Wappi actions (2026-12-18, docs/work/2026-12-17-wappi-actions)
- Paid 2026-12-18 (Phase 3): `_locked` reads the action by id from `ai.ai_action`.
- `GET /copilot/actions/{action_id}/events` polls `ai.ai_action` once per second per open stream instead of using PostgreSQL `LISTEN/NOTIFY` (`shortcut:` in `services/copilot/copilot_service/services/actions.py:849`). Pay when many clients hold action streams open at once: switch to `NOTIFY` on `ai.ai_action`.
- `services/copilot/copilot_service/services/llm.py` and `documents.py` still use a per-read HTTP timeout rather than a whole-call deadline like `reply.py` (noted in `docs/work/2026-12-17-wappi-actions/review.md` R3; chat has no Envoy total timeout so keep-alive stalls do not trip a 30 s gateway cutoff). Pay when OpenRouter keep-alive stalls hang chat or RAG turns: add a whole-call deadline.
- `_adopt` in `services/copilot/copilot_service/services/actions.py` (~25 lines) keeps adopting pre-`ai_action` `reply.actions[]` rows at confirm time (`docs/work/2026-12-18-wappi-phase3/review.md`). Pay once all environments have run revision `4c1e8a7d2b95` and no pre-table replies remain: delete `_adopt`.
