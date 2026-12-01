# Kế hoạch thử nghiệm NILM hộ mới

1. Kiểm nguồn REFIT và mapping thiết bị chính thức. Đóng băng tập fit, validation, test và các phép đo. Standards: `.claude/rules/data.md`. Kiểm hộ trùng và nhãn thiếu.
2. Viết test trước cho ghép sự kiện, không băng qua gap, yêu cầu mẫu quan sát từ quá khứ và cân công suất. Xây công cụ nghiên cứu offline, dùng lại lưới 15 giây và logic cân công suất của worker. Standards: `.claude/rules/data.md`, `.claude/rules/tests.md`.
3. Chạy huấn luyện chung, so với model chưa thích nghi và fallback thực trên cùng ô dữ liệu. Ghi lệnh, phiên bản, số mẫu, từng hộ, giới hạn và verdict. Standards: `.claude/rules/data.md`.
4. Review độc lập và xác minh trước bàn giao. R1 đầy đủ và R2 theo các phát hiện có ảnh hưởng kết quả. Standards: `REVIEW.md`, `.claude/rules/tests.md`.
