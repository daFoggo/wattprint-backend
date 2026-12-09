# Client repos audit: wattprint-nextjs and wattprint-expo

Date 2026-12-02. Read-only. Evidence is path:line (nextjs paths relative to `wattprint-nextjs/`, expo paths relative to `wattprint-expo/`). Former-provider and voice edits in nextjs ignored and treated as being removed (voice routes and `voice-mode.tsx` are listed only so they can be deleted). Vendored `packages/ui/src/components/{hairline,ui}` skipped.
Not done: no run of `pnpm check`, no running app, no backend OpenAPI cross-check, backend repo not read. "Dead code" scan by basename grep was inconclusive (found none); the dead items below were found by reading.

## 1. As-built architecture

### 1.1 Modules

| Module | Role | Evidence |
|---|---|---|
| `apps/web` (:11091 dev, :11081 prod) | Public landing, vi default and `/en`; no session, no API calls. Rewrites `sign-in`, `dashboard`, `auth`, `dashboard-static` to the dashboard (multi-zone) | `apps/web/next.config.ts` (DASHBOARD_PATHS, rewrites beforeFiles), `apps/web/proxy.ts:1-12` |
| `apps/dashboard` (:11092 / :11082) | The product: sign-in, 8 pages, Wappi chat, Keycloak session, all data via backend REST | `apps/dashboard/app/**`, `compose.yaml` |
| `apps/keycloak-theme` | Vite/React Keycloak login theme built to a jar (dist git-ignored) | `apps/keycloak-theme/.gitignore`, README:17 |
| `packages/auth` | Keycloak OIDC: PKCE start/exchange, JWKS verify, cookie session, refresh in proxy | `packages/auth/src/keycloak/{server,oidc,jwks,cookies,proxy}.ts` |
| `packages/ui`, `ui-patterns` | Shared Hairline/shadcn components, theme, Wappi avatar | package dirs |
| `wattprint-expo` | Android-only Expo SDK 58 app: Keycloak Google sign-in, 4 tabs, only one real API call | `src/app/**`, `README.md:5-12` |

No own database, no Redis (`docs/advanced-patterns.md` describes Redis but no dependency exists), no background jobs, no queue in either repo. All persistence is in the backend. Client-side stores: httpOnly cookies (web), Zustand+MMKV and SecureStore (expo).

### 1.2 Dashboard routes (all under `/[locale]`, vi no prefix, `/en`)

| Route | File | Auth | Backend endpoints (via feature `server.ts`) |
|---|---|---|---|
| `/` | `app/[locale]/page.tsx` (13 lines) | none | redirect only |
| `/sign-in` | `(auth)/sign-in/page.tsx` | public; signed-in redirected away (`proxy.ts` AUTH_PAGES) | GET `/demo/homes` (`features/auth/server.ts:11`, cached 1 h, `[]` on error) |
| `/dashboard` | `(pages)/dashboard/page.tsx` | `requirePermission("account:view")` :55 | energy queries, billing `/billing/current`, `/insights/alerts?limit=20`, `/insights/watches`, `/energy/weather`, `/homes/current` |
| `/dashboard/statistics` | `statistics/page.tsx` (308 lines) | via queries | `/billing/forecast`, `/billing/devices/forecast`, `/energy/*`, `/expected`, `/insights/cohort` |
| `/dashboard/devices`, `/devices/[id]` | `devices/**` | via queries | `/energy/devices`, `/energy/devices/{id}`, `/energy/series`, `/energy/activity`, `/billing/*`, alerts and watches |
| `/dashboard/alerts` | `alerts/page.tsx` | via queries | `/insights/alerts` (GET, PATCH ack, POST feedback), `/insights/watches` (GET/POST/DELETE), PATCH `/homes/current` |
| `/dashboard/plan`, `/plan/history`, `/plan/[id]` | `plan/**` | via queries | `/insights/plans/current|history|basis|{id}`, POST `/insights/plans`, DELETE `/insights/plans/current` |
| `/dashboard/bill` | `bill/page.tsx` | `requirePermission` :27 | `/billing/current`, `/billing/history`, `/billing/forecast` |
| `/dashboard/settings` | `settings/page.tsx` | via queries | GET/PATCH `/homes/current`, GET/PATCH `/users/me/preferences`, GET `/homes/provinces` (public, cached), DELETE `/users/me` |
| `/dashboard/settings/privacy` | `settings/privacy/page.tsx` | via queries | `/homes/current/privacy`, `/users/me/consents`(+PUT), `/users/me/outbound`, `/homes/current/{members,invites,membership,history}`, POST `/homes/invites/accept` |
| `/dashboard/copilot` (+side panel in layout) | `(chat)/dashboard/copilot/page.tsx` :15 | `requirePermission` | see 1.3 |
| `/auth/callback`, `/auth/expired` | `app/auth/*/route.ts` | public handlers outside `[locale]` | Keycloak token endpoint (via packages/auth) |
| `robots.txt` | `app/robots.ts` | disallow all | none |

Endpoint evidence (backend path -> file:line): billing `features/billing/server.ts:15,21,25,30`; energy `features/energy/server.ts:18,25,41,47,54,67,77`; home `features/home/server.ts:20,31,49,58`; insight `features/insight/server.ts:15,21,25,38,49,64`; plan `features/plan/server.ts:14,19,25,31,37,47`; privacy `features/privacy/server.ts:18-82`; weather `features/weather/server.ts:10`; auth `features/auth/server.ts:11,16,24,36`. Per-page mapping is by the `@/features/*/queries` imports of each page (grep of page imports), not by tracing each query; treat as feature-level.

### 1.3 Route handlers (Wappi)

| Handler | Backend | Note |
|---|---|---|
| POST `/api/copilot/chat` (`app/api/copilot/chat/route.ts`) | POST `/copilot/chat` SSE (`features/copilot/server.ts:101`) | zod body, 2000 char cap, 16 KB read limit (`respond.ts`), token stays server side |
| GET/PATCH/DELETE `/api/copilot/conversations/[id]` | `/copilot/conversations/{id}` (server.ts:23-56) | |
| POST `/api/copilot/voice/transcribe`, GET `.../voice/speech` | `/copilot/voice/transcribe` (:116), `/copilot/messages/{id}/speech` (:132) | being removed, delete with `voice.ts`, `voice-mode.tsx`, CSP `media-src blob: data:` in `apps/dashboard/next.config.ts` |
| Server actions (`features/copilot/actions.ts:24-91`) | conversations list/load/patch/delete-all, PUT `/copilot/messages/{id}/feedback`, consents | |

### 1.4 Server actions (public endpoints; each authorizes)

auth: Google/email sign-in, startDemo, viewDemoHome, deleteAccount, signOut (`features/auth/actions.ts:46-141`); home: saveHomeSettings, acceptInvite (`home/actions.ts:27,69`); insight: acknowledge, feedback, saveWatch, setDeviceEvent, cancelWatch (`insight/actions.ts:25-138`); plan: start, stop (`plan/actions.ts:14,32`); privacy: setAiDetail, eraseHistory, invite, setMemberDetail, removeMember, leaveHome (`privacy/actions.ts:41-108`).

### 1.5 Auth (web)

| Item | As built | Evidence |
|---|---|---|
| Protocol | Keycloak OIDC code+PKCE, confidential client `wattprint-web`; only `AUTH_PROVIDER=keycloak` | `packages/auth/src/config.ts:10-22` |
| State | PKCE cookie per `state`, 600 s, httpOnly lax; state regex checked | `keycloak/server.ts` oauth.start/exchangeCode |
| Session | cookies `nmb-dashboard-auth.{access,refresh,id}` httpOnly, lax, secure in prod | `keycloak/cookies.ts:44-53`, `config/auth.ts` |
| Verify | JWKS local: issuer, exp required, typ Bearer, azp = client id; audience not checked | `jwks.ts:100-126` |
| Refresh | only in `proxy.ts` (`updateSession`) | `apps/dashboard/proxy.ts:35-45` |
| Gate | proxy optimistic redirect for `/dashboard`; real check `requirePermission`/`verifySession` in DAL | `lib/dal.ts:44-62`, `config/routes.ts:2` |
| 401 from API | `endRejectedSession` -> `/auth/expired` clears cookies | `lib/http.ts:78-91`, `auth/expired/route.ts` |
| Demo guest | no-account: `POST /demo/homes/{key}/guest` with `X-Demo-Secret` = KEYCLOAK_CLIENT_SECRET, tokens stored via `signInWithTokens` after JWKS check | `features/auth/server.ts:30-43`, `keycloak/server.ts` signInWithTokens |
| Roles | customer/editor/admin from token; only `account:view` is ever checked | `permissions.ts:1-20`, `config/navigation.ts` |

### 1.6 i18n, state, data fetching (Web-course view)

| Topic | As built | Evidence |
|---|---|---|
| i18n | next-intl, vi default no prefix, en under `/en`, `localeDetection:false`, tz fixed Asia/Ho_Chi_Minh; 11 message namespaces in dashboard, 3 in web; routing file copied in both apps (CI `cmp`) | `apps/dashboard/i18n/routing.ts`, `i18n/request.ts:25-26`, `AGENTS.md` Commands |
| Rendering | Cache Components + partial prefetching; Suspense per page; `"use cache: private"` for per-user | `next.config.ts`, `lib/dal.ts:20-30` |
| Data fetching | Server Components call `features/*/queries.ts` -> `server.ts` -> `apiFetch` + Zod parse; no client fetching library (no react-query/SWR/zustand in any package.json); mutations are Server Actions + `updateTag`/`refresh` | `lib/http.ts`, grep result: zero zustand/react-query users |
| Client state | none global; only URL, cookies and per-component state; Wappi provider context | `(dashboard)/layout.tsx:16-17` |
| Security headers | CSP without nonce, XCTO, Referrer-Policy, frame-ancestors none; form-action allows Keycloak and Google | `apps/dashboard/next.config.ts`, `apps/web/next.config.ts` |
| Tests | 56 vitest files, 2 Playwright specs (smoke, copilot-history); none for web pages, auth package has 7 | find counts |
| Landing | 1 page + `/privacy`, `/terms`, sitemap, robots, JSON-LD, hreflang; CTAs go to `/sign-in` | `apps/web/app/[locale]/page.tsx`, `components/landing/hero.tsx:21`, `cta-band.tsx:23` |

### 1.7 Expo app

| Screen / route | File | Data | Backend |
|---|---|---|---|
| `(auth)/sign-in`, `(auth)/index` | `src/app/(auth)/*`, `src/screens/auth/sign-in.tsx` | Keycloak PKCE in system browser, `kc_idp_hint=google` | Keycloak `/protocol/openid-connect/{auth,token,logout}` (`auth-service.ts`), then GET `/users/me` (:178) |
| Home tab | `src/screens/home/index.tsx` | mock | none |
| Devices tab | `src/features/devices/screens/devices-screen.tsx` | `mock-data.ts` via `device-states.tsx:3` | none |
| Energy tab | `src/features/energy/screens/energy-screen.tsx` | `mock-data.ts` via `use-energy-summary.ts:1` | none |
| Settings tab | `src/screens/settings/index.tsx` | ProfileCard (`profile/api.ts` GET `/users/me`, staleTime 0), template checks (theme, SecureStore, modal, sample form), sign out | `/users/me` only |

Auth on mobile: public client `wattprint-mobile`, refresh token in SecureStore (`auth-client.ts`), access token in memory (`auth-token.ts`), rotation-safe refresh with epoch guard (`auth-service.ts`), `Stack.Protected` gate (`_layout.tsx`), per-build URL scheme. i18n: i18next en+vi with key-parity test (`i18n/locales.test.ts`). State: Zustand auth store (memory) + preferences store (MMKV). Data: TanStack Query via `createApiClient` with Zod. No jobs, no push, no offline cache persistence (deferred).

## 2. Business flows (client side)

| # | Flow | Trigger | Modules | Data |
|---|---|---|---|---|
| F1 | Landing visit -> CTA | visitor | web landing, rewrite to dashboard `/sign-in` | static messages |
| F2 | Sign in with Google/email | click on `/sign-in` | `signInWith*Action` -> Keycloak -> `/auth/callback` -> cookies | PKCE cookie, tokens |
| F3 | Demo home as guest | "View a demo home" | `getDemoHomes`, `startDemoAction` -> backend guest -> `signInWithTokens` | guest account (backend deletes after ~1 day) |
| F4 | Demo view from real account | picker in sidebar | `viewDemoHomeAction` -> POST `/demo/homes/{key}/view` | refused for members |
| F5 | Overview, statistics, device detail | page open | energy/billing/insight/weather queries | overview, series, devices, bill, alerts |
| F6 | Bill and forecast | `/bill`, `/statistics` | billing queries | current bill, history, forecast, per-device forecast |
| F7 | Alerts: acknowledge, rate, create/cancel watch, device event | user action | insight actions | alerts, watches |
| F8 | Savings plan: build, start, stop, history, record | `/plan*` | plan actions/queries | plans, basis |
| F9 | Wappi chat (SSE), history, rename/delete, feedback, consent | panel or `/copilot` | copilot route handlers + actions + consent dialog | conversations, messages, consents |
| F10 | Home settings and preferences | `/settings` | home action | home, preferences, provinces |
| F11 | Privacy: AI detail level, erase history, invite/remove member, leave home, accept invite | `/settings/privacy` | privacy + home actions | members, invites, consents, outbound log |
| F12 | Delete account | settings | `deleteAccountAction` -> DELETE `/users/me`; refused `home_has_members` | account and home |
| F13 | Sign out / expired session | click or backend 401 | `signOutAction` (RP-initiated), `/auth/expired` | cookies cleared |
| F14 | Mobile sign-in, profile, sign-out | app start | expo auth-service, `useMe`, `signOutAndClear` | refresh token |
| F15 | Mobile browse mock home/devices/energy | tab | mock-data | static |

## 3. Findings (ranked)

### 3.1 Bugs and risks

| # | Sev | Finding | Evidence | Fix |
|---|---|---|---|---|
| B1 | Med | Demo guest cap keys on a client-controllable header: `X-Real-IP` else first `X-Forwarded-For` entry. Without nginx in front (dev, a misconfigured host) a caller sets either and dodges the per-visitor cap. Secret guard still needed | `features/auth/server.ts:33-40` | trust only the proxy's value; document that nginx must overwrite it; backend should also rate limit per IP |
| B2 | Low | Token audience never checked, only `azp`. Fine if the realm maps audiences, but docs claim FastAPI checks audience while web does not | `jwks.ts:100-106` (expectedAudience optional, not passed by `server.ts`) | pass `expectedAudience` or state the azp-only policy |
| B3 | Low | `/auth/callback` swallows every exchange error with no log, so failed sign-ins leave no trace | `app/auth/callback/route.ts:25` | `console.error` before redirect |
| B4 | Low | `apiFetch` does `JSON.parse` without guard; an HTML 200 from a proxy throws a raw SyntaxError (500) instead of `ApiError` | `lib/http.ts:44` | catch and wrap |
| B5 | Low | Unreachable-backend `ApiError` message embeds `API_BASE_URL` and "port 11093"; it can reach `error.tsx` or SSE failure JSON (`respond.ts` `failure`) | `lib/http.ts:68-72` | generic message in production |
| B6 | Low | `/auth/expired` is a state-changing GET (signs out); only `sec-fetch-site: cross-site` is blocked. Same-site subdomain or old browsers can force logout | `auth/expired/route.ts:17-24` | acceptable, note it |
| B7 | Low | Expo `bootstrapAuth` treats any stored refresh token as signed in, with no server check; offline-friendly but a revoked token shows the tabs until the first API call fails | `src/lib/session.ts` bootstrapAuth | by design (comment); document |
| B8 | Low | Mobile sign-in forces `kc_idp_hint=google`: no email/password path on mobile although web offers both | `src/lib/auth-client.ts:40` | state in docs, or drop the hint |

No injection, open-redirect or secret-in-bundle issue found: redirects use `getPathname` and `NEXT_PUBLIC_APP_URL`; Expo `.env` holds only public URLs (untracked); client secret stays server side; route handlers cap and validate bodies.

### 3.2 Delete or trim (dead or unwired)

| # | Item | Evidence | Why |
|---|---|---|---|
| D1 | Roles `editor`, `admin`, permissions `admin:access`, `content:manage`, `records:manage`, `settings:manage`, `staff:manage`, `isStaff` | `packages/auth/src/permissions.ts:2-37`, `jwks.ts:70-77`; only `account:view` is used (`config/navigation.ts`, pages) | template leftover, no staff app exists |
| D2 | Voice and former-provider surface | `app/api/copilot/voice/*`, `features/copilot/voice.ts`, `components/copilot/voice-mode.tsx`, `server.ts:116,132`, CSP media-src, README.md:30, tests `voice.test.ts` | being removed |
| D3 | `docs/client-state.md` (381 lines, Zustand guide) | line 12 "not installed by default"; zero zustand users | guide for a library the repo does not use |
| D4 | `docs/advanced-patterns.md` Redis/uploads/telemetry sections | no redis dependency in any package.json | template text |
| D5 | Expo template leftovers: `sample-form`, SecureStore "base-check" and modal demo in Settings | `src/screens/settings/index.tsx:38,77,90-107`, `sample-form.tsx` | not product features |
| D6 | Expo `legacy-auth-storage.ts` | used once at start, `src/lib/session.ts` bootstrap | prior auth service gone, app never shipped; delete with its test |
| D7 | Expo mock slices (devices, energy, home) | `mock-data.ts`; README.md:12 | keep only if the demo needs them; they show fake numbers and no `api.ts` |
| D8 | Tracked agent configs: `.mcp.json`, `opencode.json`; Expo `.superpowers`, `claude-config-summary.md` (ignored but in history) | `git ls-files` | not product, check for secrets in history |

### 3.3 Doc claims that no longer match code

| # | Doc | Claim | Reality |
|---|---|---|---|
| X1 | `docs/authentication.md:38` | `signInWithKeycloakAction` | actions are `signInWithGoogleAction`, `signInWithEmailAction` (`actions.ts:46,50`) |
| X2 | `docs/authentication.md:41` | component `SignOutMenuItem` | file is `sign-out-button.tsx` (`SignOutButton`) |
| X3 | `docs/authentication.md:55` + `providers.md` | roles editor/admin with staff area | no staff area; see D1 |
| X4 | `docs/providers.md:9` | new users get role `user` | `ROLES` has no `user`; unknown maps to `customer` (`permissions.ts:31`) |
| X5 | `docs/data-fetching.md:32,433`, `docs/advanced-patterns.md:324`, `.claude/rules/dashboard-data.md:19`, `.claude/skills/next-mono-base/references/caching.md:39` | `getToday` in `lib/clock.ts` | file does not exist (`ls apps/dashboard/lib`); only `getTodayUsual` in `features/energy/queries.ts:162` |
| X6 | `docs/authentication.md:36` (FastAPI side) | FastAPI verifies audience | web side does not (B2) |
| X7 | `README.md:30` | chat uses `/api/copilot/voice/*` | being removed |
| X8 | `README.md:5`, `docs/handoff.md` | repo `wattprint-backend` | local dir is `wattprint-fastapi`; handoff table maps them, README does not |
| X9 | landing `apps/web/messages/vi/landing.json` (hero.shotAlt, wappi.note) | demo data is the Plegma dataset (Greece) | dashboard code comments call demo homes "REFIT" (`demo-homes-dialog.tsx:15`); `docs/debt.md` also mentions REFIT device names. Confirm which dataset each demo home uses |
| X10 | landing `faq.price`, `faq.wappi` | plans "thường và Pro", "mỗi câu trả lời ghi rõ nguồn" | no plan or pricing code in clients; source labels only if backend sends them (unverified) |
| X11 | Expo `README.md:271` | open items include "auth" | auth is done (commit `ecb3c48`); backlog `2026-10-25-auth-session-store.md` stale |
| X12 | Expo `README.md:5,11` | "A base, not an app", "no backend yet" for Home/Devices/Energy | partially true (3 tabs mock) but auth + `/users/me` are real; wording stale |
| X13 | Expo `docs/data-fetching.md` | "do not default staleTime to 0"; test API dummyjson | profile query uses 0 on purpose (`profile/queries.ts:7`); dummyjson feature removed |
| X14 | Expo `README.md` Pinned versions | expo 58.0.19, RN 0.88.0 | `package.json` has expo ~58.0.23, RN 0.88.1 |
| X15 | `AGENTS.md` design row | "admin shell" in design-system | no admin app |

## 4. What existing docs state that is wrong (summary for the rebuild)

Use X1-X15. For the requirement maps do not copy: roles beyond `customer`, Redis, Zustand, voice, pricing tiers, "base app" wording. Safe to cite: the route table (1.2), auth table (1.5), flows F1-F15, and the fact that mobile calls only `/users/me` plus Keycloak.

## 5. Course-view notes

| Course | Useful facts | Gaps to state honestly |
|---|---|---|
| SOA | Web is a pure REST client of FastAPI + Keycloak; ~45 backend endpoints consumed (1.2); SSE for chat; multi-zone rewrite; mobile consumes 1 endpoint | no gateway or service mesh in clients; demo guest uses shared secret header |
| Web | Next.js 16 App Router, RSC data fetch, Server Actions mutations, i18n vi/en, Cache Components, CSP, SEO (sitemap, JSON-LD, hreflang), 8 dashboard pages + landing | no client state library, no pagination UI proof, e2e only 2 specs |
| BA | flows F1-F15; actors: visitor, demo guest, home owner, member/viewer; privacy flows F11-F12 | pricing/plans not implemented in code (X10) |
