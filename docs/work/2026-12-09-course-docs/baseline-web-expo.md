# Baseline Web (NX) và Expo (EX), 2026-12-09

Đo trước khi viết test mới của WEB-1b. Máy Windows, pnpm 11.25.0. Số liệu lấy từ đầu ra thật.

## NX (`wattprint-nextjs`)

| Lệnh | Kết quả | Thời gian |
| :--- | :--- | :--- |
| `pnpm check --force` (`turbo run lint typecheck test`, không cache) | exit 0, `Tasks: 17 successful, 17 total`, `Cached: 0 cached` | 28,96 s |
| `diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills` | không có khác biệt (so bằng PowerShell, 0 file lệch) | tức thì |
| `cmp apps/dashboard/i18n/routing.ts apps/web/i18n/routing.ts` | không có khác biệt (`fc`: no differences) | tức thì |

Test theo package (`pnpm -r test`, đã chạy lại: exit 0, khớp số trong `pnpm check`):

| Package | File | Test |
| :--- | ---: | ---: |
| dashboard | 56 | 300 |
| web | 5 | 20 |
| @workspace/auth | 7 | 34 |
| @workspace/ui | 4 | 10 |
| @workspace/ui-patterns | 0 | 0 |
| Tổng | 72 | 364 |

Sau WEB-1a (thêm 1 file, 2 test mẫu): dashboard 57 file, 302 test.

### Coverage gốc dashboard (`pnpm --filter dashboard test:coverage`, 5 s)

Phạm vi: `features/**/{math,schemas,actions,store,queries}.ts` + `lib/**`, loại `**/__tests__/**`; 34 file. Chưa đặt ngưỡng. Số đo này gồm cả 2 test mẫu của WEB-1a (không chạm file trong phạm vi nên không làm đổi số).

| Chỉ số | % | Chi tiết |
| :--- | ---: | :--- |
| Lines | 73,73 | 480/651 |
| Statements | 71,54 | 523/731 |
| Branches | 60,82 | 236/388 |
| Functions | 69,10 | 123/178 |

10 file thấp nhất theo lines (9 file ở 0%):

| File | Lines | Ghi chú |
| :--- | ---: | :--- |
| `lib/dal.ts` | 0% (0/23) | |
| `lib/http.ts` | 0% (0/22) | |
| `features/billing/queries.ts` | 0% (0/21) | |
| `features/insight/queries.ts` | 0% (0/16) | |
| `features/home/queries.ts` | 0% (0/15) | |
| `features/weather/queries.ts` | 0% (0/9) | |
| `features/weather/schemas.ts` | 0% (0/2) | |
| `lib/zod-config.ts` | 0% (0/1) | |
| `lib/auth.ts` | 0% (0/1) | |
| `features/copilot/actions.ts` | 54,54% (6/11) | |

Nhận xét: ngưỡng 50% lines đã đạt sẵn (73,73%). Số kéo xuống chủ yếu là các `queries.ts` và `lib/dal.ts`, `lib/http.ts` chưa có test.

### Hạ tầng test component (WEB-1a)

Cài vào `apps/dashboard` (devDependencies): `jsdom` ^31.0.1, `@testing-library/react` ^16.3.3, `@testing-library/user-event` ^14.6.14, `@vitest/coverage-v8` ^5.1.2 (vitest ^5.0.4). Không cài `@testing-library/jest-dom` (assert bằng `expect` thường). Môi trường mặc định `node`; component dùng `// @vitest-environment jsdom` đầu file.

Test mẫu: `apps/dashboard/features/insight/components/__tests__/watch-list.test.tsx` (WatchList, không thuộc Wappi provider), 2 test: trạng thái rỗng; bấm nút huỷ rồi bấm xác nhận bằng user-event, kiểm `cancel("w1")` gọi đúng một lần và không gọi trước khi xác nhận.

Lưu ý hạ tầng: jsdom thiếu `matchMedia`, `Element.animate`, `ResizeObserver`, `IntersectionObserver` mà Hairline (ConfirmAction, TextMorph, EmptyState) cần. Test mẫu tự stub bốn thứ này ở đầu file. WEB-1b nên đưa sang một file setup dùng chung (`setupFiles`) khi có từ 2 test component trở lên.

### Gặp phải

- `pnpm check` lần đầu sau khi thêm test mẫu lỗi typecheck (`Watch` timestamp là `number`, không phải `Date`); đã sửa, lần chạy cuối: exit 0, 17/17 task, 13 cached, 19 s.
- `AGENTS.md` ở NX đang sửa dở (do `next dev`/turbo ghi lại khối agent-rules), không đưa vào commit.

## EX (`wattprint-expo`), cây sạch (`git status` rỗng)

| Lệnh | Kết quả | Thời gian |
| :--- | :--- | :--- |
| `pnpm exec eslint . --max-warnings 0` | exit 0, không cảnh báo | 20 s |
| `pnpm exec tsc --noEmit` | exit 0 | 5 s |
| `pnpm exec jest --ci` | exit 0, `Test Suites: 101 passed, 101 total`, `Tests: 774 passed, 774 total`, `Snapshots: 0` | 11,4 s |

Jest in cảnh báo "A worker process has failed to exit gracefully" (test rò timer/handle), không làm hỏng suite.

