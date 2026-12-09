# Review WEB-1 / WEB-2 (R1)

Result: must=0, should=2, minor=4. All six fixed.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | should | `/dashboard/settings/members` had no sign-out smoke | Added to the route list in `apps/dashboard/e2e/smoke.spec.ts` (not run) |
| 2 | should | A late read of user A could land in user B's store; consents were not read again after a user change | One `AbortController` per history or consent read, all aborted on user change; late answers are dropped. `copilot-thread.tsx` effect depends on `consents === undefined`. Test: "drops a late answer of the previous user and aborts its request" |
| 3 | minor | `CopilotProvider` called `store.getState()` while rendering | Each setter read with `useStore(store, (s) => s.setX)`; `CopilotUser` does the same for `adoptUser`. Rule card and `docs/client-state.md` 5.3 now name `adoptUser` as accepted when the layout cannot await the session |
| 4 | minor | `home_has_members` link went to settings home | Points to `MEMBERS_PATH` |
| 5 | minor | `lib/dal.ts` comment named a function that does not exist (`requireHomePermission`) | Comment points to `can(home, ...)` after `getHome()` or `getMembersToManage` |
| 6 | minor | `reset()` and the `init` argument used only by tests | Removed both, with the `reset` test |
