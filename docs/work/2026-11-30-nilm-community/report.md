# Nhận diện thiết bị qua nhiều hộ, bắt đầu từ công tơ tổng

## Câu hỏi sản phẩm và câu hỏi nghiên cứu

Một hộ mới chỉ gửi tín hiệu tổng. Hệ thống có tự tìm ra một thiết bị đang lặp lại, duy trì cùng một ID qua những lần chạy sau, rồi dùng một xác nhận từ hộ khác để gọi đúng tên hay không? Khi bộ gia nhiệt của hai thiết bị tạo tín hiệu giống nhau, quyết định hữu ích có thể là giữ ID chưa tên, hoặc hỏi một câu có khả năng phân biệt hai cách giải thích. Chỉ số chính đề xuất là số thiết bị vật lý mới được gọi tên đúng trên mỗi hộ-tháng tại cùng ngân sách gán nhầm và xác minh.

Sense công bố việc quan sát nhiều lần, phân tích độ lớn, pha và tần số, cho phép gộp các thành phần của thiết bị, kết hợp phản hồi và smart plug. Họ mô tả lấy mẫu đến 1 MHz trên một số phần cứng, và một phương pháp chạy song song cho những tải có mẫu dài. Tài liệu công khai chưa đủ để suy ra chính xác kiến trúc, hàm mất mát hay cách cập nhật mô hình. [Nguyên lý đo](https://sense.com/utilities/technology/) · [Phát hiện](https://help.sense.com/hc/en-us/articles/115009732808-Devices-How-Sense-Detects-Devices-In-Your-Home) · [Các giai đoạn](https://help.sense.com/hc/en-us/articles/35377658948627-Understanding-Device-Detection-Stages-in-Sense) · [Phản hồi cộng đồng](https://sense.com/consumer-blog/training-sense/)

## Thử nghiệm đã chạy

REFIT, tối đa 14 ngày đầu theo thời gian thực của từng hộ. 14 hộ nguồn đóng góp ví dụ tổng đầu tiên khớp duy nhất với một sự kiện plug của từng lớp có dữ liệu. Đây là mô phỏng lạc quan về việc chọn lần xác minh. H8, H19, H21 đã được xem trong các vòng trước và chỉ dùng phát triển. Mô hình đối chứng không cần huấn luyện. Mỗi hộ nhận tự sinh các cặp cạnh từ P tổng 15 s, đếm theo nhóm công suất và thời lượng. Khi nhóm đóng lần thứ tư, lưu một đề xuất duy nhất, dùng khoảng cách giữa sự kiện thứ tư và thư viện nguồn. Tên được chấm bằng đa số tuyệt đối của tất cả lần lặp tiếp theo trong nhóm, cần nhãn công tơ phụ khớp hai cạnh theo quy tắc v3. Thiếu bằng chứng được ghi riêng. Nhóm không có lần thứ năm cũng nằm trong mẫu số số tên đã phát. Mỗi ID là một nhóm chữ ký, một thiết bị có thể bị tách thành nhiều ID.

| Hộ | Nhóm đạt 4 lần | Còn lặp sau lần 4 | Tên do thư viện gợi ý | Được ủng hộ / bị phản bác / thiếu bằng chứng |
|---|---:|---:|---:|---:|
| H8 | 174 | 135 | 57 | 0 / 0 / 57 |
| H19 | 107 | 83 | 37 | 0 / 0 / 37 |
| H21 | 257 | 198 | 84 | 0 / 1 / 83 |

Bốn phép xoay nhãn giữ nguyên số tên gợi ý, nhiều nhất có một tên được ủng hộ trên ba hộ. Dữ liệu chưa chứng minh lợi ích gọi tên từ chữ ký hai chiều. 177 trường hợp thiếu bằng chứng có thể gồm tải ngoài kênh đã đo, trùng tải, sai lệch ghép cạnh và đề xuất sai. Tỷ lệ chính xác thật trên 178 đề xuất chưa xác định.

Đối chứng chẩn đoán thêm sau khi xem kết quả: giữ nguyên thư viện nguồn, đưa vào chu kỳ tách sẵn của từng plug ở hộ nhận. Trong 34 nhóm có lần lặp sau đề xuất, bộ truy hồi phát 14 tên, đúng 7, sai 7 (H8: 3/5, H19: 2/4, H21: 2/5). Việc định danh còn nhầm ngay cả khi biết chu kỳ thuộc cùng một kênh. Hai chế độ có mẫu số khác nhau. Không dùng chênh lệch để suy ra hiệu ứng nhân quả hay mức trần của phép đo. [Kết quả chi tiết, gồm cả từng hộ đóng góp](results.json)

## Đặt cạnh công trình gần nhất

- FM4NILM đã thử tên thiết bị, mẫu kích hoạt từ hộ khác, loại lớp khỏi huấn luyện và mẫu đóng góp sai. Kết quả giữa các lớp khác nhau đáng kể. Đóng góp chỉ dựa trên vài mẫu để tìm một thiết bị đã được chỉ định sẽ trùng phần lớn phạm vi của preprint này. [FM4NILM, §6.4–6.5](https://arxiv.org/html/2609.23146v1)
- Học từ phản hồi người dùng đã được thử trên tín hiệu 1 phút. Chọn hộ để đặt cảm biến theo độ bất định cũng đã được benchmark. Muốn chứng minh lợi ích cộng đồng, phải đo tác động biên lên hộ nhận sau mỗi đóng góp và tính đủ số lần xác minh thất bại. [Fine-tuning through user interaction](https://doi.org/10.1016/j.apenergy.2025.125943) · [Benchmarking Active Learning for NILM](https://arxiv.org/abs/2411.15805)
- Đổi nền tiêu thụ khi train và buộc dự đoán nhất quán đã có trong FLAME. Có thể dùng làm đối chứng cho khả năng tách tải ra khỏi nền. NILMBench2026 cung cấp đối chứng về tổng quát giữa tòa nhà và độ phân giải. Xếp hạng cho mục tiêu disaggregation không cho biết hệ thống có tự phát hiện đúng thiết bị chưa khai báo. [FLAME, preprint](https://arxiv.org/abs/2609.18315) · [NILMBench2026](https://sustainability-lab.github.io/papers/2026/nilmbench2026_buildsys.pdf)

## Phương pháp đề xuất để kiểm định

1. Dùng hai cửa sổ quan sát song song. Cửa sổ ngắn lấy cạnh và transient khi phần cứng có đo. Cửa sổ dài tìm chuỗi trạng thái lặp, kể cả khi bỏ lỡ cạnh đầu. Với một máy giặt, cần mô tả trình tự lấy nước, quay, gia nhiệt. Giữ quan hệ giữa mẫu con và chu kỳ mẹ để tránh báo nhiều thiết bị. Ở 15 s chỉ dùng đặc trưng có thể đo thật.
2. Học chung một phép so sánh nhiều lần chạy. Trong huấn luyện, lấy vài lần chạy của cùng máy vật lý làm một nhóm, thay nền bằng phụ tải từ các hộ nguồn độc lập. Tạo cặp âm khó từ thiết bị khác có công suất và thời lượng gần bằng. Đích học là phần trình tự có thể tái tìm thấy khi đổi nền. Kiểm thử bằng các đợt thật về sau ở hộ khác. Đổi nền có thể tạo tổng phi thực, nên giữ nhánh chỉ dùng dữ liệu thật để đo tác dụng.
3. Khi một ứng viên lặp lại, so hai giả thuyết trên lần chạy tương lai: mẫu cộng đồng + phần dư, hoặc tải tương tự chưa biết + phần dư. Dùng cùng ngân sách độ phức tạp cho hai phần dư. So khả năng dự báo trước giờ phát hiện và trước khi mở nhãn. Hai bộ gia nhiệt thực sự tương đương trên P 15 s phải giữ được trạng thái chưa phân biệt. Tổng công suất được giải thích tốt là điều kiện cần, chưa đủ để suy ra danh tính.
4. Chọn phép xác minh phân biệt được hai giả thuyết còn lại. Ví dụ một chu kỳ plug có cả mô-tơ lẫn gia nhiệt phân biệt máy rửa bát với điện trở độc lập tốt hơn hàng chục cạnh 2 kW. Gửi mẫu đã xác minh cùng đơn vị đo, độ phân giải, nguồn xác minh, mã phiên bản và sự đồng ý của hộ. Đánh lại các ứng viên hộ khác bằng thư viện trước/sau đóng góp. Rút plug và chấm trên thời gian tương lai để tách nhận diện tự động khỏi đo trực tiếp.

## Thí nghiệm quyết định và tiêu chí bác bỏ

- Khóa riêng hộ huấn luyện, hộ chọn ngưỡng, hộ đóng góp mới và hộ nhận. Loại toàn bộ một lớp khỏi huấn luyện encoder, gồm cả dữ liệu tổng hợp có nhãn lớp ấy. Kiểm tra dữ liệu pretrain của các mô hình dùng so sánh. Nếu bộ pretrain đã chứa lớp đang kiểm tra, phải công bố mức độ chồng lấn.
- Chạy liên tục cả ngày âm tính và các tải ngoài danh mục. Lưu ID cùng thời điểm đề xuất trước khi xem kênh plug. Dùng đăng ký thiết bị vật lý/plug đủ phủ để chấm gộp sai và tách giả. Chấm riêng phát hiện mẫu chưa biết, gọi tên sau đóng góp đầu tiên, năng lượng và thời gian đến phát hiện. Trường hợp không thể xác minh phải có mẫu số và khoảng giới hạn tốt nhất/xấu nhất.
- So cùng dữ liệu và ngân sách: thư viện trống, chữ ký hai chiều, DTW trên chu kỳ, mẫu sai tráo trong nhóm tải tương tự, chọn xác minh ngẫu nhiên, mô hình đề xuất. Giữ riêng đối chứng được cấp đúng tên thiết bị để lượng hóa lợi thế từ việc biết trước mục tiêu. Tắt từng thành phần chuỗi dài, huấn luyện đổi nền, phản hồi, và phương án tải chưa biết.
- Trước khi mở tập xác nhận, định ngân sách cảnh báo sai, số truy vấn và thời gian quan sát theo nhu cầu sản phẩm. So cặp trên cùng hộ nhận, báo khoảng bất định theo hộ, kết quả theo thiết bị, độ trễ và chi phí cảm biến. Nếu đóng góp thật không tăng số thiết bị đúng ở cùng ngân sách so với mẫu sai/DTW, giả thuyết về giá trị cộng đồng chưa đạt. Nếu phương pháp chỉ tốt ở chu kỳ plug tách sẵn, quay lại bước tìm ứng viên.
- Nhánh cảm biến dùng cùng chu kỳ đo gốc và hạ mẫu có kiểm soát. So P 15 s, P 1 s, P/Q thật theo pha, và đặc trưng waveform nếu có. Cùng hộ, cùng tải, cùng thời gian và cùng nhãn. FIRED thích hợp chẩn đoán cơ chế trong một hộ. PLAID/WHITED có thể dùng học dạng sóng nguồn sau khi tách định danh máy vật lý. Điểm phân loại trên clip cắt sẵn chưa chứng minh khả năng hoạt động liên tục ở hộ mới.

Chưa có số liệu chứng minh phương pháp đề xuất thắng, hay đủ chất lượng công bố ở một venue cụ thể. Ưu tiên thí nghiệm theo thứ tự xác minh danh tính của các nhóm lặp, kiểm tra lợi ích chéo hộ, rồi mới mở rộng huấn luyện. Không cần tải thêm dữ liệu cho phép thử đối chứng đã chạy.

## Chạy lại

Từ thư mục gốc của wattprint-fastapi, dùng môi trường Python nghiên cứu hiện có:

    python -m scripts.nilm_community dataset/CLEAN_REFIT_081116 docs/work/2026-11-30-nilm-community/results.json

41 test NILM trong bảy module đã đạt. Ruff check và format đạt trong môi trường nghiên cứu. Hook mặc định chọn Python 3.15 và dừng ở bước build PyYAML do thiếu MSVC.

## Kết quả vòng tiếp theo

**Truy hồi trọn đoạn hoạt động từ hộ khác.** 46 ví dụ từ kênh thiết bị đơn ở 14 hộ nguồn REFIT (tối đa một đoạn mỗi hộ và lớp có dữ liệu). Đối chứng thay mỗi đoạn bằng hình chữ nhật cùng thời lượng và năng lượng. Hai nhánh dùng chung mẫu số sai số của đoạn đo. Các nhánh đều xếp hạng trên toàn cửa sổ 14 ngày, không dùng cho cảnh báo tức thời. Một đoạn vượt ngưỡng có thể chỉ là một giai đoạn gia nhiệt của chương trình giặt. Trong sáu hộ Plegma đủ điều kiện chấm tủ lạnh, Energy F1 trung vị là 0,0013 so với 0,0002 của đối chứng, recall cao nhất 0,012. Trong hai hộ đủ điều kiện chấm máy giặt, trung vị giảm từ 0,0558 xuống 0,0003. Không đạt cổng pilot. Đây là kết quả cho mẫu cố định, giả định nền hằng trong một đoạn, và bộ phân bổ không cho phép hai tải đồng thời. [Kết quả REFIT và Plegma](trace-results.json)

**Ứng viên chưa tên theo pha.** Với ECO, ngày 1 sinh các ứng viên từ lần tăng/giảm công suất tương đương trên cùng một pha. Ứng viên có ít nhất bốn chu kỳ, xếp hạng bằng số chu kỳ và độ đều của thời lượng. Khoảng tìm kiếm 40–400 W đã chứa kiến thức về tải lạnh. Dùng công tơ phụ để chấm trên ngày 2–5. Tracker gán lại năng lượng sau khi thấy cạnh tắt, có thể muộn một giờ, và bắt đầu lại ở đầu ngày. Nhánh đối chứng chạy cùng thuật toán trên P tổng. Nhánh có xác minh được chọn ứng viên bằng toàn bộ nhãn ngày 1.

| ECO | P tổng, Energy F1 | Theo pha, Energy F1 | Theo pha, precision / recall | Theo pha + plug ngày 1, Energy F1 |
|---|---:|---:|---:|---:|
| H1 | 0,24 | 0,07 | 0,71 / 0,06 | 0,09 |
| H2 | 0,47 | 0,48 | 0,98 / 0,42 | 0,48 |
| H3 | 0,65 | 0,71 | 0,97 / 0,81 | 0,71 |
| H4 | 0,18 | 0,19 | 1,00 / 0,23 | 0,19 |
| H5 | 0,25 | 0,29 | 0,40 / 0,31 | 0,38 |
| H6 | 0,76 | 0,79 | 0,95 / 0,84 | 0,86 |

H3 chỉ có 91,7% mẫu kiểm tra hợp lệ, dưới yêu cầu 95%. H4 có nhãn ON suốt khoảng chấm. H1–4 có nhãn gộp nhiều kênh làm lạnh. ID ứng viên chưa phải ID vật lý được xác minh. So với năng lượng của cả nhóm sẽ phạt ứng viên chỉ bám được một máy. H6 là trường hợp sáng nhất với một kênh làm lạnh. Việc thêm thông tin pha cải thiện Energy F1 ở năm hộ, giảm ở H1. Số hộ và số lớp quá nhỏ để kết luận về phần cứng triển khai.

**Kiểm tra lợi ích cộng đồng.** Chỉ H6 đủ điều kiện góp mẫu sau ngày 1. Không ứng viên nào ở năm hộ nhận nằm trong miền tương đồng khóa trước theo công suất, thời lượng và chu kỳ. H6 không còn hộ nguồn sau khi loại chính nó. Cả sáu nhánh truy hồi đều từ chối đặt tên. Cơ chế chưa chứng minh được lợi ích cộng đồng. [Kết quả từng hộ và từng nhánh](phase-results.json)

**Ngân sách xác minh nhỏ.** Cho tối đa bốn câu hỏi ON/OFF ở ngày 2, mô phỏng câu trả lời bằng plug. Chọn thời điểm các ứng viên bất đồng rồi đo trên ngày 3–5. Energy F1 H6 tăng 0,78 lên 0,85 sau hai câu, nhưng H2 giảm 0,51 xuống 0,41 và H5 giảm 0,28 xuống 0,10. Hỏi đúng trạng thái nhóm tại một thời điểm chưa đủ xác minh được danh tính một chu kỳ. Những số này giả định có thể hỏi lại sau khi tracker đã quan sát cạnh tắt và người trả lời biết trạng thái đúng. Đối chứng gồm lịch cố định, không hỏi và một ngày plug đầy đủ trong JSON.

**Quyết định.** Giữ nhánh phát hiện ứng viên trong hộ làm đối chứng cho tải lặp đều. Bước có khả năng tạo khác biệt là liên kết nhiều chu kỳ của cùng một máy qua nền khác nhau và kiểm chứng đúng máy bằng một đoạn plug đồng bộ, trong đó có cả tình huống hai máy hoạt động đồng thời. Chỉ số quyết định vẫn là số thiết bị vật lý gọi tên đúng trên hộ mới với cùng số lần xác minh và cùng mức báo sai. Kết quả trên sáu hộ ECO đã dùng phát triển và Plegma từng được xem không phải bằng chứng SOTA.

Để tái lập hai phép thử mới, dùng dữ liệu đã có trong môi trường WattPrint:

    python -m scripts.nilm_trace_probe dataset/CLEAN_REFIT_081116 <plegma-clean-root> docs/work/2026-11-30-nilm-community/trace-results.json
    python -m scripts.nilm_phase_tracks <eco-frozen-root> docs/work/2026-11-30-nilm-community/phase-results.json

Rà soát độc lập dẫn đến loại kênh nguồn gộp khỏi thư viện, sửa chuẩn hóa sai số chung cho hai nhánh truy hồi, và ghi rõ độ trễ của tracker. Sau các thay đổi, 46 test nghiên cứu qua, Ruff check và format qua trên môi trường đã khóa. Không tải bộ dữ liệu mới.
