# Review M1

Base: d10bdd6. Snapshot after R1 package: 6d572e6414e521875f4ba6ab4ae2d3cf72498fe2. Lane L. Budget: R1 full (opus), R2 scoped (sonnet), R3 if needed.

## Verifier (sonnet), before R1
S1-S4 PASS (S4 unit tests only); S5 FAIL: the id was not in any log line. Fixed: the middleware logs `app.access` lines (and unhandled exceptions) with the id; the logger level is INFO (found live: root stays WARNING).

## R1 (opus): no break of the auth model; verdict "fix 1, 2, 3"
1. Envoy `outlier_detection` could never open on a single host (panic mode). Fixed: removed; breaker is `http.py`; bulkhead is `circuit_breakers`; target.md rows D6/B3 rewritten with the reason.
2. `/docs` returned 401. Fixed: `/docs`, `/redoc`, `/docs/oauth2-redirect` public GET; test list updated.
3. Inactive user (header path and authz) and admin role via header had no test. Fixed: three tests.
4. Minor, fixed: unhandled exceptions are logged with the id in the middleware.
5. Minor, fixed: half-open lets one call through (`_trial`); cancelled trial resets it.
6. Minor, fixed: `total_s` is a real cap (`asyncio.timeout`).
7. Minor, ruling: the two queries that fill `x-consents` and `x-home-demo` stay: the spec lists the headers and M3.5/M4 read them. A `shortcut:` comment says to drop them at M4 if still unread. Cost if wrong: two small indexed queries per authenticated request.

## R2 (sonnet, scoped)
Fixes 1-4, 6 addressed. Open: (a) the half-open trial flag could leak when the bulkhead refused or the trial was cancelled before the try block: fixed by a try/finally in `request` and a test; (b) nothing asserted that `x-jwt-payload` reaches authz: the live stack already proved it (newman 14/14 and authenticated calls through Envoy after the change) and a config test now pins it; (c) minor, fixed: `x-jwt-payload` added to the stripped headers of public routes. Cosmetic status 0 in the access line when an exception precedes the response: left.
Full suite after the fixes: 1103 passed, 4 skipped, 20 deselected, 546 s. newman 14 requests, 28 assertions, 0 failed through the gateway.

Found while ruling on R1's "not checked" note (token in both header and `?access_token=`): live test showed 401 for a forged header with a valid query token, but the design still let `/internal/authz` decode an `Authorization` that Envoy might not have verified. Fixed at the root: `jwt_authn` reads only the Authorization header and forwards the verified payload in `x-jwt-payload`; authz reads that header; test and live check (forged header + valid query token → 401).
