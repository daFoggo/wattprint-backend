# 4. Thiết kế kiểm thử hộp trắng

## 4.1. Đoạn mã được chọn

Mã thật, trích nguyên văn `members.py` dòng 61-68 của dịch vụ Account, phần thực hiện R2. Phần lược ghi `...`; chú thích `# D1`, `# D2` do báo cáo thêm.

```python
    ...  # R1: chặn khách demo
    user_id = user.id
    now = time.monotonic()
    tries = _tries[user_id]
    while tries and now - tries[0] > TRY_WINDOW_S:   # D1
        tries.popleft()
    if len(tries) >= TRIES:                           # D2
        raise InviteRateLimitedError(...)  # Retry-After: 900
    tries.append(now)
    ...  # tra mã, kiểm nhà đang xóa, ghi thành viên
```

## 4.2. Tiêu chí kiểm thử

`tries` là hàng đợi thời điểm các lần thử, cũ nhất ở đầu; `TRIES = 10`, `TRY_WINDOW_S = 900`. Tiêu chí: phủ cấp 4 cho hai điểm quyết định, tức 100 % nhánh của D1, D2 và 100 % điều kiện con của D1 (`tries` khác rỗng; lượt cũ nhất quá 900 giây).

## 4.3. Test Case

| Mục | TC-HT-01 | TC-HT-02 |
|---|---|---|
| Test Objective | Bỏ lượt quá 15 phút, cho thử tiếp | Chặn lần thử thứ 11 |
| Preconditions | D có 1 lượt, cách 1000 giây | E có 10 lượt, cũ nhất cách 600 s |
| Input/Test Data | D, mã ABCDEFGHJK (không có) | E, mã bất kỳ |
| Steps | S1, S2 như mục 3 | S1, S2 như mục 3 |
| Expected Output | `404 invite_invalid` (qua giới hạn); `tries` còn 1 lượt | `429 invite_rate_limited`; `tries` vẫn 10 lượt |
| Nhánh đi qua | D1 đúng (1000 > 900) rồi sai (rỗng); D2 sai (0 < 10) | D1 sai (600 ≤ 900); D2 đúng (10 ≥ 10) |

Bảng 4.1. Test Case hộp trắng.

Theo dòng "Nhánh đi qua", hai ca phủ 4/4 nhánh của D1, D2 và 4/4 giá trị điều kiện con của D1, đạt phủ cấp 4.
