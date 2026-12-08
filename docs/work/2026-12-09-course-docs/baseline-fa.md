# Baseline backend (FA), 2026-12-09

Máy Windows, stack `btl-wattprint` đang chạy (không down/rebuild). Mỗi mục: lệnh, đầu ra thật, thời gian. Lệnh tái lập nằm trong `evidence.md`. Commit gốc: `git rev-parse --short HEAD` lúc đo; cây làm việc còn `fault_m7.sh` đã sửa (xem mục 4).

## 1. Verify (`.claude/sdlc.json`)

| Lệnh | Đầu ra | Thời gian |
|---|---|---|
| `uv run ruff check services libs tests` | `All checks passed!` | 0,1 s |
| `uv run ruff format --check services libs tests` | `776 files already formatted` | 0,1 s |
| `uv run python services/core/scripts/check_boundaries.py` | `module boundaries ok` | 0,4 s |
| `uv run python services/core/scripts/check_ownership.py` | `{"fk": 0, "sql": 0, "import": 0} baseline {"fk": 0, "sql": 0, "import": 0}` rồi `ownership ok` | 0,2 s |

Thời gian ngắn vì `uv`/ruff chạy có cache. Mã thoát cả bốn lệnh là 0.

## 2. Số test (không chạy full suite)

```
docker compose exec -T api pytest --collect-only -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py | tail -3
tests/contract/test_widget_schema.py::test_widget_schemas_match

1327/1353 tests collected (26 deselected) in 10.58s
```

Cả lệnh mất 41,5 s (khởi động pytest trong container). 1327 test thu thập, 26 bị loại theo marker mặc định. AGENTS.md ghi `1281 passed, 4 skipped, 26 deselected` ngày 2026-12-04; Số 1327 chưa đối chiếu với kết quả chạy thật (không chạy full suite theo brief).

## 3. Predict LightGBM

Script tạm (không commit): `bench_predict.py` trong scratchpad, chạy bằng `docker compose exec -T api python -` (stdin). Cách làm: dựng `Bundle` bằng `active_bundle` và khung đặc trưng bằng `feature_frame` / `device_frame` đúng như các đường gọi gốc, rồi bọc `time.perf_counter` quanh `predict(b, x)` (chỉ đo `predict`, không đo truy vấn DB). 20 lần mỗi dòng, lần đầu không bỏ (không khởi động nóng riêng; p95 là phần tử thứ 19/20). Container `api` có 16 lõi, lightgbm 4.7.0.

Nhà đo: `01a24025-2a20-7cea-b335-3f1662c193de` ("Plegma House 1", nhà đầu tiên có mô hình cấp nhà; DB có 3 mô hình cấp nhà, 19 mô hình đang chạy). Không xác nhận nhà này là "nhà demo" 2 của script lỗi; số liệu theo kích cỡ khung nên áp cho nhà khác cùng cỡ.

| Đường gọi | Số hàng | p50 | p95 | max |
|---|---|---|---|---|
| `refresh.py:154` `refresh_home`: 70 ngày quá khứ + 35 ngày tới | 2526 | 546,7 ms | 664,0 ms | 745,6 ms |
| `plans.py:281` `measure_days`: 7 ngày (đo bằng cắt 168 hàng cuối của khung trên) | 168 | 53,8 ms | 87,5 ms | 89,9 ms |
| (tham khảo) 1 ngày | 24 | 14,5 ms | 52,5 ms | 52,7 ms |
| `device.py:239` `device_band` / `plans.py:304` `measure_devices`: mô hình thiết bị `01a24025`, 7 ngày | 168 | 51,2 ms | 78,7 ms | 84,5 ms |
| `device.py:417` `device_outlook` (`per_feature=True`, đã `to_thread`), 7 ngày | 168 | 79,0 ms | 224,9 ms | 266,6 ms |

Không đo được: `device.py:76` (`holdout`, chạy trong `train_device` qua `asyncio.to_thread`, cần `fit_bundle` đầu vào; không đo riêng). Hai thiết bị khác của nhà bị `trusted_device` loại nên bỏ qua, chỉ đo một thiết bị. Hàng 168 của `measure_days` là khung cắt, không phải `pinned_frame` thật (khác ở cột `base_7d` có thể, nhưng cùng số hàng/cột nên thời gian tương đương).

Kết luận cho BE-2.7: p50 > 50 ms ở mọi đường (547 ms cho refresh cả cửa sổ) nên điều kiện "nếu > 50 ms thì `asyncio.to_thread`" thành lập cho `refresh.py:154`, `plans.py:281`, `plans.py:304`, `device.py:239`; `device.py:417` đã có `to_thread`.

## 4. Lỗi SOA "trước"

`docs/course/soa/api/fault_m7.sh` đã sửa tên container (`down "btl-wattprint-$1"`, dòng 90, sửa sẵn trong cây làm việc trước khi đo). Kịch bản `text2sql` không có trong script (chỉ `account|copilotdb|db|rabbitmq|notification|smtp|energy|keycloak`) nên thêm một nhánh tối thiểu: `energy | text2sql` dùng chung code, `TARGET` là `btl-wattprint-api` hoặc `btl-wattprint-text2sql`; `during` của `ask` bắt cả lỗi (`2>&1 | tail -1`). Sau mỗi lần chạy, `docker ps` cho thấy container đã lên lại `(healthy)` (api 31 s, text2sql 30 s sau khi bật).

### 4.1 `bash fault_m7.sh energy` (tắt `btl-wattprint-api`), 110 s, mã thoát 0

```
before: 200 21.5s {"status":"answered","answer":"Ngôi nhà hiện có **0 thiết bị** chưa bị gộp hoặc xóa.","clarification_question":null,"clarification_options":[],"resume_id":null,"resume_expires_at":null,"history_answer":null}
-- stop btl-wattprint-api at 22:09:49
during: 200 18.6s {"status":"answered","answer":"Tôi hiểu là các thiết bị chưa bị gộp hoặc xóa; hiện nhà này có **0 thiết bị**.","clarification_question":null,"clarification_options":[],"resume_id":null,"resume_expires_at":null,"history_answer":null}
## during
| GET /health (public) | 503x10 | 0.002 / 0.003 / 0.005 |
| GET /homes/provinces (public) | 503x10 | 0.002 / 0.003 / 0.010 |
| GET /energy/overview | 503x10 | 0.008 / 0.015 / 0.078 |
| GET /users/me | 200x10 | 0.011 / 0.013 / 0.038 |
| GET /notifications | 200x10 | 0.012 / 0.016 / 0.104 |
| GET /copilot/conversations | 503x2 200x8 | 0.017 / 0.063 / 2.072 |
-- start btl-wattprint-api at 22:10:44
-- btl-wattprint-api ready at 22:10:56
after:  200 16.0s {"status":"answered","answer":"Ngôi nhà này hiện có **0 thiết bị** chưa bị xóa hoặc gộp.","clarification_question":null,"clarification_options":[],"resume_id":null,"resume_expires_at":null,"history_answer":null}
```

Ghi chú: `ask` là truy vấn copilot→text2sql (không qua api) nên vẫn 200 khi api tắt; các route qua gateway: `/health`, `/homes/provinces`, `/energy/overview` trả 503 trong 2-78 ms (fail-fast); `/users/me`, `/notifications` do account/notification phục vụ nên 200; `/copilot/conversations` 2 trên 10 lần 503, max 2,07 s. Script chỉ in khối `before`/`after` của `routes` cho các kịch bản `stack_fault`, nên bảng trước/sau không có ở kịch bản này.

### 4.2 `bash fault_m7.sh text2sql` (tắt `btl-wattprint-text2sql`), 80 s, mã thoát 0

```
before: 200 13.9s {"status":"answered","answer":"Ngôi nhà hiện có **0 thiết bị** chưa bị gộp hoặc xóa.","clarification_question":null,"clarification_options":[],"resume_id":null,"resume_expires_at":null,"history_answer":null}
-- stop btl-wattprint-text2sql at 22:11:46
during: httpx.ConnectError: [Errno -5] No address associated with hostname
## during
| GET /health (public) | 200x10 | 0.004 / 0.005 / 0.007 |
| GET /homes/provinces (public) | 200x10 | 0.005 / 0.006 / 0.019 |
| GET /energy/overview | 200x10 | 0.020 / 0.034 / 0.719 |
| GET /users/me | 200x10 | 0.011 / 0.011 / 0.013 |
| GET /notifications | 200x10 | 0.011 / 0.011 / 0.014 |
| GET /copilot/conversations | 200x10 | 0.016 / 0.018 / 0.057 |
-- start btl-wattprint-text2sql at 22:12:20
-- btl-wattprint-text2sql ready at 22:12:28
after:  200 21.0s {"status":"answered","answer":"Tôi đếm được **0 thiết bị** đang hoạt động trong ngôi nhà này tính đến ngày 9/12.","clarification_question":null,"clarification_options":[],"resume_id":null,"resume_expires_at":null,"history_answer":null}
```

Ghi chú: khi text2sql tắt, `ask` lỗi ngay `httpx.ConnectError` (DNS của Docker không phân giải tên service đã dừng, không phải treo); các route gateway vẫn 200 cả 10 lần. Hỏi lại sau khi bật: 200 sau 21,0 s (thời gian chủ yếu là LLM, trước khi tắt là 13,9 s).

## 5. Newman (cổng gateway 21093)

`local.postman_environment.json` đã trỏ `http://localhost:21093/api/v1`. Chạy `CONSENT_ENFORCED` hiện `false` ở cả `account` và `api` (đã kiểm `docker exec ... printenv`), không bật `true` (không recreate container).

| Bộ | Request | Assertion | Lỗi | Thời gian | Mã thoát |
|---|---|---|---|---|---|
| account | 15 | 23 | 0 | 2,1 s | 0 |
| energy | 16 | 24 | 0 | 2,6 s | 0 |
| copilot | 16 | 25 | 4 | 6,6 s | 1 |
| notification | 13 | 16 | 2 | 2,1 s | 1 |
| Tổng | 60 | 88 | 6 | | |

Ca đỏ, đều do `CONSENT_ENFORCED=false` (không phải lỗi mã):
- copilot, "chat without consent -> 403 consent_required": nhận 200 (SSE `event: meta`, nên assertion JSON cũng lỗi parse), 2 assertion đỏ.
- copilot, "voice without consent -> 403 consent_required": nhận 422 `audio_empty` (kiểm đồng ý bị bỏ, đi tiếp tới kiểm âm thanh rỗng), 2 assertion đỏ.
- notification, "test mail without consent -> 409 no_email_consent": nhận 202, 2 assertion đỏ.

Với `CONSENT_ENFORCED=true` theo README, ba ca này sẽ xanh; chưa xác nhận vì không recreate stack. Chưa cập nhật `newman-run.txt` (việc của BE-5, brief này chỉ ghi baseline).