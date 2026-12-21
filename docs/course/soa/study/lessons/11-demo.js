/* Bài 11: the six demo steps with commands, expected result and what to say. */
WP.lesson({
  id: 'demo', n: 11, group: 'Bảo vệ', nav: 'Kịch bản demo', slides: [11], req: 'Demo 3,0 + lỗi 2,0 điểm',
  title: 'Sáu bước demo: lệnh, kết quả, câu nói',
  lead: 'Demo chiếm 5 trên 10 điểm bảo vệ. Mỗi bước dưới đây có lệnh, kết quả phải thấy và một câu giải thích. Chạy thử cả sáu bước trên máy trước buổi bảo vệ.',
  html: `
<h2>Hai cách trình bày</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Cách</th><th>Lệnh hoặc trang</th><th>Mất bao lâu</th><th>Khi nào dùng</th></tr></thead>
<tbody>
<tr><td><b>Phát lại bản ghi</b></td><td><a href="demo.html" target="_blank" rel="noopener">demo.html</a>: mỗi bước một màn hình gồm thiết lập, diễn biến thật, kết quả. Bấm <kbd>→</kbd> để sang bước</td><td>khoảng 3 phút cho cả 6 bước</td><td>Mặc định trên lớp: không phải chờ, không sợ máy chậm</td></tr>
<tr><td><b>Chạy thật</b></td><td><code>bash docs/course/soa/demo.sh</code> (Enter giữa các bước), hoặc chỉ vài bước, ví dụ <code>demo.sh 3 4</code></td><td>khoảng 2,5 phút chạy, chưa kể lúc nói</td><td>Khi thầy muốn thấy chạy thật: thường bước 3 (tắt account), khoảng 18 s</td></tr>
</tbody></table></div>
<p>Bản ghi lấy từ một lần chạy thật <code>demo.sh</code> trên Docker của máy nhóm. Muốn ghi lại thì chạy <code>bash docs/course/soa/demo-replay/record.sh</code>, sau đó <code>python docs/course/soa/demo-replay/build.py</code>.</p>

<h2>Trước khi vào phòng</h2>
<ul>
<li>Stack đã chạy, <code>smoke_up.sh</code> in <code>PASS</code>. Máy cần khoảng 8 GB RAM.</li>
<li>Mở sẵn terminal ở thư mục <code>wattprint-fastapi</code>, Postman với 4 collection, và trang RabbitMQ.</li>
<li>Mọi script lỗi tự bật lại container khi xong, kể cả khi bấm Ctrl+C.</li>
</ul>

<h2>1. Dựng stack</h2>
<div class="code" data-copy><div class="h"><span>bash</span></div><pre>docker compose up -d --wait
bash scripts/smoke_up.sh</pre></div>
<p><b>Thấy:</b> các dòng <code>ok</code> và <code>smoke: PASS</code>.</p>
<p><b>Nói:</b> "Một lệnh dựng 22 container, không cần .env. Script kiểm từng service healthy, đăng nhập khách demo và gọi Overview qua cổng."</p>

<h2>2. Luồng chính qua Envoy</h2>
<p>Mở <code>http://localhost:21093/api/v1/health</code>, rồi gọi <code>GET /energy/overview</code> bằng token khách demo (request đầu của collection energy).</p>
<p><b>Thấy:</b> 200 với số liệu nhà demo. Gọi <code>/docs</code> qua cổng nhận <span class="tag c4">404</span>.</p>
<p><b>Nói:</b> "Client chỉ biết một địa chỉ. Envoy kiểm JWT, hỏi account quyền, rồi chuyển tới energy."</p>

<h2>3. Tắt account</h2>
<div class="code" data-copy><div class="h"><span>bash</span></div><pre>bash docs/course/soa/api/fault_m7.sh account</pre></div>
<p><b>Thấy:</b> mọi route cần đăng nhập <span class="tag c503">503</span> trong khoảng 5 ms; route công khai vẫn <span class="tag ok">200</span>. Script tự bật account lại.</p>
<p><b>Nói:</b> "Fail-closed: cổng không hỏi được quyền thì chặn, không request nào lọt qua chưa kiểm."</p>
<p>Còn giờ thì chạy thêm <code>fault_m7.sh db</code>: chỉ route của energy lỗi, <code>/users/me</code> và <code>/notifications</code> vẫn 200.</p>

<h2>4. Treo energy, xem breaker</h2>
<div class="code" data-copy><div class="h"><span>bash</span></div><pre>bash docs/course/soa/api/fault_breaker.sh energy</pre></div>
<p><b>Thấy:</b> request 1 <span class="tag c504">504</span> 6,6 s, request 2 <span class="tag c504">504</span> 4,2 s, request 3–5 <span class="tag c503">503</span> 0 ms, sau unpause <span class="tag ok">200</span>. Phần bulkhead: 4 × 504 và 6 × 503.</p>
<p><b>Nói:</b> "Sau 5 lần thử hỏng, breaker mở và trả 503 ngay. Người dùng không phải chờ, energy không bị dồn thêm request." Chi tiết ở <a href="#service-client">bài 06</a>.</p>

<h2>5. Tin hỏng vào DLQ</h2>
<div class="code" data-copy><div class="h"><span>bash</span></div><pre>docker compose exec -T api sh -c 'cd services/core &amp;&amp; python -m scripts.demo_dlq'
docker compose exec -T api sh -c 'cd services/core &amp;&amp; python -m scripts.demo_dlq --cleanup'</pre></div>
<p><b>Thấy:</b> số lần giao tăng tới 6, tin sang <code>&lt;queue&gt;.dlq</code>, rồi <code>replay_dlq</code> đưa về queue. Luôn chạy <code>--cleanup</code> sau khi trình bày.</p>
<p><b>Nói:</b> "Quorum queue giao tối đa 6 lần rồi chuyển tin sang hàng đợi lỗi, các tin sau vẫn chạy."</p>

<h2>6. Chạy Postman</h2>
<div class="code" data-copy><div class="h"><span>bash · docs/course/soa/api/postman</span></div><pre>for s in account energy copilot notification; do
  npx newman run $s.postman_collection.json -e local.postman_environment.json --env-var demoSecret="$WATTPRINT_WEB_CLIENT_SECRET"
done</pre></div>
<p><b>Thấy:</b> 64 request, 96 assertion, 0 lỗi. Biến <code>WATTPRINT_WEB_CLIENT_SECRET</code> có giá trị demo sẵn trong <code>.env.example</code>; export trước khi chạy.</p>
<p><b>Nói:</b> "Có request cố ý sai quy tắc để thấy 4xx đúng code, ví dụ viewer ghi vào nhà nhận 403 home_read_only."</p>

<h2>Khi có sự cố</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Gặp</th><th>Làm</th></tr></thead>
<tbody>
<tr><td><code>smoke</code> báo demo homes lỗi</td><td>Seed chưa xong. Chờ 30 s rồi chạy lại smoke.</td></tr>
<tr><td><code>up --build</code> dừng ở <code>additional privileges requested</code></td><td>Build từng image: <code>docker build -f services/&lt;tên&gt;/Dockerfile -t wattprint-&lt;tên&gt; .</code></td></tr>
<tr><td>Container vừa bật lại chưa trả lời</td><td>Hồi phục mất 9,6 đến 11,6 s tới khi healthy. Đợi rồi gọi lại.</td></tr>
</tbody></table></div>
<p class="src">demo-runbook.md mục 1, 3, 4, 5, 6</p>
`,
  qa: [
    { q: 'Thầy bảo "tắt một service bất kỳ đi". Bạn chọn gì và nói gì?', a: '<p>Chọn <code>db</code> của energy (<code>fault_m7.sh db</code>): chỉ route của energy lỗi, account, notification, copilot vẫn 200. Đó là lợi ích khoanh vùng lỗi so với monolith, nơi tắt DB làm mọi route 500.</p>', who: 'Trang' },
    { q: 'Tắt RabbitMQ thì có mất cảnh báo không?', a: '<p>Không. Sự kiện nằm trong <code>tb_outbox</code> của energy, bật RabbitMQ lại thì vòng nền đẩy tiếp. Đo: outbox có 1 dòng khi tắt, 0 sau khi bật, đúng 1 thông báo.</p>', who: 'Giang' },
  ],
  quiz: [
    { q: 'Bước demo nào chứng minh fail-closed?', o: ['Dựng stack', 'Tắt account', 'Treo energy', 'Tin hỏng vào DLQ'], a: 1, why: 'Tắt account thì mọi route cần đăng nhập trả <b>503</b>.' },
    { q: 'Sau demo DLQ phải chạy gì?', o: ['Không gì', '<code>demo_dlq --cleanup</code>', '<code>docker compose down</code>', '<code>smoke_up.sh</code>'], a: 1, why: 'Dọn queue và binding tạm của bản demo.' },
  ],
});
