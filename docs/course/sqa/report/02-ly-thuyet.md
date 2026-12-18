# 2. Cơ sở chọn kỹ thuật kiểm thử

## 2.1. Kỹ thuật hộp đen: bảng quyết định

Bảng quyết định (bảng hỗ trợ quyết định) đặt các điều kiện (nguyên nhân) và hành động (kết quả mong đợi) vào một ma trận; mỗi cột là một luật. Các bước: liệt kê điều kiện, tính số tổ hợp, rút bớt tổ hợp dư thừa, kiểm tra bao phủ, điền hành động; mỗi luật cho một Test Case. Kỹ thuật này hợp vì kết quả gia nhập do năm điều kiện R1-R5 cùng quyết định.

## 2.2. Kỹ thuật hộp trắng: phủ nhánh và điều kiện con

Thuộc kiểm thử luồng điều khiển. Phủ cấp 2 (phủ nhánh) yêu cầu mỗi điểm quyết định nhận cả TRUE và FALSE; phủ cấp 3 yêu cầu mỗi điều kiện con nhận cả hai giá trị; phủ cấp 4 đòi cả hai. Kỹ thuật này hợp với đoạn giới hạn lượt thử (R2) vì đoạn này có hai điểm quyết định, một là điều kiện ghép của vòng lặp.
