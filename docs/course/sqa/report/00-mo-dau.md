# Mở đầu

WattPrint là dự án cá nhân của em: một hệ thống giúp gia đình theo dõi điện năng, biết thiết bị nào tốn điện và tháng này phải trả bao nhiêu. Hệ thống gồm Backend FastAPI, Web Next.js và Mobile app Expo, đã có bộ test tự động chạy trên GitHub Actions.

Một nhà thường có nhiều người cùng xem số liệu, nên chủ nhà mời người thân vào nhà bằng mã mời. Trong báo cáo này, em chọn chức năng gia nhập nhà bằng mã mời để trình bày. Mã mời quyết định ai được xem số điện của cả nhà, và kết quả phụ thuộc vào năm điều kiện, nên em dùng nó cho cả kiểm thử hộp đen lẫn hộp trắng.

Báo cáo gồm sáu phần:

- Phần 1 giới thiệu Project và các kỹ thuật kiểm thử được dùng.
- Phần 2 phân tích chức năng và rủi ro chất lượng.
- Phần 3 trình bày quy trình, chiến lược và kế hoạch kiểm thử.
- Phần 4 thiết kế Test Case hộp đen bằng bảng quyết định, hộp trắng bằng kiểm thử đường cơ sở, và ghi kết quả chạy thật.
- Phần 5 đánh giá chất lượng và đề xuất cải tiến.
- Phần 6 là bảng phân công công việc.
