# E0: review R1 và cách sửa

Phán quyết R1: sửa 1 và 2. STOP đứng vững với mọi cách đọc (0/11 cặp qua, kể cả khi bỏ đối chứng chỉ có 1 cặp qua, dưới ngưỡng dừng 4). Ngưỡng, quy tắc quyết định và STOP không đổi; không chạy lại phân tích, báo cáo sinh lại từ `e0_cache/analysed.pkl` bằng `--from-cache`.

| # | Mức | Phát hiện | Sửa |
|---|---|---|---|
| 1 | Nên | Cổng Q qua sát ngưỡng và phụ thuộc cách chọn cấu hình, báo cáo viết như bằng chứng | Báo cáo nêu biên, trung vị precision so với cổng cặp, và hai cách chọn khác (loại cặp bị hủy: không qua; cùng cấu hình hai nhánh: qua nhờ phủ), sinh từ dữ liệu bằng `q_text`/`q_alternatives`. Kết luận đổi thành "qua về mặt kỹ thuật, không phải bằng chứng Q giúp ích"; giá trị `q_gate.pass` không đổi |
| 2 | Nên | Quy tắc dừng Q của spec chưa được thi hành | `require_q` chạy trước `summarize_arm`, thoát `SystemExit` nếu `q_present` sai; test `test_missing_q_stops_the_run_before_any_arm_is_summarised` |
| 3 | Nhỏ | `next(...)` trên manifest thiếu mục ném `StopIteration` | Có mặc định, ném `ValueError` để `main()` ghi hộ là thiếu; test |
| 4 | Nhỏ | Trung vị trễ làm tròn bằng `int()` (về 0) | `median_lag` làm tròn nửa ra xa 0; test với [-1, -2] cho -2. Không đổi kết quả: mọi trễ bằng 0 |

Ghi thêm (2026-12-02, từ phản biện R1 của ID-limit): `results.json` của E0 sinh lại bằng `--from-cache` không tính lại độ trễ đồng hồ. Trung vị độ trễ bằng 0 ở cả năm hộ dev (độ trễ lớn nhất theo ngày: 4 s ở hộ 11, 1 s ở hộ 18, 0 ở ba hộ còn lại), nên đổi cách làm tròn không đổi kết quả nào. Thay đổi này cũng ghi ở design-log của ID-limit, mục 23.
| 5 | Nhỏ | Mã dùng tổng ổ được chấm, spec ghi tổng mọi ổ | Ghi lệch vào "Areas of concern" của spec (đổi mã nhỏ hơn về dòng nhưng làm mã lệch với kết quả đã chạy, phải chạy lại 60 phút) |
| 6 | Nhỏ | Báo cáo thiếu mục "Báo thêm" | Thêm precision bộ dò theo hộ và cặp TV từ results.json; `--from-cache` sinh lại mà không đọc zip |
