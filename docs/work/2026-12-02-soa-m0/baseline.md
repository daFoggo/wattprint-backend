# M0 baseline (2026-12-02)

Spec: [target.md](../../system/architecture/target.md) section 10, M0. Lane M. Base commit 46cb3ae.

## M0.1 Full suite

`docker compose exec -T api pytest -q --ignore=tests/test_nilm_heating_context.py --ignore=tests/test_nilm_heating_groups.py`

| Result | Value |
|---|---|
| Passed / skipped / deselected | 1078 / 4 / 20 (the 1070 in AGENTS.md was an older count; 8 tests were added since) |
| Time | 548 s (9 min 08 s) |
| Run | before the M0.3 test and ownership test existed in the collection |

Not run here (target.md section 12): `dataset/` seed and NILM model are absent from the checkout, so a demo cannot be built from a clean clone; volume figures of design.md:158 are not re-measured.

## M0.2 Ownership baseline

`uv run python scripts/check_ownership.py --list` against the target ownership map (script header lists its rules).

| Counter | Measured | target.md estimate |
|---|---|---|
| Cross-service FK | 13 | 12 |
| Table name of another service in a file (raw SQL, `text()`) | 17 | 14 |
| Cross-service `app.modules` import | 18 | 28 |

The estimates counted differently (imports per call site, SQL per statement); the script counts distinct (file, thing) pairs, so the 13/17/18 baseline in `scripts/ownership_baseline.json` is the one CI enforces. The thirteenth FK is `tb_consent.home_id` in `app/models/privacy.py`: consent rows point at the home. Decide at M3.5/M5.3 (a plain id column).

## M0.3 Fixes

- `cancel_watch` added to `WRITES` (test: a demo viewer's cancel is refused).
- `api` healthcheck (`/api/v1/health`); `insight` and `nilm` wait for `service_healthy`.
- Telegram: `tell_maintainers` already calls `outbound.record` (`app/common/notify.py:26`), and the feedback route sends content only when `share_content`; nothing left to change. The mail path's `consented_sql` does not apply, since maintainers' Telegram is not a user purpose.

## M0.4 CI

`ci.yml` gets a `test` job (TimescaleDB service container, same image as compose) and the ownership check in `lint`. Not yet run on GitHub: first push shows it.
