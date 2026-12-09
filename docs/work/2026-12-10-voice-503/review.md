# Review: voice speak 503 and upstream logging (lane M)

Base: af4f5bf2ed23a8d2705527fc133f965881369e1b (snapshot of a dirty tree; `docs/writing-standard.md` was already modified and is not part of this change)
Package: sdlc-review-af4f5bf-b89eae1
Budget: R1 full + up to 2 scoped. Used: R1 only.

## Root cause

`_unavailable` wraps `async with client.stream(...)`. When `/audio/speech` answers non-2xx, `raise_for_status()` raises,
the stream context closes the response unread, and the handler sees `is_closed` and calls `reply.text`. That raises
`httpx.ResponseNotRead` (not an `httpx.HTTPError`), which escapes as HTTP 500. It also explains why the body was never logged.
The old test missed it because `httpx.Response(502, json=...)` is read up front. A real upstream body is a stream.

## Fix

`services/copilot/copilot_service/services/voice.py`: `await r.aread()` when `r.is_error` before `raise_for_status()`.
Test: `test_a_streamed_upstream_error_is_voice_unavailable_and_logged` (streamed 502 body). It failed first with `ResponseNotRead`.

## R1 (full, opus): verdict ship

must=0 should=0 minor=0. Checked: root cause, a failing body read (still `HTTPError`, so 503), the second piece through `_collect`
(same fix, mid-stream ends cleanly), log content (status plus 300 chars of body, no key), test shape, scope.

## Verification

- `docker compose exec -T api pytest -q -p no:cacheprovider services/copilot/tests`: 162 passed in 4.48s (9s wall)
- `uv run ruff check services/copilot` / `ruff format --check`: passed
