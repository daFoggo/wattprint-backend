# wattprint-common

Code every WattPrint service shares: errors, request id, HTTP client (retry, breaker, bulkhead),
outbox/inbox events, gateway identity, outbound log, Wappi action contract (`actions.py`, `actions_v1`),
base model, and repository.
Rule: no `app.*` or `services.*` import, and no global Settings; the host passes what it needs
once at startup with `wattprint_common.runtime.configure(settings=..., session_factory=...)`.
