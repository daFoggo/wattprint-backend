/* Bài 10: containers, one command, CI, Postman. */
WP.lesson({
  id: 'trien-khai', n: 10, group: 'Kiểm chứng', nav: 'Triển khai và kiểm thử', slides: [11], req: 'Yêu cầu 7, 8 · điểm cộng CI',
  title: 'Một lệnh dựng cả hệ thống, kiểm thử tự động',
  lead: 'Đề đòi mỗi service có Dockerfile, cả hệ thống lên bằng một lệnh, có bộ Postman và CI. Bài này giải thích lệnh đó làm gì, container nào chờ container nào, và ba lớp kiểm thử.',
  html: `
<h2>Một lệnh làm những gì</h2>
<div class="code" data-copy><div class="h"><span>bash · thư mục wattprint-fastapi</span></div><pre>docker compose up -d --wait
bash scripts/smoke_up.sh</pre></div>
<p><code>-d</code> chạy nền. <code>--wait</code> chờ tới khi mọi container có healthcheck báo <b>healthy</b> rồi mới trả lệnh. Không cần tạo <code>.env</code>: compose mang sẵn giá trị demo.</p>
<div class="facts">
  <div><b>22</b><span>container: 5 service, 4 worker, 7 kho dữ liệu, Envoy, Keycloak, RabbitMQ, Mailpit, 2 job khởi tạo</span></div>
  <div><b>:21093</b><span>cổng Envoy, địa chỉ duy nhất client gọi</span></div>
  <div><b>:21095</b><span>Keycloak, trang đăng nhập</span></div>
</div>
<p><code>smoke_up.sh</code> tự kiểm bốn thứ: từng service healthy, cổng trả lời, khách demo đăng nhập được, <code>GET /energy/overview</code> trả 200. In <code>smoke: PASS</code> là stack dùng được.</p>

<h2>Thứ tự khởi động</h2>
<p>Compose không bật tất cả cùng lúc. <code>depends_on</code> với <code>condition: service_healthy</code> bắt container chờ phụ thuộc của nó khỏe đã.</p>
<ol class="steps">
<li><div><b>Kho dữ liệu và hạ tầng</b><p>7 database, RabbitMQ, Qdrant, Mailpit. Keycloak chờ <code>keycloak-db</code>.</p></div></li>
<li><div><b>energy (<code>api</code>) và notification</b><p><code>api</code> chờ <code>db</code>, RabbitMQ, <code>notification-db</code>. notification chờ DB của nó và RabbitMQ.</p></div></li>
<li><div><b>account, copilot, text2sql</b><p>account và copilot chờ <code>api</code> healthy vì chúng gọi energy. text2sql chờ DB của nó và Qdrant.</p></div></li>
<li><div><b>Envoy</b><p>Chờ cả bốn service nghiệp vụ healthy, nên cổng mở ra là route nào cũng có đích.</p></div></li>
<li><div><b>Job khởi tạo và worker</b><p><code>seed</code> chờ <code>db</code>, Keycloak, account; tạo nhà demo và người dùng rồi thoát. <code>replay</code>, <code>nilm</code>, <code>analytics-setup</code> chờ seed xong (<code>service_completed_successfully</code>); <code>insight</code> chờ <code>api</code>. Không job nào chờ Envoy.</p></div></li>
</ol>
<p class="src">docker-compose.yml, khóa depends_on</p>

<h2>Bên trong một Dockerfile</h2>
<p>Năm Dockerfile cùng một khuôn. Lấy account làm ví dụ:</p>
<div class="code"><div class="h"><span>services/account/Dockerfile (rút gọn)</span></div><pre><span class="k">FROM</span> python:3.14-slim
<span class="k">RUN</span> uv sync --locked --no-install-project   <span class="c"># đúng phiên bản trong uv.lock</span>
<span class="k">RUN</span> useradd --create-home --uid 10001 app
<span class="k">USER</span> app                                     <span class="c"># không chạy bằng root</span>
<span class="k">CMD</span> alembic upgrade head &amp;&amp; exec uvicorn account_service.main:app --port 11093</pre></div>
<p>Container tự chạy migration của database mình trước khi mở cổng. Mọi service nghe cổng 11093 bên trong mạng compose; chỉ Envoy mở ra máy chủ.</p>

<h2>Địa chỉ lấy từ biến môi trường</h2>
<p>Không service nào ghi cứng địa chỉ của service khác. Đề yêu cầu điều này ở mục 5.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Biến</th><th>Dùng để</th></tr></thead>
<tbody>
<tr><td><code>ENERGY_URL</code>, <code>ACCOUNT_URL</code>, …</td><td>ServiceClient biết gọi đâu. Đổi môi trường chỉ đổi biến.</td></tr>
<tr><td><code>GATEWAY_KEY</code></td><td>Envoy ghi đè header <code>x-gateway-key</code>; service chỉ tin request mang khóa này.</td></tr>
<tr><td><code>INTERNAL_SERVICE_KEY</code></td><td>Khóa <code>X-Service-Key</code> khi service gọi route <code>/internal</code> của nhau.</td></tr>
<tr><td><code>TEXT2SQL_SERVICE_KEY</code></td><td>Khóa riêng cho text2sql, ký cả claim của lượt chat.</td></tr>
<tr><td><code>TEXT2SQL_EXPORT_KEY</code></td><td>Mở <code>/internal/export</code> để text2sql kéo bản đọc. Bốn khóa theo vai trò: lộ một khóa không mở được hết.</td></tr>
</tbody></table></div>

<h2>Ba lớp kiểm thử</h2>
<div class="cols">
  <div class="card"><h4>pytest</h4><p>1.638 test của bốn service, 398 của text2sql. Gồm kiểm quyền cho 7 vai trò và kiểm tệp OpenAPI khớp code.</p></div>
  <div class="card"><h4>Postman · Newman</h4><p>4 collection, 64 request, 96 assertion, 0 lỗi. 35 assertion kiểm mã 4xx khi cố ý vi phạm quy tắc.</p></div>
  <div class="card"><h4>CI · GitHub Actions</h4><p>Ba job mỗi lần đẩy mã: <b>lint</b> (ruff, kiểm ranh giới service), <b>test</b> trên TimescaleDB và RabbitMQ, <b>text2sql</b> trên PostgreSQL 18 và Qdrant.</p></div>
</div>
<div class="scroll"><table class="stack">
<thead><tr><th>Collection</th><th>Request</th><th>Assertion</th><th>Kiểm 4xx</th></tr></thead>
<tbody>
<tr><td>account</td><td>16</td><td>25</td><td>9</td></tr>
<tr><td>energy</td><td>17</td><td>26</td><td>9</td></tr>
<tr><td>copilot</td><td>17</td><td>27</td><td>11</td></tr>
<tr><td>notification</td><td>14</td><td>18</td><td>6</td></tr>
</tbody></table></div>
<p class="src">api/postman/README.md, newman-run.txt (18/12/2026)</p>
<div class="callout"><span class="t">Ý cần nói</span><p>CI chặn ranh giới: <code>check_boundaries.py</code> và <code>check_ownership.py</code> báo đỏ khi một service import mã hoặc truy vấn bảng của service khác. Ranh giới service vì thế được máy kiểm, không chỉ nằm trên sơ đồ.</p></div>

<h2>Thuyết trình slide 11</h2>
<div class="say"><div class="h"><span>Slide 11 · Triển khai, kiểm thử, demo · khoảng 45 giây</span><span>người nói: Trang</span></div><div class="b">
<p>Cả hệ thống dựng bằng một lệnh <code>docker compose up</code>, 22 container: 5 service, 4 worker, 7 kho dữ liệu, Envoy, Keycloak, RabbitMQ, Mailpit và 2 job khởi tạo. Không cần tạo tệp <code>.env</code>. Mỗi service có Dockerfile riêng, chạy migration rồi mới mở cổng; <code>--wait</code> chờ mọi service khỏe.</p>
<p>Kiểm thử: bốn bộ Postman, 64 request, 96 kiểm tra, không lỗi, có các request cố ý vi phạm quy tắc để thấy 4xx. CI chạy khi đẩy lên main và mỗi PR: 2 036 test pass, 28 bỏ qua.</p>
<p><span class="cue">cột phải, đọc lần lượt</span> Demo sáu bước, mỗi bước chứng minh một điều ghi ngay dưới nó: dựng hệ thống, gọi qua cổng, tắt account, treo energy (2 lần đầu 504, sau đó breaker trả 503 ngay), gửi tin hỏng, chạy Postman. Trên lớp chiếu trang phát lại đã ghi sẵn.</p>
</div></div>
`,
  qa: [
    { q: 'Hệ thống chạy bằng một lệnh thế nào? Container nào lên trước?', a: '<p><code>docker compose up -d --wait</code>. Database và RabbitMQ trước; energy; rồi account, copilot (cần energy); Envoy chờ bốn service nghiệp vụ healthy; job và worker chạy song song, không chờ Envoy. <code>--wait</code> chờ tất cả healthy mới trả lệnh.</p>', who: 'Trang' },
    { q: 'Migration chạy lúc nào?', a: '<p>Trong <code>CMD</code> của mỗi Dockerfile: <code>alembic upgrade head</code> rồi mới chạy uvicorn. Service nào migrate database của service đó.</p>', who: 'Trang' },
    { q: 'CI gồm những gì?', a: '<p>GitHub Actions, ba job: lint (ruff, kiểm ranh giới và sở hữu bảng), test bốn service trên TimescaleDB và RabbitMQ, text2sql trên PostgreSQL 18 và Qdrant.</p>', who: 'Trang' },
    { q: 'Bộ Postman kiểm được gì mà pytest không kiểm?', a: '<p>Postman gọi qua Envoy như client thật, nên kiểm cả JWT, ext_authz, định tuyến và mã lỗi qua cổng. pytest gọi thẳng từng service.</p>', who: 'Trang' },
  ],
  quiz: [
    { q: '<code>--wait</code> trong <code>docker compose up -d --wait</code> làm gì?', o: ['Chờ người dùng bấm Enter', 'Chờ mọi container healthy rồi mới trả lệnh', 'Chờ 30 s cố định', 'Chạy lại container lỗi'], a: 1, why: 'Lệnh trả về khi mọi container có healthcheck báo <b>healthy</b>.' },
    { q: 'Vì sao Envoy chỉ khởi động sau bốn service nghiệp vụ?', o: ['Envoy nặng nhất', '<code>depends_on</code> bắt Envoy chờ bốn service healthy', 'Envoy cần seed chạy xong', 'Ngẫu nhiên'], a: 1, why: 'Cổng mở ra thì route nào cũng đã có đích sẵn sàng.' },
    { q: 'Bộ Postman có bao nhiêu request?', o: ['10', '35', '64', '96'], a: 2, why: '<b>64 request</b>, 96 assertion, 35 assertion kiểm 4xx.' },
  ],
});
