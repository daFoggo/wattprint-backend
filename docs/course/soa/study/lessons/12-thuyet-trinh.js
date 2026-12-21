/* Bài 12: how to present: Giang's slides in full, the whole deck map, transitions. */
WP.lesson({
  id: 'thuyet-trinh', n: 12, group: 'Bảo vệ', nav: 'Thuyết trình 12 slide', slides: [1, 2, 3, 12], req: 'Trình bày 1,0 điểm',
  title: 'Nói 12 slide trong 10 phút',
  lead: 'Giang mở đầu với slide 1 đến 3. Bài này có lời nói đầy đủ cho slide 1 và 2, bản đồ cả 12 slide kèm câu chuyển, và chỗ ôn lời nói của slide 3 đến 11.',
  html: `
<h2>Bản đồ 12 slide</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Slide</th><th>Người nói</th><th>Thời gian</th><th>Câu chuyển sang slide sau</th><th>Ôn ở</th></tr></thead>
<tbody>
<tr><td>1 · Mở đầu</td><td>Giang</td><td>30 s</td><td>Em bắt đầu từ bài toán.</td><td>bài này</td></tr>
<tr><td>2 · Bài toán</td><td>Giang</td><td>1 phút</td><td>Để làm bốn việc này, nhóm dùng những công nghệ nào.</td><td>bài này, <a href="#nghiep-vu">01</a></td></tr>
<tr><td>3 · Tech stack</td><td>Giang</td><td>45 s</td><td>Các khối này ghép thành kiến trúc thế nào? Mời Hà.</td><td><a href="#kien-truc/say">02</a></td></tr>
<tr><td>4 · Kiến trúc</td><td>Hà</td><td>1 phút 15</td><td>Mọi request đều qua Envoy, nên em đi vào cổng trước.</td><td><a href="#kien-truc/say">02</a></td></tr>
<tr><td>5 · API Gateway</td><td>Hà</td><td>1 phút</td><td>Qua cổng rồi, service áp quy tắc nghiệp vụ thế nào?</td><td><a href="#gateway/say">03</a>, <a href="#jwt">04</a></td></tr>
<tr><td>6 · Thiết kế REST API</td><td>Hà</td><td>1 phút 30</td><td>Có quy tắc cần dữ liệu của service khác, nên các service phải gọi nhau.</td><td><a href="#api/say">05</a></td></tr>
<tr><td>7 · Gọi giữa service</td><td>Hà</td><td>1 phút 30</td><td>Có việc phải đi qua bốn nơi, ví dụ xóa tài khoản.</td><td><a href="#service-client/say">06</a></td></tr>
<tr><td>8 · Saga</td><td>Hà</td><td>1 phút 30</td><td>Có việc không cần chờ trả lời, chỉ cần báo cho service khác. Mời Trang.</td><td><a href="#saga/say">07</a></td></tr>
<tr><td>9 · RabbitMQ</td><td>Trang</td><td>1 phút 15</td><td>Thiết kế là vậy, giờ em tắt thật từng phần để kiểm.</td><td><a href="#rabbitmq/say">08</a></td></tr>
<tr><td>10 · Thử nghiệm lỗi</td><td>Trang</td><td>1 phút 15</td><td>Toàn bộ hệ thống chạy bằng một lệnh, và đó là phần demo.</td><td><a href="#thu-nghiem/say">09</a></td></tr>
<tr><td>11 · Triển khai, demo</td><td>Trang</td><td>45 s + demo</td><td>vào demo</td><td><a href="#trien-khai/say">10</a>, <a href="#demo">11</a></td></tr>
<tr><td>12 · Cảm ơn</td><td>Trang</td><td></td><td>nhận câu hỏi</td><td><a href="#luyen-tap">13</a></td></tr>
</tbody></table></div>
<p>Lời nói của slide 3 đến 11 nằm ở mục <b>Thuyết trình slide N</b> của bài tương ứng; bấm link ở cột cuối là nhảy thẳng tới đó. Phải nắm cả phần của Hà và Trang: thầy hỏi ai cũng được.</p>

<div class="callout"><span class="t">nếu hỏi: đề cho tối đa 10 slide</span><p>Nội dung là slide 2 đến 11, đúng 10 slide. Slide 1 là bìa, slide 12 là lời cảm ơn.</p></div>

<h2>Slide 1 · Mở đầu</h2>
<div class="say"><div class="h"><span>Slide 1 · khoảng 30 giây</span><span>người nói: Giang</span></div><div class="b">
<p>Em chào thầy và các bạn. Nhóm em làm WattPrint: hệ thống giúp một gia đình biết điện trong nhà đi vào thiết bị nào, tốn bao nhiêu tiền và nên làm gì.</p>
<p>Ở môn này nhóm trình bày phần backend: năm service sau một API gateway. Web và ứng dụng Android dùng chung backend đó.</p>
<p>Bài có ba đoạn: em nói bài toán và công nghệ; Hà nói kiến trúc và cách các service phối hợp; Trang trình bày sự kiện, kết quả thử nghiệm và demo.</p>
</div></div>

<h2>Slide 2 · Bài toán</h2>
<div class="say"><div class="h"><span>Slide 2 · khoảng 1 phút</span><span>người nói: Giang</span></div><div class="b">
<p><span class="cue">đọc ba cột trên</span> Hóa đơn và app EVN chỉ cho một con số tổng của cả nhà. Trong khi chỉ cần thấy số theo ngày, 45 nghìn hộ đã tự dùng ít điện hơn. Muốn biết từng thiết bị thì phải gắn ổ cắm đo cho từng máy, khoảng 10 điểm đo, 4 đến 10 triệu đồng.</p>
<p><span class="cue">chỉ thẻ xanh</span> WattPrint chỉ cần công tơ tổng. Phần mềm làm bốn việc: tách điện theo thiết bị bằng NILM, tức tách tải không cần gắn thiết bị đo riêng; tính tiền theo bậc giá EVN và dự báo cuối kỳ; cảnh báo khi có gì bất thường; và trợ lý Wappi để hỏi bằng chữ hoặc giọng nói.</p>
<p>Một nhà có nhiều người với quyền khác nhau: chủ nhà, thành viên, người xem. Các quyền đó thành quy tắc nghiệp vụ ở slide 6.</p>
</div></div>
<div class="callout"><span class="t">Nếu bị hỏi</span><p>"[1]" là nguồn: thí điểm hóa đơn ước tính theo ngày với 45.000 hộ (Ta, IGC, 2025). "[2]" là giá ổ cắm Tuya TC1 và Home Assistant Green. Đề yêu cầu 1 (bài toán, người dùng) nằm ở slide này.</p></div>

<h2>Slide 12 · Kết thúc và vấn đáp</h2>
<p>Trang nói câu cảm ơn. Khi vào vấn đáp, ai giữ service nào trả lời trước, người khác bổ sung:</p>
<div class="cols">
  <div class="card"><h4>Giang</h4><p>energy, copilot, text2sql, ServiceClient (<code>http.py</code>), sự kiện (<code>events.py</code>)</p></div>
  <div class="card"><h4>Hà</h4><p>account, gateway và JWT, saga xóa tài khoản</p></div>
  <div class="card"><h4>Trang</h4><p>notification, thiết kế API, thử nghiệm lỗi, triển khai</p></div>
</div>

<h2>Mẹo khi nói</h2>
<ul>
<li>Mỗi slide một ý chính. Nói ý đó trước, rồi mới chỉ số liệu.</li>
<li>Chỉ vào chỗ đang nói trên slide (các <span class="cue">gợi ý</span> trong lời nói).</li>
<li>Số liệu nói kèm nguồn: "đo ngày 18/12 bằng <code>fault_m7.sh</code>".</li>
<li>Không biết thì nói thật, rồi chỉ chỗ trong code hoặc báo cáo có câu trả lời.</li>
</ul>
`,
  qa: [
    { q: 'NILM là gì, nói trong một câu?', a: '<p>Non-intrusive load monitoring: từ số đo của một công tơ tổng, phần mềm ước tính điện của từng thiết bị, không cần gắn thiết bị đo riêng.</p>', who: 'Giang' },
    { q: 'Vì sao chọn Python và FastAPI?', a: '<p>Nhóm đã dùng FastAPI, Pydantic sinh OpenAPI từ code, và phần AI (PyTorch, LangGraph) cũng là Python nên một ngôn ngữ cho cả hệ thống.</p>', who: 'Giang' },
  ],
  quiz: [
    { q: 'Ai nói slide 7 (gọi giữa các service)?', o: ['Giang', 'Hà', 'Trang'], a: 1, why: 'Hà nói slide 4 đến 8. Giang 1 đến 3, Trang 9 đến 12.' },
    { q: 'Câu chuyển từ slide 3 sang slide 4 là gì?', o: ['Em bắt đầu từ bài toán', 'Các khối này ghép thành kiến trúc thế nào? Mời Hà', 'Mời Trang', 'Đó là phần demo'], a: 1, why: 'Giang kết slide 3 và trao lời cho Hà.' },
  ],
});
