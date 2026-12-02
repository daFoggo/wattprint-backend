# Review M2

Base: d33a8a2. Snapshot after the R1 package: 9f450b4b3be02317d4eb588e947c59e0b6560343. Lane L. Budget: R1 full (opus), R2 scoped (sonnet).

## Verifier
Not dispatched: the live behaviors were checked by hand during the build (guest token through Envoy for the notification routes; an alert fired three times gave one mail in Mailpit; data copy counts 5/5 and 29/29). Named in the handoff.

## R1 (opus): verdict "fix 1, 2, 3, 4"
1. Must, fixed: `POST /api/v1/notifications/test` fell through Envoy's exact-path match to the api (404). Route added; a test now checks that every path of the notification service's OpenAPI has an Envoy route (the old test pinned the bug); live: 202 with an Idempotency-Key, 422 without.
2. Must, fixed: a shared thumbs-down and NILM lag vanished from `GET /users/me/outbound`. Events carry user_id/home_id/data labels, the sender records them, test ported (`test_a_shared_thumbs_down_shows_in_my_outbound_log`).
3. Must, fixed: account deletion and guest purge did not erase notification data. `POST /internal/users/{id}/erase` (idempotent) is called before the main deletion (503 `account_delete_unavailable` with nothing erased when the service is down) and per guest in the purge; marked temporary until the M3.3 saga; privacy docs updated.
4. Must, fixed: a removed member still got the retry. Child rows carry `home_id`; the sender skips when the current home differs (test replaces D9-1's).
5-9. Minor, fixed: weekly skips users without a home; duplicate service-key check removed; stale test citations and stale "monolith sends mail" statements fixed across docs.

Declined by the reviewer: the alert ref is per ICT day so a SKIPPED parent blocks a re-raise the same day (accepted: same as the old per-day ref); the 60 s lease is safe only with one notification process (true today; the scale-up table in target.md section 9 should name it).

## R2 (sonnet, scoped): verdict ship
Minors from R2: stray `.txt` at the repo root (deleted); guest creation waits on the notification erase when that service is down, bounded by retry and the breaker (kept, noted); an event published just before an account deletion can recreate a row after the erase (window small; the M3.3 saga or a user-existence check closes it: recorded in debt); alert rows queued before this deploy lack `home_id` and are skipped (safe).

Rulings: none contested.
