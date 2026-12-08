# Audit quy chuẩn wattprint-expo (2026-12-09)

Phạm vi: toàn bộ `wattprint-expo/src`, docs, rule cards, skill `wattprint-base`, so với backend `wattprint-fastapi` (chỉ đọc).
Không sửa file nào trong repo. Không chạy emulator.

## 0. Gate máy (đã chạy thật)

| Lệnh | Kết quả |
| --- | --- |
| `pnpm exec eslint . --max-warnings 0` | exit 0 (boundaries, forwardRef ban, no-deprecated đều sạch) |
| `pnpm exec tsc --noEmit` | exit 0 (không chạy `expo customize` để khỏi ghi tsconfig) |
| `pnpm exec jest --ci` | 101 suites, 774 tests pass (có cảnh báo worker không thoát gọn) |

Hệ quả: mọi quy chuẩn có guard (ranh giới import, màu hard-code, biến thể Uniwind, `react-native-web`, link docs, contrast,
en/vi cùng key) đều **đạt**. Vi phạm dưới đây là ở phần guard không bắt được.

Nguồn quy chuẩn đã đọc: `AGENTS.md`, `CLAUDE.md`, `README.md`, `REVIEW.md`, `.claude/sdlc.json`, `.claude/rules/{auth,data-layer,state,ui}.md`,
`docs/{architecture,data-fetching,client-state,components,design-system,performance,debt}.md`, `docs/design-system/DESIGN.md`,
`.claude/skills/wattprint-base/**`, `eslint.boundaries.js`, `eslint.config.js`.

## 1. Bảng quy chuẩn: phủ rộng vs đúng chuẩn

Ký hiệu: Đ = đạt, P = một phần, K = không. "Vi phạm" là số chỗ thật đếm được.

| # | Quy chuẩn (nguồn) | Phủ rộng? | Đúng chuẩn, hợp lý? | Vi phạm |
| --- | --- | --- | --- | --- |
| R1 | Ranh giới import feature/lib/components (`eslint.boundaries.js`) | Đ | P: đúng, nhưng buộc trùng lặp cache giữa feature (xem X-stack 3) | 0 lint; 2 hệ quả (S4, S8) |
| R2 | Không barrel trong feature | Đ | Đ | 0 |
| R3 | Feature có `api/schemas/queries/hooks/components/screens` (AGENTS:80, architecture.md:17-26) | P | K: `screens/` + `*-screen.tsx` 0/11 feature; screen nằm ở `src/screens` | S16 |
| R4 | `src/app` chỉ là route mỏng | P | P | 1 (S10) |
| R5 | Tên file kebab-case | P | Đ (trừ tên đặc biệt Expo Router) | 2 (S14) |
| R6 | Mọi HTTP qua `createApiClient` + Zod | Đ (4 feature thật) | Đ | 0 |
| R7 | Throw, không fallback data | Đ | Đ (`orNoHome` trả null cho `home_not_found` là dữ liệu, có lý) | 0 |
| R8 | `staleTime` mặc định 30 s, không về 0 | P | K ở profile: lý do cũ đã hết | 1 (S6) |
| R9 | Key factory + `queryOptions`, key chứa mọi biến | P | K: key literal; key home-scoped không có home | 1 + 1 thiết kế (S4, S7) |
| R10 | Đọc `code`, không so `detail` tiếng Anh (data-fetching.md:3) | P | K | 3 (S3, S12) |
| R11 | Mã lỗi mobile khớp backend | P | K: 1 mã không tồn tại | 1 (S2) |
| R12 | Màn dữ liệu dùng `components/states/*` | Đ (now, wappi, 5 settings, demo sheet) | P: refresh lỗi khi có cache dùng `ErrorState` thay banner, trái design-system.md:312 | 6 chỗ lệch doc (D9) |
| R13 | Query data không vào store (rules/state.md) | P | K: `auth-store.user` là dữ liệu server, null sau restart → bug | 2 (S1) |
| R14 | Selector 1 giá trị, không `useXStore()` | Đ | Đ | 0 |
| R15 | Store persist có `version` + `migrate` | Đ | Đ (thiếu `merge` validate, doc chấp nhận) | 0 |
| R16 | Token chỉ ở SecureStore; MMKV chỉ ở `lib/storage.ts` | Đ | Đ | 0 |
| R17 | `EXPO_PUBLIC_*` đọc tĩnh trong `env.ts` | Đ | Đ | 0 |
| R18 | Màu chỉ từ token (guard) | Đ | Đ | 0 |
| R19 | Biến thể Uniwind hợp lệ (guard) | Đ | Đ | 0 |
| R20 | Không `forwardRef`/`useContext` ngoài `components/ui` | Đ | Đ | 0 |
| R21 | Không hard-code kích thước/khoảng cách ngoài token | P | Inline style động (inset, %) là bắt buộc với Uniwind; 2 số cứng | 2 (S15) |
| R22 | Pressable có role/label, 48 dp | Đ (quét mọi `<Pressable` ngoài vendored: 0 thiếu role) | Đ | 0 |
| R23 | Text lỗi `selectable` | Đ (`ErrorState`, `Banner`, `FormField`) | Đ | 0 |
| R24 | Chuỗi hiển thị qua i18n | P | K: `errorMessage` đẩy `detail` tiếng Anh/`HTTP 500` ra UI | 1 gốc, ~20 chỗ render (S5) |
| R25 | en/vi cùng key | Đ (test) | Đ | 0 |
| R26 | Logic feature có test colocated (REVIEW.md) | P | P | 8 module thiếu (T1) |
| R27 | Tách shared khi feature thứ 2 cần, không trùng lặp | P | K: `GET /homes/current` có 2 cache | 1 (S8) |
| R28 | FlashList cho list dài | — (chưa có list dài) | Chat chưa ảo hoá | thiếu (T3) |
| R29 | React Compiler: không `useMemo` theo thói quen | P | K | 4 (X3) |
| R30 | Chỉ giữ package đang dùng / cài qua `expo install` | P | K: 5 dep không dùng | 5 (X1) |
| R31 | Reduced motion (DESIGN.md: về 0) | P (snackbar, tab bar) | P (Reanimated mặc định `ReduceMotion.System` lo phần còn lại) | 0 rõ ràng |
| R32 | Font Geist/Geist Mono cho số (DESIGN.md v2) | K | Hoãn có chủ ý (`src/global.css:99`) | thiếu (T4) |
| R33 | Doc, rule, skill đổi cùng nhau (AGENTS Doc maintenance) | K | K | 19 mục lỗi thời (mục 3) |

Tổng: **33 quy chuẩn**, 19 đạt trọn, 14 có vi phạm hoặc lệch.

## 2. Vi phạm chi tiết

### 2.1 Sai chuẩn (code làm sai hoặc trái doc)

| ID | Mức | Đường dẫn:dòng | Vấn đề | Đề xuất |
| --- | --- | --- | --- | --- |
| S1 | Cao | `src/screens/settings/home.tsx:53,303`; `src/screens/settings/notifications.tsx:39-40`; nguồn `src/stores/auth-store.ts:9`, `src/lib/session.ts:81` | Dữ liệu `/users/me` copy vào Zustand. Sau khi mở lại app, `bootstrapAuth` gọi `setSignedIn()` không có user → `user` null: `isMe` luôn false (nút xoá có thể hiện cho chính mình), `isGuest` luôn false (khách thấy và bấm được control ghi). Trái `rules/state.md` "query data is never store state" | Đọc `useMe()` (đã có `profileKeys.me`); bỏ `user` khỏi store hoặc chỉ giữ `id` cho `useSessionGate` |
| S2 | Cao | `src/screens/settings/home.tsx:180` | Bắt mã `last_owner`, backend không có mã này. Chủ nhà rời nhà nhận 403 `home_read_only` (`wattprint-fastapi/services/account/account_service/services/members.py:179`) → nhánh `home.leave.lastOwner` không bao giờ chạy | Map `home_read_only` + role owner sang `home.leave.lastOwner`, hoặc xin backend mã riêng (`owner_cannot_leave`) |
| S3 | TB | `src/features/auth/auth-error.ts:17-18` | So `error.detail === 'Inactive user'` (chuỗi tiếng Anh) và 409 theo status, trong khi backend có `inactive_user`, `email_taken` (`account_service/utils/exceptions.py:26,31`; `docs/system/auth/keycloak.md:44`) | Dùng `errorCode` cho cả hai |
| S4 | TB | `src/features/auth/hooks/use-account-action.ts:16` | Key literal `['profile','me']` thay key factory, vì ranh giới cấm import `features/profile` | Xem X-stack 3 |
| S5 | TB | `src/lib/errors.ts:74-77` → `src/components/states/error-state.tsx:19`, `src/screens/auth/demo-homes-sheet.tsx:72`, `src/screens/auth/sign-in.tsx:66`, `src/screens/settings/account.tsx:110`; `src/lib/auth-client.ts:63` | `errorMessage` trả `error.message` = `detail` tiếng Anh, `HTTP 500`, hoặc `Response does not match the schema (/path)`; người dùng tiếng Việt thấy tiếng Anh/kỹ thuật. `'Sign-in failed'` literal | Một bảng `code → i18n key` ở tầng hiển thị; mặc định `errors.generic` |
| S6 | TB | `src/features/profile/queries.ts:7-12`; `docs/data-fetching.md` (ngoại lệ profile) | `staleTime: 0` với lý do "màn này để kiểm FastAPI", nay `meQuery` dùng ở app header mọi tab và settings → refetch `/users/me` mỗi lần mount | Về mặc định 30 s hoặc dài hơn; cập nhật doc |
| S7 | TB | `src/features/household/hooks/use-set-active-home.ts:9-10`; key: `src/features/privacy/queries.ts:5-10`, `billing/queries.ts:8`, `plan/queries.ts`, `devices/queries.ts:8`, `copilot/queries.ts:7` | Server dùng `/homes/current` (home ngầm định), key không có home. Đổi nhà (accept invite, xem demo) chỉ set `householdKeys.home`; cache privacy `kept`/`aiHome` (và sau này billing/plan/devices) giữ dữ liệu nhà cũ tới khi stale | Gốc key chung `['home', homeId, ...]` hoặc invalidate theo prefix khi đổi nhà |
| S8 | Thấp-TB | `src/features/privacy/api.ts:43-44` vs `src/features/household/api.ts:30`; `src/screens/settings/privacy.tsx:65,69`; `src/features/privacy/hooks/use-privacy-actions.ts:27` | `GET /homes/current` có 2 cache trên cùng màn; `useSetAiDetail` chỉ cập nhật cache privacy | Cho privacy dùng `homeQuery` qua screen (compose ở `src/screens`) |
| S9 | Thấp | `src/screens/wappi/use-conversation-history.ts:1-40` | Logic cache của copilot (`setQueryData` trên `copilotKeys`) nằm ở `src/screens`; architecture.md: screens chỉ compose | Chuyển vào `features/copilot/hooks/` |
| S10 | Thấp | `src/app/(app)/_layout.tsx:12-20` | Route chạy `useQuery(homeQuery())` và quyết định render `NoHome` | Xem X-stack 1 |
| S11 | Thấp | `src/screens/settings/privacy.tsx:99,123` (`keep_days`, `ai_detail_effective`) vs `src/features/household/api.ts` (map sang view model) | DTO snake_case lọt lên UI ở privacy/notifications, household thì map: hai kiểu trong cùng repo | Chọn một: map trong `api.ts` |
| S12 | Thấp | `src/features/privacy/privacy-error.ts:6` | 403 map theo status; backend có `home_owner_required`, `home_read_only`, `demo_home_read_only` | Theo `code` |
| S13 | Thấp | `src/features/household/hooks/use-home-error.ts:5,24` | `Record<string,string>` + cast `as 'noHome.failed'` bỏ qua kiểm key i18n có type | Kiểu key là union của key i18n |
| S14 | Thấp | `src/i18n/locales/areas/noHome.en.json`, `noHome.vi.json` | Không kebab-case | Đổi tên hoặc ghi ngoại lệ |
| S15 | Thấp | `src/components/floating-tab-bar.tsx:41` (`40x40`), `src/components/detail-header.tsx:19` (`top + 8`) | Số cứng ngoài thang Tailwind | Lớp `size-10`; hằng có tên |
| S16 | Thấp | toàn `src/features/*` | Quy ước `features/<x>/screens/*-screen.tsx` và tên component có tiền tố feature (architecture.md:43) gần như không áp: 0 screen trong feature; `tier-ladder.tsx`, `widget-view.tsx`, `widget-charts.tsx` không tiền tố | Sửa doc cho khớp thực tế (khuyên) |

### 2.2 Thiếu (nên có mà chưa có)

| ID | Đường dẫn | Vấn đề |
| --- | --- | --- |
| T1 | `features/alerts/*`, `features/devices/*`, `features/plan/*`, `features/energy/queries.ts`, `features/privacy/api.ts`, `features/profile/api.ts`, `features/household/queries.ts`, `features/copilot/hooks/use-chat.ts` | 8 module logic không có test colocated (REVIEW.md "Should fix") |
| T2 | `features/{billing,energy,devices,alerts,plan,copilot}` | Vẫn mock, trong khi backend đã có `/billing/*`, `/energy/*`, `/insights/{alerts,plans,watches}`, `/copilot/conversations` (core, copilot service). Schema mock tự đặt (camelCase) không theo OpenAPI → sẽ phải viết lại khi nối (CLAUDE.md: "đọc openapi, không đoán") |
| T3 | `src/screens/wappi/workspace.tsx:122` | Chat render bằng `.map` trong ScrollView; skill digest đã định `inverted` list cho chat |
| T4 | `src/global.css:99` | DESIGN.md v2 yêu cầu Geist Mono cho mọi con số; chưa nạp font (hoãn có chủ ý, nên ghi backlog) |
| T5 | `src/lib/errors.ts` | Không có bảng `code → i18n` dùng chung; 4 feature tự làm 4 kiểu khác nhau (`useHomeErrorText` hook, `authErrorKey` trả null, `privacyErrorKey` có mặc định, `deleteAccountErrorKey`) |

### 2.3 Thừa (không nên có)

| ID | Đường dẫn | Vấn đề |
| --- | --- | --- |
| X1 | `package.json`: `@tanstack/react-form`, `@tanstack/react-pacer`, `@shopify/flash-list`, `@shopify/react-native-skia`, `victory-native` | 0 import trong `src`. Skia kéo theo workaround `CMAKE_POLICY_VERSION_MINIMUM` (AGENTS.md), pin victory 42 + mục README dài + backlog; Pacer là lý do giữ `react-dom` |
| X2 | `components/collapsing-scroll-view.tsx`, `components/device-icon.tsx`, `features/alerts/hooks/use-alert-mutations.ts` (+ `alerts/queries.ts` chỉ nó dùng), `features/energy/queries.ts`, `features/energy/hooks/use-chart-bar-color.ts`, `features/plan/hooks/use-plan-mutations.ts`, `features/household/mock-data.ts`, `billing/queries.ts:18` (`pastBillsQuery`) | Không có importer production (chỉ test). Code + test phải bảo trì mà không ai dùng |
| X3 | `src/screens/settings/home-edit-sheet.tsx:79,92`, `src/screens/settings/privacy.tsx:90,95` | `useMemo` dưới React Compiler (components.md §7) |
| X4 | `src/app/(app)/(tabs)/_layout.ios.tsx` | README: app chỉ Android; layout iOS không ai kiểm |
| X5 | `features/household/schemas.ts:5-13` (refine diện tích), schemas của 6 feature mock | Zod schema không bao giờ được parse (chỉ dùng làm type); refine phức tạp không chạy |
| X6 | `src/stores/mock-scenario-store.ts:16` | `setScenario` không được gọi ở đâu; `screens/wappi/index.tsx:22` đọc mock scenario trong màn thật |

## 3. Doc lỗi thời và tự mâu thuẫn

| ID | Chỗ | Mâu thuẫn |
| --- | --- | --- |
| D1 | `README.md` (Decisions, gluestack) "every `Button` size has at least `min-h-12`" | `src/skin/button.ts:24-25` là `min-h-10` + hitSlop; `docs/design-system.md:187` nói đúng |
| D2 | `README.md:198` Pacer "used only via `useDebouncedValue`"; `docs/data-fetching.md` "Search inputs: debounce with TanStack Pacer" | 0 chỗ dùng |
| D3 | `README.md:177-184`, `docs/design-system.md:350` "Energy chart (victory-native)", `wattprint-base/references/tooling.md:15` | Không dùng victory/Skia |
| D4 | `README.md` Structure | Liệt kê 6 component, 2 feature; thực tế 20 component, 11 feature |
| D5 | `AGENTS.md:80`, `docs/architecture.md:23,43`, `wattprint-base/references/architecture.md:21` | `features/<x>/screens/*-screen.tsx` không tồn tại |
| D6 | `docs/architecture.md` bảng Current features | household/privacy/notifications ghi "—" nhưng `src/screens/settings/*` dùng; energy/alerts/plan là code chết |
| D7 | `docs/data-fetching.md` (rule Auth, cuối) "FastAPI errors use `{detail}`" | Cùng doc, dòng 3: lỗi có `code`; backend `{detail, code, **extra}` (`libs/wattprint_common/exceptions.py:102`) |
| D8 | `docs/data-fetching.md` ngoại lệ profile `staleTime 0` | Lý do đã hết (S6) |
| D9 | `docs/design-system.md:312` "refresh lỗi khi có cache: banner, không phải state" | 6 màn dùng `ErrorState className="flex-none"`: `now/index.tsx:114`, `settings/account.tsx:129`, `settings/index.tsx:71`, `settings/notifications.tsx:109`, `settings/privacy.tsx:204`, `settings/home.tsx:292` |
| D10 | `docs/design-system.md:45` (outline Button dùng `border-border`) vs `:69`, `.claude/rules/ui.md` ("`border-border` chỉ cho divider"); `:46` nhắc `dark:bg-input/[0.045]` | Skin không còn cặp `dark:` |
| D11 | `docs/design-system.md:253,431`, `wattprint-base/SKILL.md:28` khuyên `CollapsingScrollView` cho tab | Component không màn nào dùng (X2) |
| D12 | `wattprint-base/SKILL.md:28` "Settings still native" | Settings dùng `DetailHeader`, `headerShown: false` |
| D13 | `README.md` (Wappi and sheets) "Route sheets use Expo Router `formSheet` (verified: `src/app/(app)/_layout.tsx`)" | File đó không có `formSheet` |
| D14 | `docs/components.md:138-139` ví dụ render prop FlashList, `form.Field` | Không dùng |
| D15 | `docs/design-system/DESIGN.md` "giảm chuyển động thì mọi thời lượng về 0" vs `docs/design-system.md` "reduced motion unverified" | Hai doc nói khác |
| D16 | `docs/performance.md:39` "memo props cho FlashList bằng `useCallback`/`useMemo`" vs `docs/components.md` §7 "không `useMemo` theo thói quen" | Cần câu ưu tiên |
| D17 | `src/features/energy/hooks/use-chart-bar-color.ts:5` comment "Skia takes a CSS colour" | Không còn Skia |
| D18 | `docs/client-state.md` bảng "homes of state" | Không nhắc `auth-store.user` là dữ liệu server (S1) |
| D19 | `docs/debt.md` | Chỉ ghi nợ UI; không ghi code chết X2, dep thừa X1 |

## 4. Xung đột stack vs kiến trúc (chủ dự án quyết)

| # | Xung đột | Bằng chứng | Phương án (không tự chọn) |
| --- | --- | --- | --- |
| 1 | Expo Router đặt guard và gate trong `_layout.tsx`, quy chuẩn nói `src/app` chỉ là route mỏng | `app/_layout.tsx` (Stack.Protected, session gate), `app/(app)/_layout.tsx:12` (useQuery + NoHome) | a) Ghi ngoại lệ: layout được giữ guard; b) đưa gate vào hook `src/hooks/use-home-gate.ts`, layout chỉ gọi |
| 2 | Tên file bắt buộc của Expo Router (`_layout`, `+not-found`, `(group)`) vs kebab-case | `src/app/**` | Ghi ngoại lệ trong AGENTS.md (hiện không ghi) |
| 3 | TanStack Query là cache toàn cục, nhưng ranh giới cấm feature import feature → không invalidate được key của feature khác | S4 (`['profile','me']` literal), S8 (2 cache `/homes/current`) | a) `src/lib/query-keys.ts` chứa key gốc dùng chung; b) cho phép import `features/<x>/queries.ts` (public API) từ feature khác; c) mọi invalidation chéo làm ở `src/screens` |
| 4 | Backend dùng `/homes/current` (home ngầm định trong token/header), key query không có home | S7 | a) Key gốc `['home', homeId, ...]` lấy id từ `homeQuery`; b) `queryClient.invalidateQueries()` toàn bộ khi đổi nhà |
| 5 | Uniwind không có giá trị runtime → inline `style` cho inset/phần trăm, trong khi rule "no inline-style" (`rules/ui.md`) mơ hồ | 15 chỗ `style={{...}}` động | Ghi rõ: inline style chỉ cho số runtime (inset, %, flexGrow) |
| 6 | React Compiler bật vs lời khuyên memo của FlashList v2 | D16 | Ưu tiên một bên, đo trên máy khi có list dài |
| 7 | Backend trả `detail` tiếng Anh; app 2 ngôn ngữ | S5, T5 | a) Mobile map mọi `code`; b) backend trả `detail` theo `Accept-Language` (text2sql đã trả tiếng Việt: `services/text2sql/text2sql_service/main.py:62`) |
| 8 | Mock-first với Zod schema tự đặt vs quy chuẩn "schema = DTO backend" | T2, X5 | a) Sinh schema từ OpenAPI khi nối; b) giữ schema mock nhưng đánh dấu `view model` |

## 5. Đối chiếu hợp đồng API backend

| Điểm | Backend | Mobile | Kết luận |
| --- | --- | --- | --- |
| Định dạng lỗi | `{detail, code, **extra}` (`libs/wattprint_common/exceptions.py:102`); 422 mặc định `{detail:[...]}` không `code` | `ApiError` giữ `body`, `errorCode()` đọc `body.code`, 422 list xử lý (`src/lib/http.ts:48-60`, `errors.ts:51`) | Khớp |
| 401 từ Envoy | `invalid_credentials`, có thể body không JSON | `http.ts:145` refresh theo status, body text không vỡ | Khớp |
| Auth | Bearer access token Keycloak RS256; guest refresh qua `/demo/guest/*` | `session.ts`, `auth-token.ts`, refresh single-flight, rotation | Khớp |
| Mã lỗi mobile dùng (17) | 16 có trong `account_service/utils/exceptions.py` | `last_owner` không tồn tại (S2) | 1 lệch |
| Mã backend có mà mobile so bằng status/text | `inactive_user`, `email_taken`, `home_owner_required`, `demo_home_read_only` | `auth-error.ts:17-18`, `privacy-error.ts:6` | 4 chỗ nên dùng code |
| Trùng tài nguyên | `GET /homes/current` | 2 cache (household, privacy) | S8 |

## 6. Tổng số

- Quy chuẩn kiểm: 33 (19 đạt trọn).
- Sai chuẩn: 16 phát hiện, khoảng 25 chỗ (2 cao: S1, S2).
- Thiếu: 5 (8 module chưa test; 6 domain còn mock dù backend có API).
- Thừa: 6 (5 dep không dùng; 8 module code chết; 4 `useMemo`).
- Doc lỗi thời/mâu thuẫn: 19.
- Xung đột stack cần quyết: 8.

Chưa kiểm: hành vi trên thiết bị, `npx expo-doctor`, `pnpm format:check`, `docs/superpowers/HANDOFF.md` và `docs/work/**` (hồ sơ lịch sử),
tính đúng của `tabular-nums` trên Uniwind, Envoy có chuyển nguyên body `/internal/authz` (403/409) cho client không.
