# Dọn bloat trong workspace WattPrint (2026-12-20)

Phạm vi: `wattprint-fastapi`, `wattprint-nextjs`, `wattprint-expo`. Không đụng `wattprint-promo`.
Mọi thao tác xoá đều qua `git rm` (đã stage, **chưa commit**), nên khôi phục được bằng `git restore --staged --worktree <path>`. Không xoá file untracked hay file bị ignore.

## Kết quả

| Repo | Đã xoá | Dung lượng giải phóng (working tree) |
| --- | --- | --- |
| wattprint-fastapi | 23 thư mục `docs/work/*` cũ (68 file) | 0,16 MB |
| wattprint-nextjs | 30 thư mục `docs/work/*` cũ (72 file) | 0,17 MB |
| wattprint-expo | 10 thư mục `docs/work/*` cũ (27 file) | 0,14 MB |
| **Tổng** | 63 thư mục, 167 file | **≈0,47 MB** |

Phần nặng thật của workspace (hàng GB) nằm ở file bị ignore và dữ liệu cá nhân, không thuộc quyền xoá của lượt này. Xem bảng cuối.

## Cách chọn thư mục work để xoá

1. Ứng viên: mọi `docs/work/<date>-<slug>/` trước 2026-12-17, trừ `wattprint-expo/docs/work/2026-12-11-expo-web-parity/`.
2. Với mỗi slug, `git grep --untracked` trong cả bốn repo (gồm cả promo, chỉ đọc) và grep `memory/*.md`.
3. Giữ thư mục nếu còn tham chiếu từ: docs chính, code/script, CLAUDE.md/AGENTS.md/README, memory, hoặc một thư mục work đang được giữ. Lặp tới khi ổn định (một thư mục giữ lại kéo theo những thư mục nó trỏ tới).
4. **Ngoại lệ có chủ ý:** `2026-12-02-docs-rebuild/audit/docs-inventory.{md,tsv}` và `paths-baseline.txt` là ảnh chụp danh sách mọi đường dẫn tại ngày 02/12. Chúng liệt kê đường dẫn chứ không dẫn link, nên không tính là tham chiếu. `docs/README.md` đã ghi rõ thư mục `work/` là lịch sử.
5. Không thư mục nào bị xoá chứa file untracked hoặc ignore.

### Đã xoá

- **fastapi:** `2026-11-23-demo-sign-in`, `2026-11-24-demo-guest`, `2026-11-24-nilm-datasets-and-detector`, `2026-11-25-demo-homes-debt`, `2026-11-25-sense-learning`, `2026-11-25-tariff-doc-and-eval`, `2026-11-25-wappi-polish`, `2026-11-26-wappi-quality`, `2026-11-30-soa-as-built`, `2026-12-02-soa-layout`, `2026-12-02-soa-m1`, `2026-12-02-soa-m4`, `2026-12-02-soa-target-audit`, `2026-12-03-ci-copilot-scope`, `2026-12-04-domain-request`, `2026-12-05-slow-call-timeouts`, `2026-12-09-voice-openrouter`, `2026-12-10-business-gaps`, `2026-12-10-copilot-outbound-prune`, `2026-12-10-voice-503`, `2026-12-10-voice-fallback`, `2026-12-11-core-test-fakes`, `2026-12-11-docs-refresh`.
- **nextjs:** `2026-11-20-copilot-widgets`, `2026-11-21-alert-settings`, `2026-11-21-alerts-v2`, `2026-11-22-alerts-v3`, `2026-11-23-debt-watch-status`, `2026-11-23-voice-wappi-chat-fixes`, `2026-11-24-demo-readiness`, `2026-11-24-device-cost-disclosure`, `2026-11-24-echo-shape`, `2026-11-24-forecast-tile-and-card-links`, `2026-11-24-plan-builder-compact`, `2026-11-24-plan-device-weather`, `2026-11-24-skeletons-and-nilm-accuracy`, `2026-11-24-statistics-money-tiles`, `2026-11-24-wappi-plan-handoff`, `2026-11-26-citation-order`, `2026-11-26-copilot-delete`, `2026-11-28-privacy-page`, `2026-12-04-account-privacy`, `2026-12-04-action-buttons`, `2026-12-04-ui-consistency`, `2026-12-05-consent-flash`, `2026-12-05-copilot-rewrite`, `2026-12-05-route-performance`, `2026-12-05-voice-body-limit`, `2026-12-09-ui-fixes-mic-plan-alerts`, `2026-12-09-voice-openrouter`, `2026-12-10-slide-builder`, `2026-12-10-web-slides`, `2026-12-11-forgot-password-404`.
- **expo:** `2026-12-08-design-docs-consolidation`, `2026-12-08-expo-redesign-auth`, `2026-12-08-floating-tab-bar`, `2026-12-11-docs-links-git`, `2026-12-11-ui-feedback`, `2026-12-12-dashboard-type`, `2026-12-12-screen-priority`, `2026-12-13-section-skeletons`, `2026-12-16-architecture-cleanup`, `2026-12-16-switch-alerts-polish`.

### Kiểm chứng

- `wattprint-expo`: `pnpm exec jest --ci tests/guards` → 11 suite, 325 test pass (gồm `docs-links.test.ts`, kiểm mọi link và đường dẫn trong docs).
- `wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/check_links.py` → 9 link hỏng, **không link nào trỏ vào thư mục đã xoá**. Tất cả có từ trước: link sang `course/sqa/README.md` (do chủ repo đang xoá `docs/course/sqa/`), link sang file đã đổi tên trong nextjs/expo, và 3 link trong skill vendored.
- Stage chỉ chứa `docs/work/...`. Các thay đổi chưa stage của chủ repo dưới `docs/course/sqa/` và `docs/course/soa/report/` giữ nguyên.

## Giữ lại có chủ ý

| Nhóm | Lý do |
| --- | --- |
| 51 thư mục work cũ còn lại | Còn tham chiếu. Ví dụ: `nilm-e0`, `nilm-limit`, `nilm-sequence` được script trong `services/core/scripts/` trỏ tới; `nextjs/2026-11-23-device-ai` được `detectors.py` trỏ tới; `soa-m5`, `soa-m6` được `docs/system/architecture/target.md` dẫn; `privacy-load-data`, `remove-old-provider` được `docs/eval/legal/**` dẫn; `nextjs/2026-12-10-slide-design-system` được `catalog.py`, `ds.py` dẫn; `docs-rebuild`, `course-docs`, `soa-m0..m7`, `final-readiness`, `agent-merge`, `landing-redesign`, `mobile-*`, `fe-logic-audit`, `codebase-standard` có trong memory. Expo: 6 thư mục 2026-12-11 được `expo-web-parity/status.md` hoặc `ux.md` dẫn. |
| `fastapi/docs/references/sense/frames/` (24 ảnh JPG, 5,1 MB, tracked) | CLAUDE.md gốc yêu cầu tham khảo `wattprint-fastapi/docs/references`. Đây là ảnh chụp màn hình app Sense (bên thứ ba). Đề xuất: giữ local, cân nhắc chuyển ra ngoài git nếu repo công khai. |
| `fastapi/docs/eval/legal/privacy/anh/` (9,5 MB) | Được `docs/eval/legal/privacy.md` dẫn. |
| Ảnh, slide, docx môn Web trong `nextjs/docs/course/` (30 MB) | Bài nộp đang dùng. `requirement-map.md` ghi báo cáo chưa nộp. Nhiều ảnh trong `img/frames/` do `frames.py` sinh nhưng cần ảnh chụp gốc để sinh lại, nên không xoá. `slides-catalog.pptx` (3,6 MB) sinh lại được bằng `catalog.py`, nhưng README gọi đây là deck tham khảo. |
| File `.html` trong `docs/**/diagrams/` | Là nguồn của sơ đồ (diagram-design), không phải bản xem trước trùng lặp. |
| `expo/docs/design-system/index.html`, `gallery.html` | Được `docs/design-system.md` và `DESIGN.md` dẫn. |
| `fastapi/docs/contest/**`, `docs/course/soa/**`, `docs/course/template/` | Nằm trong danh sách cấm xoá. |
| `dataset/archive.zip` (89 MB), `dataset/training/artifacts.zip` (31 MB) | Tracked nhưng thuộc `dataset/`: chỉ báo cáo. Đây là hai file tracked lớn nhất workspace. |
| Mọi thư mục work từ 2026-12-17 | Nằm trong danh sách cấm xoá. Riêng `nextjs/2026-12-17-wappi-actions` nặng 2,3 MB vì ảnh chụp. |

## Chờ chủ repo quyết định (untracked hoặc ignore)

| Đường dẫn | Dung lượng | Đề xuất |
| --- | --- | --- |
| `fastapi/dataset/external/` | 36 GB | Dữ liệu NILM gốc. Chuyển ra ổ ngoài nếu không còn huấn luyện. |
| `fastapi/dataset/CLEAN_REFIT_081116/` | 5,8 GB | Như trên. |
| `fastapi/dataset/CLEAN_House{2,5,101}.csv` | 955 MB | Như trên. |
| `fastapi/dataset/models/`, `research_v1/model`, `research_v2` (weights) | 60 MB | Giữ nếu còn dùng để so sánh kết quả. |
| `fastapi/backups/` | 377 MB | Bản sao lưu DB. Giữ hoặc chuyển ra ngoài repo. |
| `fastapi/docs/references/sense/ScreenRecording_10-24-2026 08-58-21_1.mp4` | 110 MB | Bản ghi màn hình riêng, đã ignore. 24 frame tracked đã đủ làm tham chiếu. Đề xuất chuyển ra ngoài repo. |
| `fastapi/docs/work/2026-12-02-nilm-self-discovery/papers/*.pdf,*.txt` | 5,7 MB | Bài báo bên thứ ba, đã ignore đúng. Giữ local. |
| `fastapi/docs/course/soa/report/bao-cao-nhom-06-soa-wattprint.pdf` | 1,4 MB | Bản PDF xuất ra, đã ignore. Giữ (báo cáo SOA đang làm). |
| `fastapi/docs/course/soa/report/img/*.png` (4 file untracked), `montage.py` | 2,8 MB thư mục img | Của lượt sửa báo cáo SOA đang chạy. Commit hoặc bỏ khi xong báo cáo. |
| `fastapi/.venv/` | 327 MB | Sinh lại bằng `uv sync`. |
| `fastapi/.ruff_cache`, `.pytest_cache`, `__pycache__` | ≈2,3 MB | Cache, xoá thoải mái. |
| `nextjs/node_modules/` (+ keycloak-theme 81 MB) | 960 MB + 81 MB | Sinh lại bằng `pnpm install`. |
| `nextjs/apps/dashboard/.next/` | 2,0 GB | Build cache, sinh lại bằng `pnpm build`/`dev`. Xoá khi không có dev server chạy. |
| `nextjs/apps/web/.next/` | 486 MB | Như trên. |
| `nextjs/.turbo/` | 236 MB | Cache Turborepo. Xoá an toàn. |
| `nextjs/apps/keycloak-theme/dist`, `dist_keycloak` | 4,8 MB | Build output. |
| `nextjs/docs/course/slides/final.pptx` | 1,3 MB | Đã ignore, sinh bằng `final.py`. |
| `nextjs/.claude/skills` và `.agents/skills` | 3,2 MB mỗi bản (tracked) | Hai bản trùng nhau, có `impeccable/scripts/data/font-index.json` 1 MB. Nên giữ một bản và dùng symlink hoặc sinh lại. Không phải docs nên không xoá. |
| `nextjs/docs/screenshots/`, `docs/work/2026-12-20-web-app-parity/` | 4,3 MB | Untracked, đang dùng. Commit khi xong. |
| `expo/node_modules/` | 13 GB | Phần lớn là `.cxx` build cache của Android trong node_modules. `pnpm install` lại sẽ gọn hơn. |
| `expo/android/` | 3,2 GB | Sinh bằng `expo prebuild`. Có cấu hình build, theo quy tắc không đụng. Chỉ nên xoá `android/app/.cxx` và `android/app/build` khi cần chỗ. |
| `expo/.expo/` | 23 MB | Cache Expo. |
| `expo/.tmp-shots/`, `.tmp-metro.log` | 0,9 MB | File tạm của lượt chụp màn hình. Xoá được. |
| `expo/docs/screenshots/` | 1,6 MB | Untracked, đang dùng. |

## Việc còn mở

- `fastapi/docs/README.md` vẫn link `course/sqa/README.md`. Chủ repo đang xoá thư mục `docs/course/sqa/`, nên lượt này không sửa index đó. Khi chốt xoá sqa, bỏ dòng link này.
- Chưa commit. Lệnh commit gợi ý cho từng repo: `git commit -m "docs: remove finished work folders"`.
