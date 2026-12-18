# 4. Thiết kế kiểm thử hộp trắng

## 4.1. Đoạn mã được chọn

Mã thật, `members.py` dòng 61-68 (dịch vụ Account), thực hiện R2; rút gọn đối số dòng 67, phần ngoài ghi `...`, chú thích `# D1`, `# D2` do báo cáo thêm.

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

## 4.2. Kỹ thuật và tiêu chí kiểm thử

`tries` là hàng đợi các lần thử, cũ nhất ở đầu; `TRIES = 10`, `TRY_WINDOW_S = 900`. Kỹ thuật: kiểm thử nhánh/điều kiện. Tiêu chí: phủ cấp 4, tức mọi nhánh của D1, D2 và mọi điều kiện con của D1 (`tries` khác rỗng; lượt cũ nhất quá 900 giây).

## 4.3. Test Case

| Mục | TC-HT-01 | TC-HT-02 |
|---|---|---|
| Test Objective | Bỏ lượt quá 15 phút, cho thử tiếp | Chặn lần thử thứ 11 |
| Preconditions | Tài khoản có 1 lượt thử, cách 1000 giây | Tài khoản có 10 lượt thử, cũ nhất cách 600 giây |
| Input/Test Data | Mã `KHONGCO` (không tồn tại) | Mã `HOPLE` |
| Steps | S1, S2 (mục 3) | S1, S2 (mục 3) |
| Expected Output | `404 invite_invalid` (không bị chặn); `tries` còn 1 lượt mới | `429 invite_rate_limited`; `tries` vẫn 10 lượt |
| Nhánh đi qua | D1 đúng (1000 > 900) rồi sai (rỗng); D2 sai (0 < 10) | D1 sai (600 ≤ 900); D2 đúng (10 ≥ 10) |
| Điều kiện con D1 | Vòng 1: khác rỗng đúng, quá 900 giây đúng; vòng 2: khác rỗng sai (vế sau không xét) | Khác rỗng đúng, quá 900 giây sai |

Bảng 4.1. Test Case hộp trắng.

Hai ca phủ 4/4 nhánh của D1, D2 và 4/4 giá trị điều kiện con của D1: đạt phủ cấp 4.
