# Review: account-admin-client.sh --write-env order fix

Base: `a8c2200` (lane M). R1 on sonnet, mode full.

- Must fix: a root handoff file `prod-update-2026-12-11.md` held the live `ACCOUNT_ADMIN_CLIENT_SECRET` and sat in the review package. Fixed: the file was never staged and is now deleted, and the secret was rotated on the server (notes.md).
- Minor: a duplicate handoff doc; it is gone with the file above.
- Minor: the test does not cover the empty-key replace branch or the "rerun keeps the secret" case. Deferred to `docs/debt.md`.

No R2: the only Must fix was outside the diff (an untracked file, now deleted), so no code changed after R1.
