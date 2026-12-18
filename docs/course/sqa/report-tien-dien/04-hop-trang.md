# 4. Thiết kế kiểm thử hộp trắng

## 4.1. Đoạn mã được chọn

Mã thật, trích hàm `_tier_split` trong `bill.py` dòng 40-45 của dịch vụ Core, giữ nguyên câu lệnh, chỉ bỏ thụt lề. Chú thích `# D0` đến `# D3` do báo cáo thêm.

```python
split = []
for t in sorted(tiers, key=lambda t: t.tier_no):        # D0
    top = kwh if t.to_kwh is None else min(kwh, t.to_kwh)  # D1, D2
    used = max(top - t.from_kwh, Decimal(0))                # D3
    split.append((t, used, _round(used * t.price_per_kwh)))
return split
```

## 4.2. Tiêu chí kiểm thử

`min` và `max` viết lại được thành `if/else`, ví dụ `top = kwh if kwh <= t.to_kwh else t.to_kwh`, nên có bốn điểm quyết định: D0 vòng `for` còn bậc; D1 `t.to_kwh is None` (bậc không có trần); D2 `kwh <= t.to_kwh` (chưa vượt trần bậc); D3 `top >= t.from_kwh` (bậc có kWh). Tiêu chí: phủ cấp 2, tức 8/8 nhánh. D0 đúng 5 lần rồi sai 1 lần ở mọi Test Case, nên chỉ cần xét D1-D3.

## 4.3. Test Case

| Mục | TC-HT-01 | TC-HT-02 |
|---|---|---|
| Test Objective | Kỳ dùng ít, dừng ở bậc 1 | Kỳ dùng nhiều, vào bậc 5 |
| Preconditions | Như mục 3 | Như mục 3 |
| Input/Test Data | 50 kWh | 750 kWh |
| Steps | S1, S2, S3 như mục 3 | S1, S2, S3 như mục 3 |
| Expected Output | kWh từng bậc 50, 0, 0, 0, 0; trước VAT 95.050 đ; tổng 102.654 đ | kWh từng bậc 100, 100, 200, 300, 50; trước VAT 2.226.800 đ; tổng 2.404.944 đ |
| Nhánh đi qua | D1 sai (bậc 1-4), đúng (bậc 5); D2 đúng (50 ≤ 100); D3 đúng (bậc 1), sai (bậc 2-5) | D1 sai, đúng; D2 sai (750 > 100); D3 đúng (cả 5 bậc) |

Bảng 4.1. Test Case hộp trắng.

Theo dòng "Nhánh đi qua", D1 và D3 nhận đủ hai giá trị ngay trong TC-HT-01; D2 cần TC-HT-02 để nhận FALSE. Cộng D0, hai ca phủ 8/8 nhánh, đạt phủ cấp 2.
