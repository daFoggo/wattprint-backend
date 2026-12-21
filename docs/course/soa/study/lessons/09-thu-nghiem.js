/* Bài 09: thử nghiệm lỗi. Every number comes from docs/course/soa/api/fault-results.md (18/12/2026 table of
 * fault_m7.sh through Envoy, 10 samples per cell, median; 02/12 K1-K6 for the single-API "before"; 03/12 for SMTP
 * and the Keycloak saga). A cell that was not measured says "không đo"; nothing is invented. */
{
  const ND = ['không đo'];
  const R = [ // route, what answers, goes through ext_authz, serving node
    { p: 'GET /health', who: 'energy · công khai', auth: false, n: 'e' },
    { p: 'GET /homes/provinces', who: 'energy · công khai', auth: false, n: 'e' },
    { p: 'GET /energy/overview', who: 'energy', auth: true, n: 'e' },
    { p: 'GET /users/me', who: 'account', auth: true, n: 'a' },
    { p: 'GET /notifications', who: 'notification', auth: true, n: 'n' },
    { p: 'GET /copilot/conversations', who: 'copilot', auth: true, n: 'c' },
  ];
  // [code, median time] per route, after the split (fault_m7.sh, 18/12/2026, Bảng 5.2)
  const AFTER = {
    a: [['200', '0,009 s'], ['200', '0,011 s'], ['503', '0,005 s'], ['503', '0,005 s'], ['503', '0,005 s'], ['503', '0,005 s']],
    db: [['504', '2,006 s'], ['504×6 · 503×4', '5,003 s'], ['503', '3,892 s'], ['200', '0,021 s'], ['200', '0,023 s'], ['200', '0,422 s']],
    e: [['503', '0,005 s'], ['503', '0,005 s'], ['503', '0,019 s'], ['200', '0,022 s'], ['200', '0,023 s'], ['200', '0,276 s']],
    cdb: [['200', '0,009 s'], ['200', '0,010 s'], ['200', '0,051 s'], ['200', '0,021 s'], ['200', '0,022 s'], ['503', '3,891 s']],
    t2s: [['200', '0,010 s'], ['200', '0,011 s'], ['200', '0,059 s'], ['200', '0,022 s'], ['200', '0,022 s'], ['200', '0,032 s']],
  };
  // single API, 02/12/2026 (K6 db stop, K1 text2sql stop); null = not measured
  const BEFORE = {
    db: [['500', '3,932 s'], ['500', '3,906 s'], ['500', '3,937 s'], ['500', '3,869 s'], null, null],
    t2s: [null, null, ['200', '0,021 s'], null, null, null],
  };
  const PARTS = {
    a: { node: 'a', label: 'account', note: 'Mọi route cần đăng nhập trả 503 trong 5 ms: <code>ext_authz</code> không có câu trả lời nên Envoy từ chối (fail-closed). Route công khai vẫn 200. Đây là cái giá của việc để <code>account</code> quyết định quyền.' },
    db: { node: 'edb', label: 'DB của energy', note: 'Chỉ route của energy lỗi: 503 <code>database_unavailable</code> sau khoảng 3,9 s. Route 2 s và 5 s hết giờ trước nên Envoy trả 504. account, notification, copilot vẫn 200. Bản một API (02/12): mọi route kể cả <code>/users/me</code> trả 500 văn bản thuần sau 3,9 s.' },
    e: { node: 'e', label: 'energy', note: 'Chỉ route của energy lỗi: 503 trong 5 đến 19 ms. Danh sách hội thoại của copilot vẫn mở được. text2sql vẫn trả lời câu hỏi dữ liệu (200, 23,0 s) vì nó đọc bản sao riêng.' },
    cdb: { node: 'cdb', label: 'copilot-db', note: 'Chỉ <code>/copilot/conversations</code> lỗi: 503 sau 3,9 s. Các service khác không bị ảnh hưởng.' },
    t2s: { node: 't', label: 'text2sql', note: 'Không route nào qua cổng bị lỗi. Khi text2sql dừng, công cụ <code>query_data</code> báo lỗi và Wappi trả lời bằng công cụ còn lại. Khi nó treo, công cụ chờ đúng 120 s (đo 02/12, K2) rồi Wappi vẫn trả lời; <code>energy/overview</code> vẫn 200 trung vị 0,019 s.' },
    mq: { node: 'mq', label: 'RabbitMQ', note: 'Không route nào lỗi. Cảnh báo mở trong lúc broker tắt: sự kiện nằm ở <code>tb_outbox</code> (1 dòng chưa phát). Bật lại thì phát đi, <code>notification</code> có đúng 1 dòng, không trùng (18/12). Thời gian từng route: không đo.' },
    n: { node: 'n', label: 'notification', note: 'Không route nào lỗi trong phép đo. Cảnh báo mở lúc notification tắt: queue <code>notification.alerts</code> giữ 1 tin, các DLQ đều 0. Bật lại có đúng 1 dòng, không trùng (18/12). Thời gian từng route: không đo.' },
    smtp: { node: 'smtp', label: 'SMTP', note: 'Đo 03/12: <code>POST /notifications/test</code> trả 202 sau 0,05 s, dòng ở <code>PENDING</code> với <code>attempts=1</code>, mọi route khác 200. Bật lại thì <code>SENT</code> ở lần thử lại đầu (1 phút sau). Không đo lại ngày 18/12 vì máy đo dùng SMTP ngoài. Bản một API (theo mã, không đo): thư gửi trong giao dịch, giữ khóa dòng tới 20 s.' },
    kc: { node: 'kc', label: 'Keycloak', note: 'Đã đăng nhập thì vẫn dùng được, vì khóa ký nằm trong bộ nhớ đệm: <code>/users/me</code> 200 trong 6 ms (K3, 02/12). Tạo khách demo: 503 sau 3,9 s. Xóa tài khoản lúc Keycloak treo: bản một API 503 sau 10,0 s và xóa dở; saga 202 sau 8,0 s rồi tự xong (03/12). Bảng sáu route cho Keycloak: không đo.' },
  };

  WP.lesson({
    id: 'thu-nghiem', n: 9, group: 'Kiểm chứng', nav: 'Thử nghiệm lỗi',
    title: 'Thử nghiệm lỗi: tắt từng thành phần và đo',
    slides: [10], req: 'Yêu cầu 8 · thử nghiệm lỗi',
    lead: 'Nói "hệ thống chịu lỗi tốt" thì ai cũng nói được. Nhóm làm khác: tắt thật từng container, gọi API và ghi lại mã lỗi cùng thời gian. Bài này dạy cách đọc các con số đó và nói được cả điểm yếu còn lại.',
    html: `
<h2><span class="h">#</span>Thử nghiệm lỗi là gì, vì sao đo</h2>
<p><b>Thử nghiệm lỗi</b> (fault injection) là cố ý làm hỏng một thành phần rồi quan sát phần còn lại phản ứng thế nào.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Tòa nhà diễn tập cháy. Không ai chờ cháy thật mới biết cửa thoát hiểm có mở được không. Bạn bấm chuông, đo xem mọi người ra hết trong bao lâu, tầng nào bị kẹt.</div>
<p>Vì sao <b>đo thay vì đoán</b>? Hai ví dụ trong chính dự án:</p>
<ul>
<li>Đoán rằng breaker làm lời gọi nhanh hơn. Đo mới thấy lần thử ở trạng thái nửa mở vẫn thử đủ 3 lần, mất 6,6 s. Nhóm sửa và đo lại: còn 2,0 s.</li>
<li>Đoán rằng tắt <code>energy</code> thì copilot cũng lỗi. Đo ngày 03/12 thấy 2 lần 503 trên 10; đo lại 18/12 là 10 lần 200.</li>
</ul>
<p>Số đo cũng là bằng chứng cho đề bài: yêu cầu ít nhất hai tình huống lỗi, có số liệu <b>trước và sau</b> khi tách service.</p>

<h2><span class="h">#</span>Cách đo và health check</h2>
<p>Script <code>docs/course/soa/api/fault_m7.sh</code> làm theo bốn bước: (1) lấy token khách demo; (2) gọi sáu route qua Envoy, <b>10 lần mỗi route</b>, lấy <b>trung vị</b> (median: giá trị ở giữa, ít bị một lần chậm bất thường làm lệch); (3) <code>docker stop</code> hoặc <code>docker pause</code> <i>một</i> container rồi đo lại; (4) bật container và đo lần nữa, kiểm mọi thứ về 200. Ngày đo: 18/12/2026, mã ở commit <code>7e462ce</code>. <code>stop</code> khiến kết nối bị từ chối ngay; <code>pause</code> làm kết nối treo tới timeout.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Cơ chế</th><th>Làm gì</th></tr></thead>
<tbody>
<tr><td><code>GET /api/v1/health</code></td><td>Chạy <code>SELECT 1</code> trên database của chính service. Database dừng thì health báo lỗi. Compose gọi mỗi 10 s</td></tr>
<tr><td>Heartbeat</td><td>Worker không mở cổng (<code>insight</code>, <code>nilm</code>, <code>replay</code>, <code>text2sql-worker</code>) ghi <code>/tmp/heartbeat</code> sau mỗi vòng; healthcheck kiểm tệp mới trong 5 đến 15 phút</td></tr>
<tr><td><code>depends_on: service_healthy</code></td><td>28 điều kiện: service chỉ khởi động sau khi database, RabbitMQ, Keycloak khỏe</td></tr>
<tr><td><code>restart: unless-stopped</code></td><td>20 container tự chạy lại khi thoát vì mất database. <code>seed</code> và <code>analytics-setup</code> chạy một lần nên đặt <code>"no"</code></td></tr>
</tbody></table></div>
<p class="src">báo cáo mục 5.4, 5.5 · fault_m7.sh</p>

<h2><span class="h">▶</span>Mô phỏng: ma trận lỗi</h2>
<p>Chọn một kịch bản để xem sáu route đi qua cổng Envoy. Muốn tự thử thành phần khác, mở mục <b>Tự thử: đổi điều kiện</b> và chọn thành phần cùng thời điểm (trước hoặc sau khi tách). Ô nào chưa đo ghi "không đo".</p>
<div class="sim" data-sim="fm" data-title="tắt một thành phần, gọi sáu route qua Envoy"></div>

<h2><span class="h">#</span>Đọc số đo</h2>
<ul>
<li><b>Fail-closed khi tắt account.</b> Cổng không hỏi được quyền thì chặn. 503 trong 5 ms, không treo, và có chủ ý. Đổi lại <code>account</code> là điểm lỗi chung.</li>
<li><b>Lỗi bị giữ trong service gây ra nó.</b> Tắt DB của energy: chỉ energy lỗi. Bản một API: tắt database là mọi route 500 sau 3,9 s.</li>
<li><b>Mã lỗi có nghĩa.</b> 503 là "service không dùng được", 504 là "hết giờ". Ô <code>/homes/provinces</code> khi tắt DB có 6 lần 504 và 4 lần 503 vì route đó có timeout cổng 5 s, sát với thời gian energy cần để trả 503.</li>
<li><b>Bất đồng bộ không mất việc.</b> Tắt RabbitMQ hay notification: không route nào lỗi, sự kiện chờ, được gửi lại khi broker sống lại (ít nhất một lần; inbox bỏ bản trùng nên chỉ có tác dụng một lần).</li>
</ul>
<div class="callout"><span class="t">lưu ý khi trả lời</span><p>Mỗi ô là trung vị của 10 lần gọi trên một máy, không phải cam kết thời gian. Phép đo chỉ có sáu route. Số của Keycloak và SMTP là từ ngày 03/12 và 02/12, không phải 18/12.</p></div>

<h2><span class="h">#</span>Hạn chế của kiến trúc (câu "điểm yếu là gì")</h2>
<p>Trả lời thẳng, có số đo và hướng xử lý. Đây là mục 7.4 của báo cáo:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Hạn chế</th><th>Ảnh hưởng</th><th>Hướng xử lý</th></tr></thead>
<tbody>
<tr><td><code>account</code> là điểm phụ thuộc của mọi route cần đăng nhập</td><td>Dừng thì mọi route đó 503 (đã đo, 5 ms)</td><td>Chạy nhiều bản, hoặc Envoy nhớ kết quả <code>ext_authz</code> vài giây</td></tr>
<tr><td>Mỗi service chạy một bản</td><td>Không cân bằng tải, Envoy không có máy thứ hai</td><td>Chạy nhiều bản, bật <code>outlier_detection</code></td></tr>
<tr><td>Rate limit đếm trong bộ nhớ từng tiến trình</td><td>N tiến trình thì giới hạn thật gấp N lần</td><td>Đưa bộ đếm vào database hoặc Redis</td></tr>
<tr><td>Địa chỉ upstream viết trong <code>envoy.yaml</code></td><td>Đổi địa chỉ phải sửa tệp</td><td>Service discovery</td></tr>
<tr><td><code>copilot</code> tới <code>text2sql</code> chưa qua <code>ServiceClient</code></td><td>Không có breaker trên đường này</td><td>Bọc luồng SSE bằng breaker riêng</td></tr>
<tr><td>Log chưa gom về một chỗ</td><td>Dò một request phải đọc log từng container theo <code>X-Request-Id</code></td><td>Loki hoặc OpenTelemetry</td></tr>
<tr><td>Dùng chung <code>uv.lock</code> và <code>wattprint_common</code></td><td>Nâng một thư viện ảnh hưởng mọi image</td><td>Tách gói chung có phiên bản riêng</td></tr>
<tr><td>Newman chưa chạy trong CI</td><td>Postman chỉ chạy khi có đủ stack</td><td>Thêm job dựng Compose rồi chạy Newman</td></tr>
</tbody></table></div>
<p class="src">báo cáo Bảng 7.3 · chương 7.4</p>

<h2><span class="h">▶</span>Thuyết trình slide 10</h2>
<div class="say"><div class="h"><span>Slide 10 · Thử nghiệm lỗi · khoảng 1 phút 15</span><span>người nói: Trang</span></div><div class="b">
<p><span class="cue">dòng chữ xanh trên bảng</span> Cách thử: tắt một thành phần, gọi 5 route qua cổng, mỗi route 10 lần, rồi bật lại. Mỗi cột là một lần tắt, đọc từ trên xuống; xanh là chạy, đỏ là 503, vàng là 504 hết giờ. Dòng kết luận dưới bảng tóm tắt mỗi cột.</p>
<p><span class="cue">cột Tắt account</span> Tắt account: mọi route cần đăng nhập trả 503, vì cổng không hỏi được quyền thì chặn. Danh mục tỉnh công khai, không cần đăng nhập, vẫn 200.</p>
<p><span class="cue">chỉ hai cột energy</span> Tắt energy hoặc DB của energy: chỉ route của energy lỗi. account, notification, copilot vẫn 200. Ô vàng là route có timeout cổng 5 s, hết giờ trước khi energy kịp trả 503.</p>
<p><span class="cue">cột Tắt DB của copilot</span> Tắt DB của copilot: chỉ copilot lỗi.</p>
<p><span class="cue">hai thẻ trên</span> Bản monolith ngày 02/12, tắt database là mọi route đã đo trả 500 sau 3,9 s; so với cột Tắt DB của energy. Bản năm service giữ lỗi trong service gây ra nó, và trả mã có nghĩa.</p>
</div></div>
`,
    sims: { fm: mountFaultSim },
    qa: [
      { q: 'Nhóm đo thế nào và đo bao nhiêu lần?', who: 'Trang', a: '<p>Script <code>fault_m7.sh</code> dừng một container bằng <code>docker stop</code>, gọi sáu route qua Envoy, 10 lần mỗi route, ghi mã và trung vị thời gian, rồi bật lại và kiểm mọi thứ về 200. Đo ngày 18/12/2026 trên commit <code>7e462ce</code>, dùng token khách demo.</p>' },
      { q: 'Tắt account thì sao? Sao không cho qua?', who: 'Trang', a: '<p>Mọi route cần đăng nhập trả 503 trong 5 ms, route công khai vẫn 200. Nhóm chọn <b>fail-closed</b>: không hỏi được quyền thì chặn, vì cho qua nghĩa là bỏ kiểm soát truy cập. Đây là điểm yếu đã ghi ở mục 7.4, hướng xử lý là chạy nhiều bản account hoặc nhớ kết quả ext_authz vài giây.</p>' },
      { q: 'Vì sao ô /homes/provinces khi tắt DB lúc 504 lúc 503?', who: 'Trang', a: '<p>Với route này energy cần gần 5 s mới trả 503, sát timeout cổng 5 s. Lần nào cổng cắt trước thì ra 504, lần nào energy kịp thì ra 503. Đo được 6 lần 504 và 4 lần 503, trung vị 5,0 s.</p>' },
      { q: 'So với monolith, cái gì tốt hơn?', who: 'Trang', a: '<p>Bản một API tắt database thì mọi route, kể cả <code>/users/me</code>, trả 500 văn bản thuần sau 3,9 s. Bản năm service chỉ route của energy lỗi, với mã 503 hoặc 504 có nghĩa; account, notification, copilot vẫn 200. Tắt account là lỗi có chủ ý, 5 ms.</p>' },
      { q: 'Tắt RabbitMQ thì người dùng thấy gì? Sự kiện có mất không?', who: 'Trang', a: '<p>Không route nào lỗi. Sự kiện nằm ở <code>tb_outbox</code> (1 dòng chưa phát) và được gửi lại khi broker chạy lại (ít nhất một lần; inbox bỏ bản trùng nên chỉ có tác dụng một lần). Tắt notification thì queue giữ tin, bật lại thì xử lý, không trùng.</p>' },
      { q: 'Health check của nhóm kiểm gì?', who: 'Trang', a: '<p><code>GET /api/v1/health</code> chạy <code>SELECT 1</code> nên database chết thì health báo chết. Worker không mở cổng ghi tệp <code>/tmp/heartbeat</code>. Compose dùng chúng cho <code>depends_on: service_healthy</code> và <code>restart: unless-stopped</code> (20 container).</p>' },
      { q: 'Điểm yếu lớn nhất của kiến trúc là gì?', who: 'Trang', a: '<p><code>account</code> là điểm lỗi chung: dừng thì mọi route cần đăng nhập 503. Kế đến là mỗi service chỉ một bản, rate limit đếm trong bộ nhớ, và đường copilot tới text2sql chưa có breaker. Mục 7.4 ghi hướng xử lý cho từng điểm.</p>' },
    ],
    quiz: [
      { q: 'Tắt account. /homes/provinces (công khai) và /users/me trả gì?', o: ['Cả hai 503', 'provinces 200, users/me 503 trong khoảng 5 ms', 'Cả hai 200', 'provinces 503, users/me 200'], a: 1, why: 'Route công khai không qua ext_authz nên vẫn 200. Route cần đăng nhập không có câu trả lời quyền, Envoy từ chối 503 (fail-closed).' },
      { q: 'Tắt database của energy. Điều gì đúng?', o: ['Mọi route 500', 'Chỉ route của energy lỗi (503/504); users/me, notifications vẫn 200', 'Chỉ copilot lỗi', 'Không route nào lỗi'], a: 1, why: 'Mỗi service có database riêng nên lỗi nằm trong energy. Bản một API mới là mọi route 500.' },
      { q: 'Vì sao dùng trung vị của 10 lần gọi thay vì một lần?', o: ['Để script chạy nhanh', 'Một lần có thể chậm hay nhanh bất thường; trung vị ít bị lệch bởi giá trị cực đoan', 'Vì đề bài yêu cầu 10 lần', 'Vì Envoy chỉ cho 10 request'], a: 1, why: 'Trung vị là giá trị ở giữa. Số đo vài mili-giây dễ dao động theo tải máy.' },
      { q: 'Tắt RabbitMQ rồi mở một cảnh báo. Kết quả đo?', o: ['Sự kiện mất', 'Sự kiện nằm ở tb_outbox, bật lại thì notification có đúng 1 dòng', 'energy trả 503', 'Gửi hai lần'], a: 1, why: 'emit() ghi outbox cùng giao dịch; relay phát khi broker sống lại. Đo 18/12: outbox 1 dòng chưa phát, sau đó 0 và notification đúng 1 dòng.' },
      { q: 'Điểm yếu nào được ghi trong báo cáo ở mục hạn chế?', o: ['Không có database riêng', 'account là điểm phụ thuộc của mọi route cần đăng nhập, mỗi service chỉ một bản', 'Không có gateway', 'Không có timeout'], a: 1, why: 'Bảng 7.3: account là điểm lỗi chung, mỗi service một bản, rate limit trong bộ nhớ, copilot tới text2sql chưa có breaker, v.v.' },
      { q: 'restart: unless-stopped dùng để làm gì trong thử nghiệm DB dừng?', o: ['Chạy lại container tự thoát vì mất database, khi database trở lại', 'Dừng container vĩnh viễn', 'Sao lưu database', 'Chạy migration'], a: 0, why: 'Ba worker thoát khi mất database (đo 02/12) và được Docker chạy lại ngay sau khi database sống lại.' },
    ],
  });

  function mountFaultSim(host) {
    const st = { part: 'a', era: 'after', shown: 0 };
    let panel, s;
    const cls = c => (c.startsWith('2') ? 'ok' : c.startsWith('503') ? 'c503' : c.startsWith('504') ? 'c504' : '');
    const data = () => (st.era === 'after' ? AFTER : BEFORE)[st.part];
    const press = (id, v) => { const w = host.querySelector(`[data-tg="${id}"]`), sel = w.querySelector('select'); if (sel) { sel.value = v; sel.dispatchEvent(new Event('change')); } else w.querySelector(`[data-v="${v}"]`).click(); };

    s = WP.sim(host, {
      w: 760, h: 306,
      nodes: [
        { id: 'app', x: 8, y: 120, w: 70, h: 52, label: 'app', sub: 'client' },
        { id: 'gw', x: 108, y: 110, w: 104, h: 72, label: 'Envoy', sub: 'cổng · ext_authz', kind: 'gw' },
        { id: 'a', x: 250, y: 6, w: 112, h: 46, label: 'account', sub: 'quyền, hồ sơ' },
        { id: 'e', x: 250, y: 66, w: 112, h: 46, label: 'energy', sub: 'số đo, cảnh báo' },
        { id: 'c', x: 250, y: 126, w: 112, h: 46, label: 'copilot', sub: 'Wappi' },
        { id: 'n', x: 250, y: 186, w: 112, h: 46, label: 'notification', sub: 'email, push' },
        { id: 't', x: 250, y: 246, w: 112, h: 46, label: 'text2sql', sub: 'câu hỏi dữ liệu' },
        { id: 'adb', x: 420, y: 6, w: 100, h: 46, label: 'account-db', kind: 'db' },
        { id: 'edb', x: 420, y: 66, w: 100, h: 46, label: 'energy-db', kind: 'db' },
        { id: 'cdb', x: 420, y: 126, w: 100, h: 46, label: 'copilot-db', kind: 'db' },
        { id: 'kc', x: 580, y: 6, w: 100, h: 46, label: 'Keycloak', kind: 'ext' },
        { id: 'mq', x: 580, y: 106, w: 100, h: 46, label: 'RabbitMQ', kind: 'q' },
        { id: 'smtp', x: 580, y: 186, w: 100, h: 46, label: 'SMTP', kind: 'ext' },
      ],
      edges: [
        { a: 'app', b: 'gw' }, { a: 'gw', b: 'a', label: 'ext_authz', lx: -8, ly: 4 }, { a: 'gw', b: 'e' }, { a: 'gw', b: 'c' }, { a: 'gw', b: 'n' },
        { a: 'a', b: 'adb', arrow: false }, { a: 'e', b: 'edb', arrow: false }, { a: 'c', b: 'cdb', arrow: false },
        { a: 'a', b: 'kc', arrow: false, dash: true }, { a: 'n', b: 'smtp', arrow: false, dash: true },
        { a: 'e', b: 'mq', arrow: false, dash: true }, { a: 'n', b: 'mq', arrow: false, dash: true }, { a: 'c', b: 't', arrow: false, dash: true },
      ],
      toggles: [
        { id: 'part', label: 'tắt', value: 'a', onChange: v => pick(v), options: Object.entries(PARTS).map(([k, p]) => [k, p.label]) },
        { id: 'era', label: 'bản', value: 'after', onChange: v => { st.era = v; st.shown = 0; paint(); }, options: [['after', 'sau: 5 service (18/12)'], ['before', 'trước: một API (02/12)']] },
      ],
      controls: [
        { label: 'Tắt account', desc: 'Route đăng nhập 503 trong 5 ms, route công khai vẫn 200.', run: s2 => scenario('a', 'after') },
        { label: 'Tắt DB của energy', desc: 'Trước (một API): mọi route 500. Sau: chỉ energy lỗi.', run: s2 => dbCompare() },
        { label: 'Tắt copilot-db', desc: 'Chỉ copilot lỗi, các service khác không đổi.', run: s2 => scenario('cdb', 'after') },
        { label: 'Tắt RabbitMQ', desc: 'Không route nào lỗi; sự kiện chờ trong outbox, được gửi lại khi broker sống lại (ít nhất một lần, inbox bỏ bản trùng).', run: mqScenario },
      ],
      onReset: () => { st.shown = 0; paint(); },
      intro: 'Chọn một kịch bản ở trên, hoặc mở "Tự thử" để chọn thành phần bất kỳ. Bảng bên dưới hình ghi số đo thật.',
      foot: 'Nguồn: docs/course/soa/api/fault-results.md (fault_m7.sh, 18/12/2026; K1-K6 ngày 02/12/2026). Ô "không đo" là chưa có số liệu.',
    });

    panel = document.createElement('div');
    host.querySelector('.stage').after(panel);

    function paint() {
      if (!panel) return;
      const p = PARTS[st.part], d = data();
      const hasTable = !!d;
      const rows = R.map((r, i) => {
        const cell = hasTable ? d[i] : null;
        if (i >= st.shown && st.shown) return `<tr><td data-l="route"><code>${r.p}</code></td><td data-l="service">${r.who}</td><td data-l="mã">…</td><td data-l="trung vị">…</td></tr>`;
        if (!cell) return `<tr><td data-l="route"><code>${r.p}</code></td><td data-l="service">${r.who}</td><td data-l="mã" style="color:var(--muted)">—</td><td data-l="trung vị" style="color:var(--muted)">không đo</td></tr>`;
        return `<tr><td data-l="route"><code>${r.p}</code></td><td data-l="service">${r.who}</td><td data-l="mã"><span class="tag ${cls(cell[0])}">${cell[0]}</span></td><td data-l="trung vị">${cell[1]}</td></tr>`;
      }).join('');
      const era = st.era === 'after' ? 'sau khi tách (5 service, 18/12/2026)' : 'trước khi tách (một API, 02/12/2026)';
      let extra = '';
      if (st.era === 'before' && !BEFORE[st.part]) extra = '<p style="color:var(--muted);margin:0 0 8px">Bản một API không có thành phần này tách riêng, hoặc không đo ở bản đó. Chuyển sang "sau" để xem.</p>';
      panel.innerHTML = `<div style="padding:12px 16px 4px" class="mono"><b>Tắt ${p.label}</b> · ${era}</div>
        <div class="scroll" style="padding:0 14px"><table class="stack" style="font:12.5px var(--mono)"><thead><tr><th>Route</th><th>Service trả lời</th><th>Mã</th><th>Trung vị</th></tr></thead><tbody>${rows}</tbody></table></div>
        <div style="padding:6px 16px 14px">${extra}<div>${st.era === 'after' || !BEFORE[st.part] ? p.note : (st.part === 'db' ? 'Bản một API (K6): mọi route 500 văn bản thuần sau khoảng 3,9 s, vì mọi thứ dùng chung một database. Chỉ đo bốn route (một mẫu cho <code>/users/me</code>). Sau đó cả ba worker thoát và được Docker chạy lại.' : 'Bản một API (K1): <code>energy/overview</code> vẫn 200 trung vị 0,021 s; câu chat gọi <code>query_data</code> báo lỗi và Wappi trả lời bằng công cụ còn lại (200, trung vị 10,29 s).')}</div></div>`;
      Object.entries(PARTS).forEach(([k, q]) => s.state(q.node, k === st.part ? 'err' : ''));
      s.badge(PARTS[st.part].node, 'TẮT', 'err');
      Object.entries(PARTS).forEach(([k, q]) => { if (k !== st.part) s.badge(q.node, ''); });
    }
    function pick(v) { st.part = v; st.shown = 0; paint(); }
    function set(part, era) {
      if (st.part !== part) press('part', part);
      if (st.era !== era) press('era', era);
      st.shown = 0; paint();
    }

    // one route: packet app -> gw (-> account) -> service and the answer
    async function probe(i) {
      const r = R[i], d = data(), cell = d && d[i];
      const code = cell ? cell[0] : null;
      s.log(`GET ${r.p.replace('GET ', '')}`, 't');
      await s.send('app', 'gw', { label: r.p.replace('GET ', ''), ms: 260 });
      let blocked = false;
      if (r.auth) {
        await s.send('gw', 'a', { label: 'ext_authz', ms: 230 });
        if (st.part === 'a') {
          await s.send('gw', 'app', { color: 'err', label: '503', ms: 260 });
          blocked = true;
        } else await s.send('a', 'gw', { color: 'ok', label: '200', ms: 200 });
      }
      if (!blocked) {
        if (r.n !== 'a') {
          await s.send('gw', r.n, { ms: 240 });
          const bad = code && !code.startsWith('2');
          await s.send(r.n, 'gw', { color: !code ? 'mute' : bad ? (code.startsWith('504') ? 'warn' : 'err') : 'ok', label: code || '?', ms: 230 });
        }
        await s.send('gw', 'app', { color: !code ? 'mute' : code.startsWith('2') ? 'ok' : code.startsWith('504') ? 'warn' : 'err', label: code ? code.split(' ')[0] : '?', ms: 240 });
      }
      st.shown = i + 1; paint();
      s.log(`← ${code || 'không đo'} · ${cell ? cell[1] : '—'}`, !code ? 't' : code.startsWith('2') ? 'ok' : code.startsWith('504') ? 'warn' : 'err');
    }
    async function routes() { for (let i = 0; i < R.length; i++) await probe(i); }

    async function scenario(part, era) {
      set(part, era);
      const p = PARTS[part];
      s.say(`Tắt <b>${p.label}</b> bằng <code>docker stop</code>. Nhìn nút đỏ trong hình. Gọi lần lượt sáu route qua Envoy, mỗi route 10 lần (ở đây hiện kết quả trung vị).`);
      s.log(`docker stop ${p.label}`, 'warn'); await s.wait(600);
      s.say('Hai route <b>công khai</b> trước: không cần đăng nhập, không qua <code>ext_authz</code>.');
      await probe(0); await probe(1);
      s.say('Bốn route <b>cần đăng nhập</b>: cổng hỏi <code>account</code> quyền trước (<code>ext_authz</code>), rồi mới chuyển tới service.');
      await probe(2); await probe(3); await probe(4); await probe(5);
      s.say(p.note);
    }
    async function dbCompare() {
      set('db', 'before');
      s.say('<b>Trước khi tách</b> (một API, một database, đo 02/12): tắt database. Gọi các route.');
      s.log('docker stop wattprint-db (bản một API)', 'warn'); await s.wait(500);
      for (let i = 0; i < 4; i++) await probe(i);
      s.say('Mọi route trả <b>500</b> văn bản thuần sau khoảng 3,9 s, kể cả <code>/users/me</code> (một mẫu). Hai route còn lại không đo.');
      await s.wait(1200);
      set('db', 'after');
      s.say('<b>Sau khi tách</b> (18/12): tắt <code>energy-db</code>. Mỗi service có database riêng.');
      s.log('docker stop energy-db', 'warn'); await s.wait(500);
      await probe(0); await probe(1);
      s.say('Route công khai của energy hết giờ ở cổng: <b>504</b> (2 s và 5 s), hoặc 503. Route energy cần đăng nhập: <b>503</b> sau 3,9 s.');
      await probe(2);
      s.say('Còn <code>account</code>, <code>notification</code>, <code>copilot</code> thì vẫn <b>200</b>.');
      await probe(3); await probe(4); await probe(5);
      s.say(PARTS.db.note);
    }
    async function mqScenario() {
      set('mq', 'after');
      s.say('Tắt <b>RabbitMQ</b>. Sáu route đều là HTTP đồng bộ, không đi qua broker, nên không route nào lỗi. Điều cần xem là sự kiện.');
      s.log('docker stop rabbitmq', 'warn'); await s.wait(600);
      s.say('energy mở một cảnh báo: ghi <code>tb_alert</code> và <code>tb_outbox</code> trong một giao dịch. Việc này không cần broker.');
      s.log('INSERT tb_alert + tb_outbox (1 giao dịch)', 'info');
      await s.send('e', 'edb', { label: 'ghi outbox', ms: 480 });
      s.say('Relay thử gửi lên RabbitMQ nhưng không được. Dòng <b>ở lại</b> <code>tb_outbox</code> (1 dòng chưa phát). Người dùng vẫn thấy cảnh báo trong ứng dụng.');
      await s.send('e', 'mq', { color: 'err', label: 'publish', ms: 500 });
      s.log('outbox publish failed: 1 dòng chưa phát, notification chưa có dòng nào', 'err');
      await s.wait(900);
      s.say('Bật RabbitMQ lại. Relay gửi dòng còn lại, <code>notification</code> nhận. Kết quả đo 18/12: outbox còn 0 dòng chưa phát, <code>notification</code> có đúng 1 dòng, không trùng.');
      s.state('mq', 'ok'); s.badge('mq', 'BẬT LẠI', 'ok');
      await s.send('e', 'mq', { color: 'ok', label: 'publish', ms: 500 });
      await s.send('mq', 'n', { color: 'ok', label: 'tin', ms: 500 });
      s.log('outbox 0 dòng chưa phát · notification đúng 1 dòng', 'ok');
    }
    paint();
  }
}
