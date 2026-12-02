# Review: layout (base 053158d, R1 snapshot f2a764e)
R1 (opus, spec only): 2 Must (subprocess test needs PYTHONPATH; applied migration comment edited), 3 Should (CI lint libs, .env path from services/core, README commands), 3 Minor (outbound gate, stale comments/paths).
All fixed in 27b8311. R2 (sonnet, scoped): ship.
Ruling: contract conftest loads the core conftest twice (finding 9): slower only, same result; cost if wrong a few seconds per run.
Residual (minor, not fixed): GATE names match by relative file name in both trees (a new libs `config.py` would be exempt); services/core/app/common no longer exists, README tree line removed.
Full suite after stage 4: 1167 passed, 4 skipped (e5f03d1). Newman 14/14 after stage 3.
