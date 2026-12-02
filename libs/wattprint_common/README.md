# wattprint-common

Code every WattPrint service shares: errors, request id, HTTP client (retry, breaker, bulkhead),
outbox/inbox events, gateway identity, outbound log, base model and repository.
Rule: no `app.*` or `services.*` import, and no global Settings; the host passes what it needs
once at startup with `wattprint_common.runtime.configure(settings=..., session_factory=...)`.
