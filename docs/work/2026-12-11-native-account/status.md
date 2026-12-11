# Status: native account settings

Coordinator notes, updated as stages finish. Read this first after a compaction.

| Step | State |
| --- | --- |
| Intent, spec | `90f4855` (owner approved 2026-12-11: "native hết mức có thể, cứ triển khai") |
| Plan (Opus worker) | `7d30329`, 3 stages, 23 tasks, 12 spec changes |
| Stage 1 backend B1-B12 | on `main`, R1 fixes `74c8f7f`, R2 ship; local Keycloak 26.4.7, backup `backups/keycloak-20261211-1313.dump` (gitignored) |
| Stage 2 web W1-W6 | branch `daFoggo/native-account-web` (worktree `native-account-web`), R1 fixes `1c7ca47`, contract `8429381`, R2 ship |
| Stage 3 app A1-A5 | branch `daFoggo/native-account-app`, R2 ship + minors `ee9003e`, `1ff479b`; emulator fixes `9fe9078` (PKCE), `dfc6517` (redirect); R3 ship |
| Emulator check (A5) | done 2026-12-11 on emulator-5554: sign-in, rename, sessions revoke, password (code step-up), email (code to new address), 2FA on (browser + TOTP) and off, Google link opens Google then cancel, delete with browser re-auth (2FA on). Test user deleted from account DB and Keycloak |
| Web check (W6) | done, see `review.md` |
| Merge | expo `4f33aba`, web `375fc44`; verify green on all three repos. Done |
| Owner steps | prod Keycloak 26.4 upgrade and `account-admin-client.sh` on prod; push |

Local stack notes: the `account` container was rebuilt with Mailpit SMTP (`SMTP_HOST=mailpit SMTP_PORT=1025`,
UI `127.0.0.1:21099`); a plain `docker compose up -d account` restores the `.env` SMTP.

Briefs: coordinator scratchpad `brief-{backend,web,app}.md` (process: plan wins, test first, commit per task, no
attribution, no push, decisions into `decisions-<stage>.md`).
