# Review WEB-3, vong R1: cach xu ly (must=1 should=2 minor=2)

Repo wattprint-nextjs, commit cc0e506, 4e87fee, d66fada, f473dc4.

| # | Muc | Xu ly | Kiem chung |
| :--- | :--- | :--- | :--- |
| 1 | Must: "New reply" gia khi cuon len | Patch `chat-scroll.tsx` trong `packages/ui/hairline/patch.mjs`: `unread` chi dat khi distance() tang so voi lan truoc (ref `lastDistance`, cap nhat ca trong onScroll). Ghi vao bang Hairline patches. cc0e506 | `patch.test.mjs` 3/3 (do truoc khi ap); Chrome: hoi thoai 240 tin, 20 tick wheel len, nut van la "Xuong tin moi nhat", khong phai "New reply"; chunk phuc vu co `lastDistance`. Tin that den: chua thu |
| 2 | Should: anh Profiler | Doi pham vi sang Lighthouse mobile truoc/sau (69f4342 vs 4e87fee, ban production, 3 lan, trung vi). `docs/course/web/evidence/evidence.md` + `lighthouse-sign-in-runs.json`. f473dc4 | /sign-in: Perf 78 vs 78, LCP 5591 vs 5623 ms, TBT 94 vs 135 ms, CLS 0 vs 0 (trong nhieu). /dashboard/alerts?page=2 KHONG do duoc: cookie phien khach la HttpOnly, dang nhap khach la Server Action |
| 3 | Should: pager 375 px | Khong thu hep duoc cua so Chrome (innerWidth 1707); Lighthouse emulate 412 px. Kiem bang CSS: `flex justify-between gap-3`, 2 nut md + nhan, du ~300 px / 343 px. Ghi ro trong evidence.md la chua kiem bang mat | Thieu: anh 375 px |
| 4 | Minor: parsePage | `MAX_PAGE = 1_000_000`, `Math.min`; test `?page=100000000000000000000` va `9007199254740993` -> MAX_PAGE (do truoc, xanh sau). 4e87fee | vitest alert-page 4/4 |
| 5 | Minor: aria-label trung | Bo `aria-label={t("thread")}` va khoa `thread` trong messages en/vi (ChatScroll da la "Conversation"); bo `t` thua. 4e87fee | eslint sach |
| + | Them (Giang): thanh cuon Wappi | Wrapper `no-scrollbar` khong dung vi cuon o div ben trong. Patch chat-scroll: `[scrollbar-color:var(--border)_transparent] [scrollbar-width:thin]` (mau chat-history), bo `no-scrollbar` o wrapper; bang patch da cap nhat. d66fada `fix(copilot): slim the chat scrollbar` | Chrome (dark): scrollbarWidth thin, mau rgba(255,255,255,.1), wheel van cuon. Theme sang va panel thu nho chua xem bang mat |

`pnpm check`: 17/17 task xanh sau moi sua (coverage khong tut). Con lai: `AGENTS.md` sua do `next dev` (khong add).
