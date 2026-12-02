# Review M0

Base: 46cb3ae. Lane M. Budget: R1 full (sonnet), scoped follow-ups as needed.

## R1 (sonnet): no Must fix; verdict "fix 1, 2"
1. CI `test` job lacked the compose server flag `timescaledb.enable_cagg_reorder_groupby=off` and a timeout: fixed (ALTER SYSTEM step, `timeout-minutes: 30`). Still unproven until the first GitHub run; pgvector in the image is the same one compose uses (verified: `vector` is in pg_available_extensions).
2. README and ci.yml comment still said three lint commands: fixed.
3. Minor, fixed: wrong root now exits with an error; a missing baseline fails; a lower count prints "lower the baseline".
4. Minor, fixed: test covers the FILE_SERVICE override and a `public.` FK. (The test caught a real bug in the FK regex while it was being written: `tb_home.id` was read as table `id`.)

Rulings: none. Not run: GitHub CI (needs a push).
