# Review (base 1fac427, R1 snapshot d729fd0d065e0f568cdeba89afe40d91567ca894)

- R1 (full, sdlc:reviewer): Must 1, Should 0, Minor 1. Verdict: fix.
  - Must: `riskyPaths` missed core's auth gate (`modules/home/dependencies.py`). Fixed: added it and `modules/*/routes/internal.py`. Config, so no test; `sdlc doctor` shows every new glob matches.
  - Minor: the nextjs half of the debt move must be committed together with this one (handoff note).
- R2 (scoped): ship; Must addressed. Minor: `app/dependencies.py` is not an auth file, removed from `riskyPaths`.
- Checks: contract test 3 passed with and without `TEXT2SQL_CONNECTION_ID` (failed 3 without it before the fix); verify exit 0; doctor leaves only `keycloak/providers/**`.
