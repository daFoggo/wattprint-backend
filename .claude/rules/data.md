---
paths:
  - "services/core/app/modules/**"
  - "services/core/scripts/**"
---

# Data and modules: rules an agent must not miss

Source of truth: docs/system/database/design.md "Quy tắc vận hành", README "Cấu trúc thư mục".

- Another module is imported only through its `api.py` (`services/core/scripts/check_boundaries.py` checks it).
- Screens read continuous aggregates, never raw `tb_reading`. Exception: `energy/services/meter.py` reads raw rows for the latest value and for `/energy/stream` (`meter.py:253`, `:272`). Every write goes through `ingest_readings` (chunks of 50k-500k rows, the function flushes, the caller commits).
- Per-device numbers come only from NILM estimates (`tb_device_estimate`, `device_estimate_*`); the home total comes from the `main` channel. No API reads REFIT's raw device channels (only `services/core/scripts/eval_nilm.py`).
- NILM never changes or deletes `tb_reading`; rerun by moving the `'nilm'` checkpoint back. Data write and checkpoint advance share one transaction.
- Missing minutes count as 0 Wh, never filled; a bill under 95 % coverage is `partial`. Days are cut in Vietnam time over UTC `timestamptz`.
- Numbers (kWh, VND) are computed by SQL/services, never by the LLM. Cohort stats need `n_homes >= 10` (`MIN_COHORT_HOMES`).
- A deliberate scale limit gets a `shortcut:` comment with its trigger, plus an entry in `docs/debt.md`.
