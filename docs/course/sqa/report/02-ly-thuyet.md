# 2. Cơ sở chọn kỹ thuật kiểm thử

Bảng 2.1 trình bày hai kỹ thuật theo cùng bốn ý để dễ so sánh.

| Ý | Hộp đen: bảng quyết định | Hộp trắng: nhánh và điều kiện con |
|---|---|---|
| Khái niệm | Bảng hỗ trợ quyết định: điều kiện (nguyên nhân) và hành động (kết quả) xếp thành ma trận, mỗi cột một luật. | Thuộc kiểm thử luồng điều khiển; Test Case được chọn để đi qua các nhánh và điều kiện trong mã. |
| Cách áp dụng | Liệt kê điều kiện, tính số tổ hợp, rút bớt, kiểm tra bao phủ, điền hành động. | Cấp 2 (phủ nhánh): mỗi điểm quyết định nhận cả TRUE và FALSE; cấp 3: mỗi điều kiện con nhận cả hai giá trị; cấp 4: cả hai. |
| Lý do chọn | Kết quả gia nhập do năm điều kiện C1-C5 (ứng với R1-R5) cùng quyết định. | Đoạn giới hạn lượt thử (R2) có hai điểm quyết định, một là điều kiện ghép. |
| Vận dụng | Mỗi Test Case dựng tổ hợp điều kiện của một luật; Expected Output là hành động của luật đó. | Chọn số lượt thử có sẵn để hai Test Case đi qua đủ nhánh và điều kiện con. |

Bảng 2.1. Hai kỹ thuật kiểm thử được chọn.
