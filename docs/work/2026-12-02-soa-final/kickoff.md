# Kickoff prompt (dán vào session mới)

Đọc `docs/system/architecture/target.md` (kiến trúc đích chốt) và `docs/work/2026-12-02-soa-final/{spec,plan,research,review}.md`, rồi triển khai tự động đến hết, không chờ duyệt:

1. **Ưu tiên cao:** chuyển đổi theo mốc M0 → M7 (mục 10 của target.md). Sau mỗi bước chạy đủ bộ test, review theo sdlc, commit và push thẳng main.
2. **Song song, ưu tiên thấp hơn:** bài toán NILM theo `docs/eval/nilm/README.md` và memory nilm-research-goal, đến khi có giải pháp đạt chuẩn A* energy building. Khi cần tập trung thì dừng nhánh này.
3. **Xong nghĩa là không còn nợ:** mọi `shortcut:` và mục "điều chưa kiểm" (mục 12) được giải quyết hoặc ghi vào `docs/debt.md` kèm lý do; tài liệu, rule card, sơ đồ cập nhật cùng bước làm đổi chúng.

4. **Quy trình, bắt buộc cho vòng lặp:** sdlc (lane, R1 rồi R2/R3 có phạm vi, verify), ponytail mức ultra, superpowers (brainstorming, writing-plans, subagent-driven-development, test-driven-development, systematic-debugging, verification-before-completion, finishing-a-development-branch). Không dùng loop hay schedule: đây là mục tiêu, theo đuổi liên tục đến hết.

Ràng buộc: chỉ làm trên `main` của từng repo, không tạo nhánh; commit và push thẳng main.

Còn lại: không ký `lock.json`, không mở 15 nhà ENERTALK bị khóa, không khôi phục `requirement-soa.docx` / `requirement-web.pdf`, không thêm dòng attribution vào commit.
