# M6: Text2SQL thôi đọc database của energy

Record: target.md mục 7.5 và 10 (M6). Source: lộ trình migration SOA.

- **Vấn đề:** text2sql đặt `app.copilot_token` rồi đọc view `copilot_ro` ngay trên database của energy; vì vậy chưa nói được "không service nào chạm database của service khác".
- **Kết quả:** text2sql trả lời từ bản đọc riêng trong PostgreSQL của nó, kéo từ energy qua HTTP; đường tạm `query_data/scope` bị bỏ; energy tắt thì vẫn trả lời bằng bản đã có.
- **Chạm tới:** wattprint-fastapi (energy, copilot, compose), wattprint-agent (text2sql). SQL của theo dõi tùy chỉnh vẫn chạy trên `copilot_ro` của energy.
- **Ràng buộc:** không rò dữ liệu giữa các nhà hay giữa mức `daily`/`hourly`; không xóa volume, database; dump trước khi đổi dữ liệu.

Duyệt: chủ repo ủy quyền ("tự quyết và làm tiếp", 2026-12-03).
