# 2. Cơ sở chọn kỹ thuật kiểm thử

## 2.1. Kỹ thuật hộp đen: bảng quyết định

Theo bài giảng (mục 5.4), bảng quyết định (bảng hỗ trợ quyết định) đặt các điều kiện (nguyên nhân) và hành động (kết quả mong đợi) vào một ma trận; mỗi cột là một luật. Các bước: liệt kê điều kiện, tính số tổ hợp, rút bớt, kiểm tra bao phủ, điền hành động. Hợp vì kết quả gia nhập do năm điều kiện C1-C5 (ứng với R1-R5) cùng quyết định. Vận dụng: mỗi Test Case dựng tổ hợp điều kiện của một luật, Expected Output là hành động của luật đó.

## 2.2. Kỹ thuật hộp trắng: phủ nhánh và điều kiện con

Thuộc kiểm thử luồng điều khiển (bài giảng, mục 6.2). Phủ cấp 2 (phủ nhánh) yêu cầu mỗi điểm quyết định nhận cả TRUE và FALSE; phủ cấp 3 yêu cầu mỗi điều kiện con nhận cả hai giá trị; phủ cấp 4 đòi cả hai. Hợp với đoạn giới hạn lượt thử (R2): hai điểm quyết định, một là điều kiện ghép. Vận dụng: chọn số lượt thử sẵn có để hai Test Case đi qua đủ nhánh và điều kiện con.
