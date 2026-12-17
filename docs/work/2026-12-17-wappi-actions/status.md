# Trạng thái: Wappi thao tác trong app

Cập nhật: 2026-12-17. Chủ project giao toàn quyền triển khai đến khi xong triệt để (không chừa hạn chế, không bỏ ý hay vì muốn kết thúc sớm). Lane L. Commit local, không push.

## Phạm vi (mở rộng)

Cả ba giai đoạn trong `spec.md` đều làm: Phase 1, Phase 2 và Phase 3 (đề xuất chủ động, `tb_action`, check-in plan, đẩy `action_result`). Non-goals an toàn (D15, T3 tier) giữ nguyên vì là ràng buộc bảo mật, không phải ý hay bị bỏ.

## Đọc trước khi tiếp tục sau compact

`spec.md` → `plan.md` → `research.md` → `voice-reply-cases.md`. Ghi tiến độ vào bảng dưới.

## Tiến độ

| Task | Worker | Trạng thái | Commit |
|---|---|---|---|
| T1 contract | worker T1 | xong (contract: `libs/wattprint_common/wattprint_common/actions.py`, snapshot `contract.schema.json`, test `tests/contract/test_actions_contract.py`) | cd6cbf2 |
| T2 core dry_run | claude | xong | 112dac7 |
| T3 notification prefs internal | claude (sonnet) | xong | 3ac086d |
| T4 copilot | | chưa | |
| T5/T5b voice + phân loại | | chưa | |
| T6 Expo | | chưa | |
| T7 Next | | chưa | |
| T8 tích hợp + thiết bị | | chưa | |
| Phase 2 | | chưa | |
| Phase 3 | | chưa | |

## Quy ước worker

Mỗi worker một phạm vi file riêng. Chỉ `git add <đường dẫn của mình>` rồi `git commit` (nếu gặp `index.lock`, đợi vài giây rồi thử lại). Conventional commit, không attribution, không push. Chạy test chỉ file bị đụng; full suite 1 lần ở cuối giai đoạn. Báo cáo: lệnh đã chạy, kết quả, commit hash, phần chưa làm được và lý do.
