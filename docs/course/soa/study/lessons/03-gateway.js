/* Bài 03: API Gateway. The simulator follows envoy/envoy.yaml: http_filters run in this order
 * local_ratelimit (token bucket 2000/s, 429) -> jwt_authn (401) -> ext_authz (account, timeout 2 s,
 * failure_mode_allow false, status_on_error 503) -> router (timeout per route, 504). Routes for /docs,
 * /openapi.json and /api/v1/internal answer 404 (direct_response) and switch jwt_authn and ext_authz off. */
{
  WP.lesson({
    id: 'gateway', n: 3, group: 'Kiến trúc', nav: 'API Gateway',
    title: 'API Gateway: một cổng, bốn bộ lọc theo thứ tự',
    slides: [5], req: 'Yêu cầu 4',
    lead: 'Client chỉ biết một địa chỉ: Envoy. Mỗi request đi qua bốn bộ lọc theo đúng thứ tự, và bộ lọc nào không đồng ý thì trả lỗi ngay, request không đi tiếp. Nắm thứ tự và mã lỗi của từng bộ lọc là nắm cả bài.',
    html: `
<h2><span class="h">#</span>Vì sao cần một cổng</h2>
<p>Có bốn service. Nếu để client gọi thẳng từng cái, mỗi service phải tự kiểm token, tự giới hạn tải, tự lo CORS. Bốn bản sao của cùng một đoạn mã, sớm muộn lệch nhau. <b>API Gateway</b> gom các việc chung đó vào một chỗ đứng trước mọi service.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Tòa nhà văn phòng có một cửa chính. Bảo vệ đếm người vào (không để tràn), kiểm thẻ có thật không, gọi lễ tân tra "người này thuộc công ty nào, tầng nào", rồi mới chỉ đường lên tầng. Các phòng bên trong không phải tự kiểm thẻ nữa.</div>
<p>Gateway của WattPrint là <b>Envoy 1.34.1</b>, cấu hình trong <code>envoy/envoy.yaml</code>, chạy ở cổng 21093. Bốn service nghiệp vụ chỉ mở cổng 11093 trong mạng Docker. Gateway <b>không chứa luật nghiệp vụ</b>: nó biết "bạn là ai, thuộc nhà nào, vai trò gì", còn "được sửa nhà không" do service quyết định.</p>

<h2><span class="h">#</span>Bốn bộ lọc, đúng thứ tự</h2>
<p>Thứ tự khai báo trong <code>http_filters</code> chính là thứ tự chạy. Ghi nhớ bằng câu: <b>giới hạn tải, kiểm JWT, hỏi quyền, định tuyến</b>.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Bộ lọc</th><th>Việc</th><th>Chặn thì trả</th></tr></thead>
<tbody>
<tr><td>1</td><td><code>local_ratelimit</code></td><td>Thùng token: tối đa <b>2 000 request mỗi giây</b> cho cả cổng (không theo IP, vì web là BFF (backend-for-frontend: trình duyệt gọi máy chủ Next.js, máy chủ đó gọi Envoy) nên mọi request mang IP máy chủ web)</td><td><span class="tag c4">429</span> <code>gateway_busy</code></td></tr>
<tr><td>2</td><td><code>jwt_authn</code></td><td>Kiểm chữ ký, <code>iss</code>, <code>aud</code>, <code>exp</code> của token trong <code>Authorization: Bearer</code>. Khóa công khai lấy từ Keycloak, nhớ 3 600 s</td><td><span class="tag c4">401</span> <code>invalid_credentials</code></td></tr>
<tr><td>3</td><td><code>ext_authz</code></td><td>Gọi <code>account</code> (timeout <b>2 s</b>) hỏi người này thuộc nhà nào, vai trò gì. Mỗi request một lần</td><td><span class="tag c503">503</span> <code>gateway_unavailable</code> nếu account không trả lời. Account từ chối thì trả lỗi của chính nó (403 <code>inactive_user</code>, 409 <code>account_deleting</code>)</td></tr>
<tr><td>4</td><td><code>router</code></td><td>Chọn cluster theo đường dẫn, áp timeout của route (15 s mặc định, 5 s cho notification, 30 s cho copilot)</td><td><span class="tag c504">504</span> <code>gateway_timeout</code></td></tr>
</tbody></table></div>
<p class="src">envoy/envoy.yaml · report 2.5 · slide 5</p>
<div class="callout warn"><span class="t">dễ nhầm</span><p>429 chỉ do bộ lọc <b>1</b> sinh ra và đếm cả cổng. Còn <code>copilot_rate_limited</code> (20 câu mỗi phút mỗi người) cũng là 429 nhưng do service copilot sinh. Hai lỗi khác nguồn, khác thân JSON.</p></div>

<h3>Giới hạn ở hai tầng</h3>
<p>Đúng: <b>2 000 request mỗi giây là ngân sách chung</b> của cả cổng, mọi người dùng web và app dùng chung. Nó không chia công bằng giữa người dùng. Nó chỉ <b>chặn quá tải</b>: một đợt request dồn dập không đè chết các service phía sau.</p>
<p>Cổng không đếm theo người vì với web, Envoy chỉ thấy IP của máy chủ Next.js. Việc chống lạm dụng của từng người nằm ở <b>service</b>, và chỉ đặt ở những route tốn kém:</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Tầng</th><th>Giới hạn</th><th>Chống gì</th></tr></thead>
<tbody>
<tr><td>Envoy</td><td>2 000 request/s cho cả cổng → 429 <code>gateway_busy</code></td><td>Quá tải toàn hệ thống</td></tr>
<tr><td>copilot</td><td>20 câu hỏi/phút mỗi người → 429 <code>copilot_rate_limited</code>; giọng nói 60 lời gọi/phút mỗi người</td><td>Tốn tiền LLM</td></tr>
<tr><td>account</td><td>Tạo tài khoản khách demo: 20/phút toàn hệ thống, 5/phút mỗi người truy cập; mã mời, đặt lại mật khẩu cũng có giới hạn</td><td>Tạo tài khoản, gửi email hàng loạt</td></tr>
</tbody></table></div>
<p>Nếu thầy hỏi "một người spam GET thì sao": người đó có thể dùng hết phần chung của mọi người, trong khi các route rẻ không có giới hạn riêng. Nâng cấp khi có nhiều người dùng: Envoy đếm theo <code>sub</code> trong JWT, hoặc dùng rate limit service dùng chung (Redis) khi chạy nhiều bản Envoy.</p>

<h3>X-Service-Key là gì</h3>
<p>Đây là một <b>mật khẩu chung giữa các service</b>, đặt trong <code>.env</code> dưới tên <code>INTERNAL_SERVICE_KEY</code>. Service gọi route <code>/internal/*</code> của service khác thì gửi kèm header <code>X-Service-Key</code>. Bên nhận so khớp với khóa của mình, sai hoặc thiếu thì trả <span class="tag c4">403</span> <code>service_key_invalid</code> (<code>wattprint_common/identity.py</code>).</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Lớp khóa</th><th>Chặn ai</th></tr></thead>
<tbody>
<tr><td>1. Envoy trả 404 cho <code>/api/v1/internal</code></td><td>Client bên ngoài: không đi vào được</td></tr>
<tr><td>2. <code>X-Service-Key</code> trong service</td><td>Ai đã vào được mạng Docker nội bộ nhưng không có khóa</td></tr>
</tbody></table></div>
<p>Lúc hỏi quyền, Envoy cũng gửi khóa này khi gọi <code>account /internal/authz</code>. text2sql dùng khóa riêng (<code>TEXT2SQL_SERVICE_KEY</code>, <code>TEXT2SQL_EXPORT_KEY</code>), nên lộ một khóa không mở được mọi cửa.</p>
<div class="callout"><span class="t">phân biệt</span><p><code>X-Gateway-Key</code> do Envoy gắn vào mọi request nó chuyển đi. Nó chứng minh "header danh tính này do cổng đặt". <code>X-Service-Key</code> chứng minh "bên gọi là một service trong hệ thống".</p></div>

<h2><span class="h">#</span>Fail-closed và các lối đặc biệt</h2>
<p><code>ext_authz</code> đặt <code>failure_mode_allow: false</code>. Nghĩa là khi <code>account</code> không trả lời, Envoy <b>không cho request đi tiếp</b> mà trả 503. Cách này gọi là <b>fail-closed</b> (hỏng thì đóng). Ngược lại là fail-open: không hỏi được thì cứ cho qua, tiện nhưng người bị khóa vẫn gọi được API. Nhóm chọn đóng. Đổi lại account trở thành điểm chung: nó dừng thì mọi route cần đăng nhập trả 503, còn route công khai vẫn chạy.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Loại route</th><th>Ví dụ</th><th>Bộ lọc nào chạy</th></tr></thead>
<tbody>
<tr><td>Công khai</td><td><code>GET /api/v1/health</code>, <code>/homes/provinces</code>, <code>/demo/homes</code>, tạo khách demo, quên mật khẩu, mọi <code>OPTIONS</code></td><td>Chỉ 1 và 4. <code>jwt_authn</code> và <code>ext_authz</code> tắt theo route. Header danh tính do client tự gửi bị xóa</td></tr>
<tr><td>Cần đăng nhập</td><td>mọi route còn lại</td><td>Cả bốn</td></tr>
<tr><td>Bị chặn tại cổng</td><td><code>/docs</code>, <code>/redoc</code>, <code>/openapi.json</code>, <code>/api/v1/internal/*</code></td><td>Trả <span class="tag c4">404</span> ngay tại cổng (<code>direct_response</code>), kể cả viết <code>//docs</code> vì Envoy chuẩn hóa đường dẫn trước</td></tr>
</tbody></table></div>
<p>Hai chi tiết nhỏ nhưng hay bị hỏi. Một: <b>Envoy luôn ghi đè</b> header <code>x-gateway-key</code> lên request chuyển đi, service chỉ tin header danh tính khi khóa này đúng, nên client không giả được. Hai: <code>local_reply_config</code> đổi các lỗi do chính Envoy sinh ra thành cùng dạng <code>{code, detail}</code> với lỗi của service, nên client chỉ xử lý một dạng lỗi.</p>

<h2><span class="h">▶</span>Mô phỏng: request đi qua bốn bộ lọc</h2>
<p>Chọn một kịch bản có sẵn, hoặc chọn tab <b>Tự chọn điều kiện</b> để chỉnh token, account, loại route, tải, service đích rồi bấm <b>Bắt đầu</b>. Chú ý bộ lọc nào sáng đỏ, mã lỗi gì, và header nào được thêm vào request.</p>
<div class="sim" data-sim="gw" data-title="Envoy: local_ratelimit → jwt_authn → ext_authz → router"></div>

<h2><span class="h">#</span>Trong cấu hình</h2>
<div class="code" data-copy><div class="h"><span>envoy/envoy.yaml · rút gọn</span></div><pre>http_filters:                                <span class="c"># thứ tự này là thứ tự chạy</span>
  - envoy.filters.http.local_ratelimit        <span class="c"># 1</span>
      token_bucket: { max_tokens: <span class="s">2000</span>, tokens_per_fill: <span class="s">2000</span>, fill_interval: <span class="s">1s</span> }
  - envoy.filters.http.jwt_authn              <span class="c"># 2</span>
      remote_jwks: { uri: ..., cache_duration: <span class="s">3600s</span> }
  - envoy.filters.http.ext_authz              <span class="c"># 3</span>
      failure_mode_allow: <span class="k">false</span>                <span class="c"># fail-closed</span>
      status_on_error: { code: ServiceUnavailable }
      server_uri: { uri: <span class="s">"http://account:11093"</span>, timeout: <span class="s">2s</span> }
  - envoy.filters.http.router                 <span class="c"># 4, timeout theo từng route</span>

request_headers_to_add:
  - { key: x-gateway-key, ..., append_action: <span class="k">OVERWRITE_IF_EXISTS_OR_ADD</span> }
- match: { safe_regex: <span class="s">"^/(docs|redoc|openapi[.]json)(/.*)?$"</span> }
  direct_response: { status: <span class="s">404</span> }</pre></div>

<h2><span class="h">▶</span>Thuyết trình slide 5</h2>
<div class="say"><div class="h"><span>Slide 5 · API Gateway · khoảng 1 phút</span><span>người nói: Hà</span></div><div class="b">
<p><span class="cue">chỉ khối bên trái</span> Web và Android chỉ biết một địa chỉ là Envoy. Bốn service nghiệp vụ không mở cổng ra ngoài.</p>
<p><span class="cue">chỉ bốn khối từ trái sang phải</span> Mỗi request qua bốn bước. Bước nào không qua thì trả lỗi ngay. Giới hạn tải trả 429. Kiểm JWT, gồm chữ ký, issuer, audience bằng khóa công khai của Keycloak, trả 401. Hỏi account người này thuộc nhà nào, vai trò gì, account không trả lời thì 503. Định tuyến tới service, quá giờ thì 504.</p>
<p><span class="cue">chỉ thẻ "không chứa luật nghiệp vụ"</span> Gateway chỉ trả lời bạn là ai và có vào được không. Được sửa nhà không là luật nghiệp vụ, service quyết định.</p>
<p><span class="cue">chỉ thẻ "fail-closed"</span> Account dừng thì route cần đăng nhập trả 503. Đổi lại không request nào lọt qua khi chưa kiểm quyền. Route công khai vẫn chạy.</p>
<p><span class="cue">chỉ thẻ "chặn route nội bộ"</span> Client gọi <code>/internal</code> hay <code>/docs</code> nhận 404 ngay tại cổng. Service gọi nhau phải kèm X-Service-Key.</p>
</div></div>
`,
    sims: { gw: mountGateway },
    qa: [
      { q: 'Bốn bộ lọc của Envoy chạy theo thứ tự nào và mỗi bộ trả mã gì?', who: 'Hà', a: '<p>Giới hạn tải <code>local_ratelimit</code> (429), kiểm JWT <code>jwt_authn</code> (401), hỏi quyền <code>ext_authz</code> (503 khi account không trả lời), định tuyến <code>router</code> (504 khi quá giờ). Thứ tự khai báo trong <code>http_filters</code> là thứ tự chạy. Giới hạn tải đứng đầu để request thừa bị gạt bỏ trước khi tốn công kiểm token hay gọi account.</p>' },
      { q: 'Account dừng thì sao? Đó có phải điểm lỗi đơn không?', who: 'Hà', a: '<p>Đúng, account là điểm chung và nhóm chọn <b>fail-closed</b> (<code>failure_mode_allow: false</code>). Account dừng thì mọi route cần đăng nhập trả 503, route công khai như <code>/health</code> vẫn trả 200. Đổi lại không request nào đi qua khi chưa kiểm quyền, và người bị khóa hay đang bị xóa tài khoản không gọi được API trong lúc account không trả lời. Đã đo ở slide 10.</p>' },
      { q: 'Vì sao rate limit là 2 000 req/s cho cả cổng mà không theo từng người dùng?', who: 'Hà', a: '<p>Ứng dụng web là BFF: mọi request từ trình duyệt đi qua máy chủ web nên mang cùng một địa chỉ IP. Giới hạn theo IP ở Envoy vì vậy vô nghĩa. Envoy chỉ đặt trần chung cho cả cổng; giới hạn theo người dùng nằm trong service có danh tính (ví dụ copilot 20 câu mỗi phút).</p>' },
      { q: 'Làm sao client không giả được header x-account-id hay x-home-role?', who: 'Hà', a: '<p>Hai lớp. Envoy ghi đè <code>x-gateway-key</code> lên mọi request chuyển đi, và service chỉ tin header danh tính khi khóa này đúng. Ở route công khai Envoy xóa các header danh tính do client gửi. Khi gọi route cần đăng nhập, các header đó do <code>ext_authz</code> điền từ câu trả lời của account, không lấy từ client. Đã thử: gửi header giả không kèm token vẫn nhận 401.</p>' },
      { q: 'Route nào không cần token? Lỗi của gateway có khác lỗi của service không?', who: 'Hà', a: '<p>Công khai: <code>/api/v1/health</code>, <code>/homes/provinces</code>, <code>/demo/homes</code>, tạo và làm mới khách demo, quên mật khẩu, và mọi <code>OPTIONS</code> (preflight CORS). Lỗi của gateway có cùng dạng <code>{code, detail}</code> nhờ <code>local_reply_config</code>: <code>invalid_credentials</code>, <code>gateway_unavailable</code>, <code>gateway_timeout</code>, <code>gateway_busy</code>.</p>' },
      { q: 'Vì sao /internal và /docs trả 404 mà không phải 403?', who: 'Hà', a: '<p>404 không cho người ngoài biết route đó có tồn tại. Route <code>/api/v1/internal/*</code> (ví dụ <code>/internal/authz</code>) là đường service gọi nhau, và <code>/docs</code> là bản đồ API. Envoy chuẩn hóa đường dẫn trước nên <code>//docs</code> hay <code>/./openapi.json</code> cũng không né được. Service còn có khóa thứ hai: <code>X-Service-Key</code>, sai thì 403 <code>service_key_invalid</code>.</p>' },
      { q: 'Envoy có thử lại không?', who: 'Hà', a: '<p>Có, rất hạn chế: route GET thử lại 1 lần, chỉ khi lỗi kết nối (<code>connect-failure, refused-stream, reset</code>). Không thử lại khi timeout và không thử lại ghi. Các service tự thử lại với nhau qua ServiceClient (bài 06), nên hai tầng không cùng thử lại một lỗi.</p>' },
    ],
    quiz: [
      { q: 'Thứ tự đúng của bốn bộ lọc trong Envoy?', o: ['jwt_authn, local_ratelimit, ext_authz, router', 'local_ratelimit, jwt_authn, ext_authz, router', 'ext_authz, jwt_authn, router, local_ratelimit', 'router, jwt_authn, ext_authz, local_ratelimit'], a: 1, why: 'Thứ tự trong <code>http_filters</code>: giới hạn tải (429), kiểm JWT (401), hỏi quyền (503), định tuyến (504). Giới hạn tải đứng đầu để gạt request thừa trước khi tốn công xác thực.' },
      { q: 'Account dừng hẳn. Request <code>GET /api/v1/energy/overview</code> có token hợp lệ nhận gì?', o: ['200, vì JWT đã hợp lệ', '401 invalid_credentials', '503 gateway_unavailable, không request nào qua', '504 gateway_timeout'], a: 2, why: 'JWT qua bộ lọc 2, nhưng <code>ext_authz</code> không có câu trả lời và <code>failure_mode_allow: false</code> (fail-closed) nên Envoy trả 503.' },
      { q: '<code>failure_mode_allow: false</code> nghĩa là gì?', o: ['Khi ext_authz không hỏi được thì vẫn cho request đi qua', 'Khi ext_authz không hỏi được thì chặn request (fail-closed)', 'Tắt ext_authz trên mọi route', 'Chỉ chặn request ghi, vẫn cho đọc'], a: 1, why: 'Fail-closed: không xác minh được quyền thì không cho đi. Đánh đổi là account trở thành điểm chung cho các route cần đăng nhập.' },
      { q: 'Request tới <code>/api/v1/internal/authz/x</code> từ bên ngoài?', o: ['403 service_key_invalid', '401 invalid_credentials', '404 ngay tại cổng', '200 nếu có token'], a: 2, why: 'Route <code>/api/v1/internal</code> là <code>direct_response: 404</code> ở Envoy. Khóa dịch vụ (403) chỉ là lớp thứ hai, ở bên trong service.' },
      { q: 'Ngưỡng của <code>local_ratelimit</code>?', o: ['2 000 request mỗi giây cho cả cổng, vượt thì 429', '20 câu mỗi phút mỗi người, vượt thì 429', '256 kết nối mỗi cluster, vượt thì 503', '2 000 request mỗi phút mỗi IP'], a: 0, why: 'Thùng token 2 000 mỗi 1 s cho cả cổng. 20 câu/phút là rate limit riêng của copilot; 256 kết nối là circuit breaker của cluster.' },
      { q: 'Vì sao Envoy ghi đè <code>x-gateway-key</code> lên mọi request chuyển đi?', o: ['Để service biết request đi qua cổng, nhờ đó mới tin các header x-account-id, x-home-*', 'Để mã hóa body', 'Để đếm số request cho rate limit', 'Để Keycloak nhận ra Envoy'], a: 0, why: 'Service chỉ tin header danh tính khi <code>x-gateway-key</code> đúng. Client không biết khóa nên không giả được danh tính.' },
      { q: 'Route <code>GET /api/v1/health</code> đi qua bộ lọc nào?', o: ['Cả bốn', 'Chỉ giới hạn tải và định tuyến (JWT và ext_authz tắt theo route)', 'Chỉ định tuyến', 'Không qua bộ lọc nào'], a: 1, why: 'Route công khai khai <code>jwt_authn: disabled</code> và <code>ext_authz: disabled</code>. <code>local_ratelimit</code> không bị tắt nên vẫn đếm.' },
    ],
  });

  function mountGateway(host) {
    const PANEL_ID = 'gw-panel';
    let panel;
    const s = WP.sim(host, {
      w: 760, h: 300,
      zones: [{ x: 104, y: 62, w: 486, h: 160, label: 'Envoy · mỗi request đi từ trái sang phải' }],
      nodes: [
        { id: 'cl', x: 8, y: 120, w: 80, h: 56, label: 'Client', sub: 'Web / App', kind: 'client' },
        { id: 'rl', x: 118, y: 125, w: 100, h: 46, label: '1 Giới hạn', sub: '2000 req/s', kind: 'gw' },
        { id: 'jw', x: 232, y: 125, w: 100, h: 46, label: '2 Kiểm JWT', sub: 'jwt_authn', kind: 'gw' },
        { id: 'ex', x: 346, y: 125, w: 100, h: 46, label: '3 Hỏi quyền', sub: 'ext_authz 2 s', kind: 'gw' },
        { id: 'rt', x: 460, y: 125, w: 100, h: 46, label: '4 Định tuyến', sub: 'router', kind: 'gw' },
        { id: 'sv', x: 640, y: 112, w: 108, h: 72, label: 'service đích', sub: 'api, copilot, ...' },
        { id: 'kc', x: 222, y: 6, w: 120, h: 42, label: 'Keycloak', sub: 'khóa công khai (JWKS)', kind: 'ext' },
        { id: 'ac', x: 336, y: 242, w: 120, h: 46, label: 'account', sub: '/internal/authz' },
      ],
      edges: [
        { a: 'cl', b: 'rl' }, { a: 'rl', b: 'jw' }, { a: 'jw', b: 'ex' }, { a: 'ex', b: 'rt' }, { a: 'rt', b: 'sv' },
        { a: 'jw', b: 'kc', dash: true, arrow: false, label: 'nhớ 3600 s', lx: 52 },
        { a: 'ex', b: 'ac', dash: true, label: 'hỏi mỗi request' },
      ],
      toggles: [
        { id: 'token', label: 'token', value: 'ok', options: [['ok', 'hợp lệ'], ['missing', 'thiếu'], ['expired', 'hết hạn'], ['badsig', 'chữ ký sai']] },
        { id: 'account', label: 'account', value: 'up', options: [['up', 'sống'], ['dead', 'chết'], ['deleting', 'đang xóa tài khoản']] },
        { id: 'route', label: 'route', value: 'auth', options: [['public', 'công khai'], ['auth', 'cần đăng nhập'], ['internal', '/internal hoặc /docs']] },
        { id: 'load', label: 'tải', value: 'normal', options: [['normal', 'bình thường'], ['over', 'vượt 2000 req/s']] },
        { id: 'target', label: 'service đích', value: 'ok', options: [['ok', 'khỏe'], ['slow', 'chậm quá timeout route']] },
      ],
      controls: [
        { label: 'Request hợp lệ', desc: 'Token đúng, account sống: đi qua cả bốn bộ lọc và nhận thêm header danh tính.', run: () => flow({ token: 'ok', account: 'up', route: 'auth', load: 'normal', target: 'ok' }) },
        { label: 'Bốn cách bị chặn', desc: 'Mỗi bộ lọc chặn một lần: 429, 401, 503, 504.', run: blocks },
        { label: 'Route công khai và nội bộ', desc: '/health đi mà không cần token; /internal và /docs bị 404 ngay tại cổng.', run: special },
        { label: 'Tự chọn điều kiện', adv: true, desc: 'Gửi một request với đúng các điều kiện đang chọn ở mục Tự thử.', run: () => flow({ token: s.opt('token'), account: s.opt('account'), route: s.opt('route'), load: s.opt('load'), target: s.opt('target') }) },
      ],
      onReset: () => { if (panel) paint(null); },
      intro: 'Chọn một kịch bản, rồi bấm Bước tiếp để request đi qua từng bộ lọc.',
      foot: 'Mô phỏng theo envoy/envoy.yaml. Mã và thân lỗi lấy từ local_reply_config.',
    });

    panel = document.createElement('div');
    panel.id = PANEL_ID;
    host.querySelector('.stage').after(panel);

    const F = ['rl', 'jw', 'ex', 'rt'];
    const BACK_Y = 205;
    const back = (id, color, label) => s.send(id, 'cl', { color, label, ms: 650, via: [[s.N[id].cx, BACK_Y], [48, BACK_Y]] });
    const clearAll = () => { F.concat(['cl', 'sv', 'kc', 'ac']).forEach(i => { s.state(i, ''); }); F.forEach(i => s.badge(i, '')); };

    function paint(r) {
      if (!r) { panel.innerHTML = '<div class="mono" style="padding:10px 14px;color:var(--muted);font-size:12px;border-top:1px solid var(--line)">kết quả và header sẽ hiện ở đây sau khi request chạy</div>'; return; }
      const row = (k, v, c) => `<div style="display:flex;gap:8px;padding:1px 0"><span style="color:var(--muted);min-width:150px">${k}</span><span style="color:${c || 'var(--ink2)'}">${v}</span></div>`;
      let h = `<div style="padding:12px 16px;border-top:1px solid var(--line);display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">`;
      h += `<div><div class="mono" style="color:var(--muted);font-size:12px;margin-bottom:6px">kết quả</div><div class="mono" style="font-size:13px"><span class="tag ${r.cls}">${r.code}</span> ${r.body}</div></div>`;
      h += `<div><div class="mono" style="color:var(--muted);font-size:12px;margin-bottom:6px">header trên request tới service</div><div class="mono" style="font-size:12px">${r.headers || '<span style="color:var(--muted)">không có: request không tới service</span>'}</div></div></div>`;
      panel.innerHTML = h;
      panel.querySelectorAll('.hk').forEach(() => {});
    }
    const hdr = (k, v, add) => `<div><span style="color:${add ? 'var(--ok)' : 'var(--muted)'}">${add ? '+ ' : '× '}</span>${k}: ${v}</div>`;
    const AUTH_H = hdr('x-account-id', '0194…(uuid)', 1) + hdr('x-home-id', '0194…(uuid)', 1) + hdr('x-home-role', 'owner', 1) + hdr('x-home-detail', 'full', 1) + hdr('x-home-demo', 'false', 1) + hdr('x-home-owner', 'true', 1) + hdr('x-consents', 'wappi,email', 1) + hdr('x-user-roles', 'user', 1) + hdr('x-gateway-key', '*** (ghi đè)', 1) + hdr('x-client-ip', '203.0.113.7', 1);
    const PUB_H = hdr('x-account-id, x-home-*, x-consents, x-jwt-payload', 'do client gửi: bị xóa', 0) + hdr('x-gateway-key', '*** (ghi đè)', 1) + hdr('x-client-ip', '203.0.113.7', 1);

    const J = (code, detail) => `{"code":"${code}","detail":"${detail}"}`;
    const BAD = {
      429: ['rl', 'c4', 'gateway_busy', 'Too many requests', 'Cổng đã nhận hơn 2 000 request trong giây này. Thùng token hết. Trả <b>429 gateway_busy</b> ngay, chưa tốn công kiểm token.'],
      401: ['jw', 'c4', 'invalid_credentials', 'Could not validate credentials', ''],
      503: ['ex', 'c503', 'gateway_unavailable', 'A service behind the gateway did not answer', 'Account không trả lời trong 2 s. Vì <code>failure_mode_allow: false</code> (fail-closed), Envoy không cho request đi tiếp mà trả <b>503 gateway_unavailable</b>.'],
      504: ['rt', 'c504', 'gateway_timeout', 'A service behind the gateway took too long to answer', 'Service đích không trả lời trong timeout của route (15 s với route mặc định). Envoy ngắt và trả <b>504 gateway_timeout</b>.'],
    };

    // cond: {token, account, route, load, target}; terse: fewer say beats
    async function flow(c, terse) {
      clearAll(); paint(null);
      const pub = c.route === 'public', internal = c.route === 'internal';
      const path = internal ? '/api/v1/internal/homes/H1' : pub ? '/api/v1/health' : '/api/v1/energy/overview';
      const tokTxt = { ok: 'token hợp lệ', missing: 'không có token', expired: 'token hết hạn (exp đã qua)', badsig: 'token sai chữ ký' }[c.token];
      const say = (h, force) => { if (!terse || force) s.say(h); };
      say(`Client gửi <b>GET ${path}</b>, ${pub || internal ? 'không kèm token' : tokTxt}. Request đến cổng Envoy, vào bộ lọc đầu tiên.`);
      s.log(`→ GET ${path}  ${pub || internal ? '' : c.token === 'missing' ? '(không có Authorization)' : 'Authorization: Bearer <jwt>'}`, 't');
      s.state('cl', 'active');
      await s.send('cl', 'rl', { ms: 600 });
      // 1 rate limit
      s.state('rl', 'active');
      say('<b>Bộ lọc 1, local_ratelimit</b>: thùng token còn chỗ không? Cả cổng chỉ nhận 2 000 request mỗi giây.');
      await s.wait(500);
      if (c.load === 'over') return block(429, 'rl');
      s.badge('rl', 'qua', 'ok'); s.state('rl', 'ok'); s.log('local_ratelimit: còn token, qua', 'ok');
      // 2 jwt
      if (pub || internal) {
        s.state('jw', 'off'); s.state('ex', 'off');
        s.badge('jw', 'tắt', 'mute'); s.badge('ex', 'tắt', 'mute');
        say(internal ? 'Route <code>/api/v1/internal</code> và <code>/docs</code> tắt cả <code>jwt_authn</code> lẫn <code>ext_authz</code> và là <code>direct_response</code>: Envoy tự trả lời <b>404</b>, không chuyển tới service nào.' : 'Route công khai đã tắt <code>jwt_authn</code> và <code>ext_authz</code> trong cấu hình: không cần token, không hỏi account. Envoy xóa mọi header danh tính do client tự gửi.');
        s.log(`${path}: jwt_authn và ext_authz tắt theo route`, 't');
        await s.send('rl', 'rt', { ms: 800, via: [[168, 100], [510, 100]] });
        s.state('rt', 'active'); await s.wait(400);
        if (internal) { s.state('rt', 'err'); s.badge('rt', '404', 'err'); s.log('router: direct_response 404 (không có cluster)', 'err'); await back('rt', 'err', '404'); return finish(404, 'c4', '(thân rỗng) route không được phục vụ ra ngoài', 'rt', null, 'Client nhận <b>404</b> ngay tại cổng. Nó không biết route này có tồn tại không. Với <code>/docs</code> và <code>/openapi.json</code> cũng vậy, kể cả viết <code>//docs</code> vì Envoy chuẩn hóa đường dẫn.'); }
      } else {
        await s.send('rl', 'jw', { ms: 500 });
        s.state('jw', 'active');
        say(`<b>Bộ lọc 2, jwt_authn</b>: kiểm token trong <code>Authorization: Bearer</code>: chữ ký, <code>iss</code>, <code>aud</code>, <code>exp</code>. Khóa công khai lấy từ Keycloak, đã được <b>nhớ 3 600 s</b> nên không gọi Keycloak mỗi request.`);
        await s.wait(600);
        if (c.token !== 'ok') {
          const why = { missing: 'không có header Authorization', expired: 'exp đã qua', badsig: 'chữ ký không khớp khóa công khai' }[c.token];
          s.log(`jwt_authn: ${why}`, 'err');
          return block(401, 'jw', why);
        }
        s.badge('jw', 'qua', 'ok'); s.state('jw', 'ok'); s.log('jwt_authn: chữ ký, iss, aud, exp đều đúng; payload vào x-jwt-payload', 'ok');
        // 3 ext_authz
        await s.send('jw', 'ex', { ms: 500 });
        s.state('ex', 'active'); s.state('ac', 'active');
        say('<b>Bộ lọc 3, ext_authz</b>: Envoy hỏi <b>account</b> "người này thuộc nhà nào, vai trò gì, còn hoạt động không?". Chờ tối đa <b>2 s</b>.');
        s.log('ext_authz → account: GET /api/v1/internal/authz/energy/overview  x-service-key, x-jwt-payload', 't');
        await s.send('ex', 'ac', { color: 'info', label: 'ai đây?', ms: 650 });
        if (c.account === 'dead') { await s.wait(700); s.state('ac', 'off'); s.log('ext_authz: không trả lời trong 2 s', 'err'); return block(503, 'ex'); }
        if (c.account === 'deleting') {
          await s.send('ac', 'ex', { color: 'err', label: '409', ms: 600 }); s.state('ac', '');
          s.state('ex', 'err'); s.badge('ex', '409', 'err');
          s.log('ext_authz: account từ chối 409 account_deleting', 'err');
          say('Account trả lời nhưng <b>từ chối</b>: tài khoản đang bị xóa (saga đang chạy). Đây không phải lỗi hạ tầng. Envoy chuyển <b>nguyên mã và thân của account</b> về client: <b>409 account_deleting</b>. JWT còn hạn nhưng vẫn không vào được.', true);
          await back('ex', 'err', '409');
          return finish(409, 'c4', J('account_deleting', 'This account is already being deleted'), 'ex', null, null, true);
        }
        await s.send('ac', 'ex', { color: 'ok', label: '200 + headers', ms: 650 }); s.state('ac', '');
        s.badge('ex', 'qua', 'ok'); s.state('ex', 'ok');
        s.log('account → 200  x-account-id, x-home-id, x-home-role, x-home-detail, x-consents', 'ok');
        say('Account trả 200 kèm header danh tính: <code>x-account-id</code>, <code>x-home-id</code>, <code>x-home-role</code>, <code>x-home-detail</code>, <code>x-consents</code>. Envoy sẽ gắn chúng vào request, và <b>ghi đè</b> <code>x-gateway-key</code> (xem khung header bên dưới).');
        await s.send('ex', 'rt', { ms: 500 });
      }
      // 4 router
      s.state('rt', 'active');
      say('<b>Bộ lọc 4, router</b>: chọn cluster theo đường dẫn, áp timeout của route (15 s với route mặc định) rồi chuyển request đi.');
      s.log(`router: ${path} → cluster api, timeout 15 s`, 't');
      await s.send('rt', 'sv', { ms: 650 });
      s.state('sv', 'active');
      if (c.target === 'slow') {
        await s.wait(900); s.state('sv', 'warn');
        s.log('router: hết timeout của route, ngắt', 'err');
        return block(504, 'rt');
      }
      await s.wait(400); s.state('sv', 'ok'); s.badge('rt', 'qua', 'ok'); s.state('rt', 'ok');
      s.log('service đích: 200', 'ok');
      say('Service đích trả <b>200</b>. Câu trả lời đi ngược về client. Service tin header danh tính vì <code>x-gateway-key</code> đúng.', true);
      await s.send('sv', 'cl', { color: 'ok', label: '200', ms: 800, via: [[694, BACK_Y], [48, BACK_Y]] });
      return finish(200, 'ok', pub ? '{"status":"ok"}' : '{ …tổng quan nhà… }', null, pub ? PUB_H : AUTH_H);
    }

    async function block(code, id, why) {
      const [fid, cls, ecode, detail, text] = BAD[code];
      s.state(id, 'err'); s.badge(id, String(code), 'err');
      const txt = code === 401 ? `Token không qua: ${why}. Envoy trả <b>401</b> ngay, request không tới account hay service nào.` : text;
      s.say(txt);
      s.log(`${id === 'rl' ? 'local_ratelimit' : id === 'jw' ? 'jwt_authn' : id === 'ex' ? 'ext_authz' : 'router'} chặn → ${code}`, 'err');
      await back(id, 'err', String(code));
      s.log(`local_reply_config: ${J(ecode, detail)}`, 'err');
      s.say(`Thân lỗi do <code>local_reply_config</code> đổi thành cùng dạng <code>{code, detail}</code> với lỗi của service: <b>${ecode}</b>.`);
      return finish(code, cls, J(ecode, detail), id);
    }
    function finish(code, cls, body, at, headers, say2, spoken) {
      if (say2) s.say(say2);
      s.state('cl', code < 300 ? 'ok' : 'err');
      s.log(`← ${code} ${body}`, code < 300 ? 'ok' : 'err');
      paint({ code, cls, body: body.replace(/</g, '&lt;'), headers });
    }

    async function blocks() {
      s.say('Bốn request liên tiếp, mỗi request bị một bộ lọc khác chặn. Request đầu: cổng đang quá tải.');
      await flow({ token: 'ok', account: 'up', route: 'auth', load: 'over', target: 'ok' }, true);
      await s.wait(600); s.say('Request hai: token hết hạn. Tải đã bình thường nên qua bộ lọc 1, nhưng JWT không qua.');
      await flow({ token: 'expired', account: 'up', route: 'auth', load: 'normal', target: 'ok' }, true);
      await s.wait(600); s.say('Request ba: token hợp lệ nhưng account đã dừng. JWT qua, ext_authz không hỏi được.');
      await flow({ token: 'ok', account: 'dead', route: 'auth', load: 'normal', target: 'ok' }, true);
      await s.wait(600); s.say('Request bốn: mọi thứ đúng nhưng service đích chậm hơn timeout của route.');
      await flow({ token: 'ok', account: 'up', route: 'auth', load: 'normal', target: 'slow' }, true);
      s.say('Bốn lỗi, bốn bộ lọc: <b>429 → 401 → 503 → 504</b>, đúng thứ tự khai báo. Cả bốn đều có thân <code>{code, detail}</code>.');
    }
    async function special() {
      await flow({ token: 'missing', account: 'up', route: 'public', load: 'normal', target: 'ok' });
      await s.wait(500); s.say('Giờ client thử gọi route nội bộ từ bên ngoài.');
      await flow({ token: 'ok', account: 'up', route: 'internal', load: 'normal', target: 'ok' });
    }
    paint(null);
  }
}
