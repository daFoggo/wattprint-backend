/* Bài 00: what the defense grades, how the brief maps to lessons, how to use this site. */
WP.lesson({
  id: 'bat-dau', n: 0, group: 'Bắt đầu', nav: 'Bắt đầu ở đây',
  title: 'Ngày mai được chấm gì, và học trang này thế nào',
  lead: 'Trang này dạy lại toàn bộ phần kiến trúc của WattPrint theo đúng thứ tự slide. Mỗi bài có mô phỏng để xem dữ liệu đi thế nào, lời nói cho slide, câu vấn đáp và trắc nghiệm.',
  html: `
<h2><span class="h">#</span>Cách dùng trang</h2>
<div class="cols">
  <div class="card"><h4>Một bài một trang</h4><p>Danh sách bài ở bên trái. Mục lục "Trong bài này" ở bên phải, bấm để nhảy tới mục.</p></div>
  <div class="card"><h4>Mô phỏng</h4><p>Chọn kịch bản ở tab, bấm <b>Bắt đầu</b> rồi <b>Bước tiếp</b>, hoặc <b>Tự chạy</b> để xem liền một mạch. Mục <b>Tự thử</b> cho bạn tự gây lỗi.</p></div>
  <div class="card"><h4>Vấn đáp</h4><p>Tự trả lời thành tiếng rồi mới mở đáp án. Mỗi câu ghi ai trong nhóm trả lời chính.</p></div>
  <div class="card"><h4>Tiến độ</h4><p>Kết quả trắc nghiệm lưu trên trình duyệt này. Câu nào cũng bấm <b>Làm lại</b> được; bài 13 gom các câu sai và chưa làm.</p></div>
</div>
<div class="callout info"><span class="t">nguồn</span><p>Mọi số liệu lấy từ báo cáo (<code>docs/course/soa/report</code>), slide, <code>demo-runbook.md</code> và mã nguồn. Dòng "nguồn" dưới bảng cho biết lấy ở đâu, để bạn mở ra khi thầy hỏi.</p></div>

<h2><span class="h">#</span>Buổi bảo vệ chấm gì</h2>
<p>Phần bảo vệ chiếm 30% điểm học phần, chấm trên thang 10. Vấn đáp chấm <b>riêng từng người</b>, và đề ghi rõ: thành viên không giải thích được phần mình phụ trách bị trừ điểm.</p>
<div class="facts">
  <div><b>3,0</b><span>Demo chạy bằng một lệnh, luồng chính đúng</span></div>
  <div><b>2,0</b><span>Demo kịch bản lỗi: tắt một service, hệ thống phản ứng đúng</span></div>
  <div><b>3,0</b><span>Vấn đáp: giải thích thiết kế, mã, đánh đổi</span></div>
  <div><b>1,0</b><span>Kỹ năng trình bày</span></div>
  <div><b>1,0</b><span>Mã nguồn và kho Git</span></div>
</div>
<div class="callout"><span class="t">với Giang</span><p>Bạn nói slide 1 đến 3, nhưng là trưởng nhóm nên thầy có thể hỏi bất kỳ phần nào. Bạn trả lời chính cho <code>energy</code>, <code>copilot</code>, <code>text2sql</code>, ServiceClient và sự kiện RabbitMQ (slide 12, demo-runbook mục 7).</p></div>

<h2><span class="h">#</span>Đề bài nằm ở bài nào</h2>
<p>Mỗi yêu cầu của đề có một slide và một bài trên trang này. Khi thầy hỏi "yêu cầu X nhóm làm thế nào", bạn biết mở bài nào.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Yêu cầu của đề</th><th>Slide</th><th>Bài</th></tr></thead>
<tbody>
<tr><td>1. Bài toán, người dùng, ≥ 5 quy tắc nghiệp vụ</td><td>2, 6</td><td><a href="#nghiep-vu">01</a></td></tr>
<tr><td>2. Phân rã service, mỗi service mã và dữ liệu riêng</td><td>4</td><td><a href="#kien-truc">02</a></td></tr>
<tr><td>3. REST API, 4xx có nghĩa, OpenAPI</td><td>6</td><td><a href="#api">05</a></td></tr>
<tr><td>4. API Gateway, không chứa luật nghiệp vụ</td><td>5</td><td><a href="#gateway">03</a></td></tr>
<tr><td>5. Gọi giữa service có timeout, thử lại, 4xx khác 503/504; mỗi service có <code>GET /health</code>; địa chỉ lấy từ biến môi trường</td><td>7, 10, 11</td><td><a href="#service-client">06</a>, <a href="#thu-nghiem">09</a>, <a href="#trien-khai">10</a></td></tr>
<tr><td>6. Luồng nhiều bước có xử lý lỗi giữa chừng</td><td>8</td><td><a href="#saga">07</a></td></tr>
<tr><td>7. Dockerfile, một lệnh <code>docker compose up</code></td><td>11</td><td><a href="#trien-khai">10</a></td></tr>
<tr><td>8. Postman ≥ 10 request, thử ≥ 2 tình huống lỗi có số liệu</td><td>10, 11</td><td><a href="#thu-nghiem">09</a>, <a href="#trien-khai">10</a></td></tr>
<tr><td>Cộng 0,5: hàng đợi, consumer idempotent, DLQ</td><td>9</td><td><a href="#rabbitmq">08</a></td></tr>
<tr><td>Cộng 0,25: JWT tại gateway</td><td>5</td><td><a href="#jwt">04</a></td></tr>
<tr><td>Cộng 0,25: circuit breaker, bulkhead</td><td>7</td><td><a href="#service-client">06</a></td></tr>
<tr><td>Cộng 0,25: CI chạy test tự động</td><td>11</td><td><a href="#trien-khai">10</a></td></tr>
</tbody></table></div>

<div class="callout"><span class="t">nếu hỏi: đề cho tối đa 10 slide</span><p>Nội dung nằm ở slide 2 đến 11, đúng 10 slide. Slide 1 là bìa, slide 12 là lời cảm ơn.</p></div>

<h2><span class="h">#</span>Học theo thứ tự nào</h2>
<p>Bài kiểm tra đầu vào cho thấy bạn đã vững saga, outbox, fail-closed, 503 khác 504. Phần còn hổng nằm ở ba bài dưới, nên học kỹ ba bài này trước.</p>
<ol class="steps">
<li><div><b>03 API Gateway</b><p>Thứ tự bốn bộ lọc của Envoy và mã lỗi của từng bộ lọc.</p></div></li>
<li><div><b>06 ServiceClient</b><p>Vì sao chỉ thử lại GET, breaker đếm gì, bulkhead khác rate limit chỗ nào.</p></div></li>
<li><div><b>08 RabbitMQ</b><p>Exchange khác queue, at-least-once nghĩa là có thể trùng chứ không mất, DLQ.</p></div></li>
</ol>
<p>Sau đó đi lần lượt 01 đến 11, cuối cùng là <a href="#thuyet-trinh">12 Thuyết trình</a> để tập nói và <a href="#luyen-tap">13 Luyện tập</a> để làm lại các câu sai.</p>

`,
  quiz: [
    { q: 'Phần nào trong buổi bảo vệ chấm riêng từng người?', o: ['Demo luồng chính', 'Vấn đáp', 'Mã nguồn và kho Git', 'Demo kịch bản lỗi'], a: 1, why: 'Vấn đáp 3,0 điểm chấm riêng từng người. Ai không giải thích được phần mình phụ trách bị trừ điểm.' },
    { q: 'Demo kịch bản lỗi (2,0 điểm) cần cho thầy thấy gì?', o: ['Hệ thống không bao giờ lỗi', 'Tắt một service thì phần còn lại phản ứng đúng, có số liệu', 'Chạy được trên production', 'Postman không có request lỗi'], a: 1, why: 'Đề yêu cầu tắt một service và cho thấy hệ thống phản ứng đúng. Nhóm có ma trận lỗi ở slide 10 (bài 09) và ba bước lỗi trong demo (bài 11).' },
    { q: 'Thầy hỏi "circuit breaker nhóm làm ở đâu". Mở bài nào?', o: ['03 API Gateway', '06 ServiceClient', '08 RabbitMQ', '10 Triển khai'], a: 1, why: 'Breaker và bulkhead nằm trong <code>ServiceClient</code> (<code>http.py</code>), slide 7, bài 06.' },
  ],
});
