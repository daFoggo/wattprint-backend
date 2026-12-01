# Quyết định hướng NILM

Ngày 2026-12-02. Nguồn: [báo cáo](reports/NILM%20tự%20học%20hộ%20mới.md) và 6 ghi chú trong `research_notes/`. Người dùng giao quyền đề xuất; mọi ngưỡng là đề xuất.

**Hướng chính.** Học cách nối các lượt chạy của cùng một máy từ P+Q 1 Hz, không nhãn tại hộ, không học tên. Chấm ở ngày 1/3/7/14/21 trên ngày 22–42.

**Bước kế tiếp, duy nhất: E0.** 5 hộ ENERTALK (02, 06, 11, 15, 18), chưa huấn luyện mô hình. Chưa tải dữ liệu.

| Kết quả E0 trên 11 cặp thiết bị–hộ | Hành động |
|---|---|
| ≥7 cặp phủ ≥60% kWh và precision nối ≥0,80 tại recall 0,50 | Viết spec phương pháp |
| 5–6 cặp | Sửa bộ dò đúng một lần |
| ≤4 cặp | Dừng, chuyển sang bài đo giới hạn 15 s P → 15 Hz P+Q |

## Sửa so với báo cáo

Báo cáo khóa 17 hộ làm kiểm định. Dự án đã dùng ENERTALK H0 và H5 ([nilm-datasets](../../nilm-datasets.md)), nên hai hộ này không còn là hộ chưa xem. Tập khóa còn **15 hộ**. Các ngưỡng tính trên 17 hộ và 43 cặp (G0, G5) phải tính lại trước khi mở tập khóa.

## Chưa được tuyên bố

- Tính mới: đã đọc toàn văn Castangia 2024 và E&B 2026, phần đầu Pusceddu 2025; không bài nào phủ (a), (b), (c) ([novelty](papers/novelty.md)). Chưa quét Scopus/IEEE.
- Lợi ích của Q ở bài toán này, và mức phần cứng nào là đủ.
- Độ phủ chung của ENERTALK: số ngày hiện có là khoảng lịch.
- Mọi kết luận về Việt Nam hoặc điều hòa.
