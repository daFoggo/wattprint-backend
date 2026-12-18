# 2. Cơ sở chọn kỹ thuật kiểm thử

## 2.1. Kỹ thuật hộp đen: bảng quyết định

Bảng quyết định liệt kê các điều kiện; mỗi cột (luật) là một tổ hợp giá trị điều kiện cùng kết quả hệ thống phải trả. Tổ hợp cho cùng kết quả được gộp bằng giá trị "không quan tâm" (–), và mỗi luật cho ít nhất một Test Case. Kỹ thuật này hợp vì kết quả gia nhập do năm điều kiện R1-R5 cùng quyết định. Mục 3 lập bảng 6 luật và chọn 3 luật cho Test Case.

## 2.2. Kỹ thuật hộp trắng: kiểm thử nhánh và điều kiện

Kiểm thử nhánh chọn dữ liệu để mỗi quyết định trong mã nhận cả giá trị đúng và sai; kiểm thử điều kiện yêu cầu thêm mỗi điều kiện con của biểu thức ghép nhận cả hai giá trị. Kỹ thuật này hợp với đoạn giới hạn lượt thử (R2) vì đoạn này có hai quyết định, một là điều kiện ghép của vòng lặp. Mục 4 dùng hai Test Case để phủ 100 % nhánh và điều kiện con.
