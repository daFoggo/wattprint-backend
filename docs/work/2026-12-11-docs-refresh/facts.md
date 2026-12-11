# Facts for the docs refresh (measured 2026-12-11)

Single source for every number and claim the refreshed docs use. Workers copy from here; anything not here is
checked in code before it is written.

## Assumption the owner set

Everything is in production. Write in the present tense as deployed: dashboard `https://wattprint-dashboard.vercel.app/`,
API `https://api-wattprint.ript.vn`, Keycloak `https://auth-wattprint.ript.vn` (Keycloak 26.4.7), Android app
connected to the prod API, phone notifications through FCM (Firebase project `wattprint-8de4f`, auth by Application
Default Credentials, no key file). Drop "not deployed yet", "local only", "pending prod" caveats. `ptitai.org` is
retired: never name it.

## What changed since the course docs were written (2026-12-09)

| Area | Now | Was in the docs |
| --- | --- | --- |
| Android app (Expo) | Full parity with the web on the real API: Now, Money, Devices, Stats, Alerts (inbox, watches, feedback), savings plans and today overview, Wappi text chat over SSE, Wappi voice (record, read aloud, hands-free), phone notifications and an in-app notification list, native account settings. Sample previews (`PreviewState`) on screens without enough data yet | 7 domains real, 5 mock (devices detail, energy, alerts, plan, copilot); Expo cut from plan (D25) |
| Notifications | `notification` service sends mail, Telegram and mobile push (FCM HTTP v1), keeps device tokens, a notification list with read state. Routes: `/notifications`, `/notifications/devices`, `/notifications/{id}/read`, `/notifications/read-all`, `/notifications/test`, `/users/me/preferences`. Web gets mail; the app gets push for anomaly alerts, price tiers, weekly summary | mail and Telegram only, 4 routes |
| Account settings | Native in web and app through the Keycloak Admin API (confidential client `wattprint-account-admin`): rename, sessions list and revoke, password change, email change with a code to the new address, 2FA (TOTP on through Keycloak, off native), Google link/unlink, delete account, forgot password. Sensitive actions need step-up: a mailed 6-digit code, or `auth_time` under 300 s; with 2FA on, a browser re-sign-in. Account codes and audit tables added (new Alembic revision). Password and email change answer 200 with `sessions_revoked` | Account page opened Keycloak's account console |
| Business fixes (2026-12-10) | Alert mail, erasure and home area gaps closed; copilot prunes its outbound call log after 90 days; voice falls back when the speech provider answers 503 | not described |
| Money per device | Device and room money = cycle amount / the cycle's own kWh (web and app) | cycle amount / calendar-month kWh |

## Mobile app is part of the system everywhere (owner, 2026-12-11)

Any doc that says the mobile app does not exist, is planned, is cut, is out of scope, or is mock (SOA report and
requirement map, BA docs `docs/course/ba/**` and `docs/business/**`, READMEs, web report, deck) now describes it as
a shipped client of the same gateway: Android app (Expo), signs in through Keycloak (PKCE) or as a demo guest, same
roles and home permissions as the web, gets phone notifications. Actors and flow diagrams that list only the web
client add the app where it takes part.

## Current stack (add to every stack table or list that is now incomplete)

| Layer | Stack |
| --- | --- |
| Mobile | Expo SDK 58 (`expo` 58.1), React Native 0.88.2, React 19.3, Hermes, Expo Router 58 (file-based routes), TanStack Query 5, Zod 4, Zustand 5 + MMKV 4 (client state), expo-secure-store (tokens), expo-auth-session + expo-web-browser (Keycloak PKCE), expo-notifications (FCM push), expo-audio (voice record and playback), Uniwind 1.13 (Tailwind CSS 4) + gluestack-ui v5, Reanimated 4, Skia 2.14 + victory-native 42 (charts), FlashList 2, i18next (vi, en). Android dev build with expo-dev-client; EAS for release builds |
| Web | unchanged stack; account settings page built with Hairline UI first, shadcn as fallback |
| Backend additions | Keycloak 26.4.7 (Admin API through confidential client `wattprint-account-admin`), FCM HTTP v1 in `notification` (ADC auth), OpenRouter for Wappi voice (speech-to-text and text-to-speech, models in `services/copilot` settings) |
| Infra images | TimescaleDB 2.31 (pg18), PostgreSQL 18, pgvector pg18, Envoy 1.34.1, RabbitMQ 4, Qdrant 1.20.1, Keycloak 26.4.7, Mailpit (dev only) |

## Numbers

| What | Value | Command |
| --- | --- | --- |
| Containers | 22 | `docker compose config --services` |
| OpenAPI operations (no `/health`) | account 31, energy 30, copilot 10, notification 8, text2sql 63 (internal) | `uv run python docs/course/soa/api/count_openapi.py` (snapshots match the live services) |
| Through Envoy | 79 = 31 + 30 + 10 + 8 (recount against Envoy routes if a doc counts differently, and say how) | same |
| Backend tests | 1524 collected, 28 deselected (1496 run in the api image; the 2 collection errors are the sklearn modules the api image lacks, see AGENTS.md) | `docker compose exec -T api pytest --collect-only -q` |
| Web tests | 528: dashboard 457, auth 38, web 22, ui 11 | `pnpm turbo run test` |
| App tests | 1363 in 160 suites | `pnpm check` (expo) |
| Commits | FA 435 (dafoggo 247, tranglou1003 97, hlee1405 89, dungdq 2), NX 201 (132/40/29), EX 255 (174/42/39) | `git rev-list --count HEAD`, `git shortlog -sn HEAD` |

## Writing rules

- `docs/writing-standard.md` of the repo; Vietnamese for course docs; team voice ("nhóm"), confident; limits only in
  the limits section. No author notes, no decision ids, no "đã kiểm ngày".
- Web report: 20-page content cap; do not grow it. Replace, do not append.
- Never restore deleted docs. Never print secrets.
