# Review: native account settings

Budget per repo: R1 full plus up to two scoped rounds. Reviewer: `sdlc:reviewer` (Opus for R1).

## App (wattprint-expo, branch `daFoggo/native-account-app`)

Base `ae7f968`, R1 snapshot `074fb5d` (commits `15f6b6f`..`dcc7053`).

R1 verdict: fix 1, 2. Must 2, Should 3, Minor 2. All sent to the app worker in one pass (Minors included, as the
fix pass is the loop's last unless R2 finds more).

| # | Finding | Severity |
| --- | --- | --- |
| 1 | `sessions.tsx` uses `Intl.RelativeTimeFormat` unguarded; Hermes may lack it, crash on Android | Must |
| 2 | 2FA off and Google unlink fire on one tap when the token's `auth_time` is fresh, no confirmation | Must |
| 3 | A 503 from `/users/me/account` blocks the whole account screen (language, sign-out lost) | Should |
| 4 | Two delete tests removed (mapped refusal, in-flight disable), no test for 403 reopening step-up | Should |
| 5 | No test that a 403 `step_up_required` opens step-up and the retry sends `X-Step-Up` (password, email, 2FA off, unlink) | Should |
| 6 | `forgot-password.tsx` duplicates `emailInputSchema` | Minor |
| 7 | `auth-service.test.ts` runtime expect checks nothing (the `@ts-expect-error` is the check) | Minor |

Executor ruling on the reviewer's open question: the contract ends other sessions on a password change, so
`useChangePassword` invalidates the sessions query (added to the fix pass).

Fix commit `7c043fe`. R2 (scoped, package `--since 074fb5d`, snapshot `8e799d7`): all 7 addressed, verdict ship,
3 new Minors sent for the post-loop pass: confirm dialog copy flickers to the Google text while closing; paused or
loading account query greys the rows with no state shown; the sessions fallback rebuilds `formatVnDayLabel`.

Post-loop Minor pass `ee9003e` (coordinator, inline: agy quota ran out): the dialog keeps its action while it fades
and a separate `confirmOpen` drives it; inline `OfflineState` (paused) and `LoadingState` (pending) in the account
slot, with a test for the paused case that failed first; the fallback calls `formatVnDayLabel`. The dialog fix has
no test (animation timing; cosmetic). Settings tests 62/62, tsc and eslint clean.

Contract follow-up `1ff479b` (coordinator): password and email confirm parse `sessions_revoked`; when false the
snackbar says other devices may still be signed in. Tests failed first (3), then profile, settings and i18n 103/103.

Emulator check (A5) found two bugs the reviews could not see; each fixed with a test that failed first:

| Bug | Root cause | Fix |
| --- | --- | --- |
| Every browser step (sign-in, 2FA, Google, re-auth) hung on "Tiếp tục" | expo-crypto 58.0.9 `digestStringAsync` (a v2 `suspend fun`) never settles on Android, so `PKCE.buildCodeAsync` waits forever | `9fe9078`: `pkce.ts` builds the pair with the sync `Crypto.digest`; RFC 7636 appendix B vector test |
| Coming back from Keycloak to a running app reset navigation to the Now tab | `+native-intent` sent auth returns to `/` even on a warm start | `dfc6517`: return `''` (no navigation) unless it is the cold start |

R3 (scoped, the two fixes): verdict ship, no finding. Not checked: the iOS `Crypto.digest` path. The PKCE fix was
also confirmed on a physical Pixel 8a (the Keycloak tab opened in the browser).

## Backend (wattprint-fastapi, `main`)

Base `7d30329`, R1 snapshot `ae0ec37` (commits `1f9a244`..`19956c7`).

R1 verdict: fix 1, 2. Must 0, Should 2, Minor 5. All sent to the backend worker in one pass.

| # | Finding | Severity |
| --- | --- | --- |
| 1 | After a password or email change, a Keycloak error swallows the session revoke; 204 and "signed out" mail anyway | Should |
| 2 | Keycloak 400 on rename (prohibited characters) answers 503 instead of 422 | Should |
| 3 | Dead `hit()` | Minor |
| 4 | `REVIEW.md` does not list `POST /users/password-reset` as public | Minor |
| 5 | Email confirm burns the code before Keycloak answers | Minor |
| 6 | Step-up mail cap is soft under parallel calls | Minor |
| 7 | Admin client script passes the secret on the kcadm command line | Minor |

Rulings:
- Guests cannot delete their account — every account route refuses guests (spec), guest homes expire on their own —
  cost if wrong: a guest cannot remove a demo account early.
- A user already in deletion re-runs `DELETE /users/me` only with a fresh `auth_time` — the mailed code needs an
  active user — cost if wrong: a stuck deletion needs a browser re-sign-in to retry.

Fix commits `74c8f7f`, `a765071` (codex `gpt-6.2-sol`: agy quota ran out mid-pass; it finished the partial work).
The pass also changed the contract (plan Spec changes 11, 12: password and email confirm answer 200 with
`sessions_revoked`) and fixed the Keycloak 26.4 healthcheck (LF probe got 400; CRLF), found by the coordinator.
R2 (scoped, snapshot `5cb84ce`): all 7 addressed, no new issue, verdict ship. Not checked by the reviewer: whether
`python3` resolves in Git Bash on Windows for `account-admin-client.sh` (owner setup step).

## Web (wattprint-nextjs, branch `daFoggo/native-account-web`)

Base `3aff7b6`, R1 snapshot `f82dda1` (commits `b49c948`..`291cd53`).

R1 verdict: fix 1, 2, 3, 4. Must 2, Should 2, Minor 4. All sent to the web worker in one pass.

| # | Finding | Severity |
| --- | --- | --- |
| 1 | Hairline patch marker renders as visible text after `<time>` in every `RelativeTime` | Must |
| 2 | Server actions pass `stepUp` into `X-Step-Up` and the session id without Zod | Must |
| 3 | A rejected action (backend down) leaves buttons pending forever, no message | Should |
| 4 | No Playwright smoke test for the new `/forgot-password` route | Should |
| 5 | `reauth` cookie wins over `kc_action_status` | Minor |
| 6 | Stale "verify your identity" text stays after the step-up retry on delete | Minor |
| 7 | Locked email code cannot be resent from the dialog | Minor |
| 8 | Visitor-IP derivation copied from `createDemoGuest` | Minor |

Rulings:
- `password_policy` shows Keycloak's message — the plan asks for it — cost if wrong: an English message on a
  Vietnamese page when Keycloak lacks the locale.
- The account page keeps the web's throw-on-error data rule when `/users/me/account` answers 503 — the web rule
  forbids fallback data and the header menu still signs out — cost if wrong: theme switch unreachable during an outage.
- Guests do not see the delete row — every account route refuses guests (403) — cost if wrong: none found.

Fix commits `1c7ca47`, `8429381` (codex `gpt-6.2-sol` after agy quota ran out), including the `sessions_revoked`
contract change. R2 (scoped, snapshot `a3a397b`): all 8 addressed, no new issue, verdict ship.

Browser check (W6, Chrome, throwaway user): forgot-password link, email sign-in, rename, password change, email
change with the code to the new address, 2FA on through Keycloak TOTP, delete with confirm then redirect to
`/sign-in`; all passed. 2FA off, session revoke and the mailed-code step-up were not run on the web (same backend
paths passed from the app).

## Merge

Expo `4f33aba`, web `375fc44` (`--no-ff` into `main`). Verify on the merged trees: expo `pnpm format:check && pnpm
check`, web `pnpm check` (17/17), backend ruff, format, boundaries, ownership ok and account tests 76 passed.
