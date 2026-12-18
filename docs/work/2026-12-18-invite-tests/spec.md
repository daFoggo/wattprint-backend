# Two missing tests for accepting an invite (lane M)

Goal: cover two paths of `accept_invite` (services/account/account_service/services/members.py) that had no test, so the SQA report can cite a real run.

1. Tries older than the 900 s window are dropped (the `while ... popleft()` branch): ten stale tries must not block a valid code (200), and only the new try remains.
2. A member of another home who sends the code of a home being deleted gets 409 `home_closing`, not `already_has_home`: the closing check runs first.

No production code changes. Areas of concern: the test seeds the module-level `_tries` dict directly (white-box), keyed by the user's UUID.
