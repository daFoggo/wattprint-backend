Bạn là worker E. Việc: app mobile ở D:\Dev_Projects\project-wattprint\wattprint-expo đang không chạy được. Tìm nguyên nhân gốc và sửa.
Người dùng chưa mô tả triệu chứng: tự tái hiện (đọc README.md, AGENTS.md, .claude/sdlc.json; thử expo-doctor, typecheck, Metro bundle cho android, rồi chạy trên emulator/thiết bị nếu có; đọc log thật). Nếu cần backend thì đọc compose ở ..\wattprint-fastapi, không đổi cấu hình backend khi chưa hỏi.
Quy trình:
- Debug theo superpowers systematic-debugging: tái hiện, đọc lỗi thật, nêu nguyên nhân gốc, rồi mới sửa. Lỗi có logic thì viết test đỏ trước.
- ponytail: diff nhỏ nhất sửa được gốc, không refactor, không thêm tính năng.
- sdlc: tuân theo .claude/sdlc.json (pnpm, không sửa src/components/ui/**, không eas build). Verify cuối: pnpm format:check && pnpm check.
- Repo đang có thay đổi chưa commit (.claude/*, AGENTS.md, scripts/docs-links.test.ts): giữ nguyên, không revert. Không commit, không push, không xoá dữ liệu trên emulator, không in giá trị secret.
- Nếu đụng riskyPaths (auth, session, storage, env, app.config.ts) hoặc cần hành động của người dùng, hỏi coordinator bằng `ask`.
worker_done kèm: cách tái hiện và lỗi gốc nguyên văn, nguyên nhân, file đã sửa, kết quả verify, app đã chạy thật tới màn nào (nếu chưa chạy được thì nói rõ).
Placement: this machine (local), the user named it.
