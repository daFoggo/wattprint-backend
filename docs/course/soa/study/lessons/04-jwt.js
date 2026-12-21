/* Bài 04: JWT và Keycloak. Facts: access token 900 s, refresh-token rotation (keycloak/realm/wattprint-realm.json,
 * docs/system/auth/keycloak.md); Envoy jwt_authn checks signature (RS256 via JWKS, cache_duration 3600s), iss, aud, exp
 * (envoy/envoy.yaml); account /internal/authz then checks typ and azp and answers 409 account_deleting or 403 inactive_user.
 * The token below is a made-up example: its "signature" is a toy hash, not a real RSA signature. */
{
  WP.lesson({
    id: 'jwt', n: 4, group: 'Kiến trúc', nav: 'JWT và Keycloak',
    title: 'JWT và Keycloak: chứng minh "tôi là ai" mà không hỏi lại mật khẩu',
    slides: [5], req: 'Cộng 0,25 · JWT tại gateway',
    lead: 'Đăng nhập một lần ở Keycloak, nhận một tấm vé có chữ ký. Mỗi request sau chỉ cần xuất trình vé, và Envoy kiểm vé bằng khóa công khai mà không phải hỏi lại Keycloak. Bài này cho thấy vé làm bằng gì, vì sao giả không được, và vì sao vẫn cần ext_authz.',
    html: `
<h2><span class="h">#</span>Vấn đề: chứng minh danh tính mỗi request</h2>
<p>HTTP không nhớ ai là ai: mỗi request là một lần gọi mới. Nếu bắt người dùng gửi mật khẩu cho mọi request thì mật khẩu đi lại khắp nơi và mọi service phải biết cách kiểm. Cách hiện đại: <b>đăng nhập một lần</b> ở nơi chuyên trách, nhận một <b>token</b> (vé), rồi gửi vé đó đi.</p>
<div class="analogy"><b>Ví dụ đời thường</b> Vé vào cổng khu vui chơi có dấu in của ban tổ chức. Bảo vệ ở mỗi trò chơi không cần gọi về quầy bán vé: chỉ nhìn dấu in để biết vé thật, và đọc hạn dùng ghi trên vé. Vé có dấu in nhưng bị sửa ngày thì dấu không còn khớp.</div>
<p><b>JWT</b> (JSON Web Token) là loại vé như vậy: một chuỗi chứa thông tin (tôi là ai, hết hạn lúc nào) kèm <b>chữ ký</b> của bên phát. <b>Keycloak</b> là phần mềm quản lý danh tính mà dự án dùng để đăng nhập và phát JWT.</p>

<h2><span class="h">#</span>Đăng nhập qua Keycloak</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Khái niệm</th><th>Trong WattPrint</th></tr></thead>
<tbody>
<tr><td><b>Realm</b> (vùng quản lý người dùng)</td><td>Một realm tên <code>wattprint</code>, nạp từ <code>keycloak/realm/wattprint-realm.json</code></td></tr>
<tr><td><b>Client</b> (ứng dụng được phép đăng nhập)</td><td><code>wattprint-web</code> (dashboard Next.js), <code>wattprint-mobile</code> (Expo, PKCE), <code>wattprint-api</code> (chỉ nhận token, tên của nó là <code>aud</code>)</td></tr>
<tr><td><b>Access token</b></td><td>JWT gửi kèm mỗi request, sống <b>900 s</b> (15 phút)</td></tr>
<tr><td><b>Refresh token</b></td><td>Dùng đổi lấy access token mới khi hết hạn. Mỗi lần dùng được cấp cái mới (<b>rotation</b>), cái cũ vô hiệu</td></tr>
</tbody></table></div>
<p class="src">docs/system/auth/keycloak.md</p>
<p>Mật khẩu chỉ đi tới Keycloak, không bao giờ tới service của WattPrint. Ứng dụng khách nhận token rồi gửi <code>Authorization: Bearer &lt;access token&gt;</code> tới Envoy.</p>

<h2><span class="h">#</span>Bên trong một JWT</h2>
<p>JWT gồm ba phần nối bằng dấu chấm: <code>header.payload.signature</code>. Hai phần đầu là JSON mã hóa <b>base64url</b>. Đây là cách đóng gói, <b>không phải mã hóa bí mật</b>: ai cũng đọc được, nên không đặt mật khẩu vào token.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Phần</th><th>Chứa gì</th></tr></thead>
<tbody>
<tr><td><b>header</b></td><td>Thuật toán ký (<code>alg: RS256</code>) và mã khóa (<code>kid</code>) để biết dùng khóa công khai nào</td></tr>
<tr><td><b>payload</b></td><td>Các <b>claim</b>: <code>iss</code> ai phát (issuer), <code>aud</code> phát cho ai (audience), <code>exp</code> hết hạn lúc nào, <code>sub</code> người dùng nào</td></tr>
<tr><td><b>signature</b></td><td>Chữ ký của Keycloak trên <code>header.payload</code>. Sửa dù một ký tự thì chữ ký không còn khớp</td></tr>
</tbody></table></div>
<p>Envoy kiểm bốn thứ: <b>chữ ký</b> đúng, <code>iss</code> đúng Keycloak của mình, <code>aud</code> là <code>wattprint-api</code>, và <code>exp</code> chưa qua. Sai bất kỳ thứ nào thì <b>401</b>.</p>

<h2><span class="h">#</span>Ký bất đối xứng: vì sao Envoy không cần hỏi Keycloak</h2>
<p>Dự án dùng <b>RS256</b>, tức ký <b>bất đối xứng</b>: một cặp khóa. <b>Khóa bí mật</b> (private) chỉ Keycloak giữ và dùng để ký. <b>Khóa công khai</b> (public) ai cũng lấy được và chỉ dùng để <b>kiểm</b> chữ ký, không ký được. Envoy lấy khóa công khai từ địa chỉ <b>JWKS</b> của Keycloak (danh sách khóa công khai) một lần rồi <b>nhớ 3 600 s</b> (<code>cache_duration: 3600s</code>).</p>
<div class="callout"><span class="t">ý chính</span><p>Mỗi request chỉ tốn một phép kiểm chữ ký tại chỗ, <b>không gọi mạng tới Keycloak</b>. Keycloak chậm hay bận cũng không làm chậm API. Kẻ giả mạo không có khóa bí mật nên không tạo được chữ ký khớp.</p></div>
<div class="callout warn"><span class="t">đối lập với đối xứng</span><p>Nếu ký đối xứng (HS256, một khóa chung), mọi nơi kiểm token cũng giữ khóa đủ để <i>ký</i> token, tức một service bị lộ là giả được mọi người dùng. Bất đối xứng tránh điều đó.</p></div>

<h2><span class="h">#</span>JWT không thu hồi được, nên còn ext_authz</h2>
<p>Vé đã in thì còn hạn tới khi hết hạn: Keycloak không "gọi lại" được các JWT đã phát. Nếu chỉ có <code>jwt_authn</code>, người bị khóa tài khoản vẫn gọi được API tới 15 phút. Vì vậy sau khi token hợp lệ, <code>ext_authz</code> hỏi <b>account</b> trạng thái hiện tại mỗi request. Account từ chối thì Envoy trả lỗi của account, ví dụ <b>409 <code>account_deleting</code></b> (đang xóa tài khoản) hoặc <b>403 <code>inactive_user</code></b>.</p>
<p>Account cũng kiểm hai claim mà Envoy không kiểm: <code>typ</code> phải là <code>Bearer</code> và <code>azp</code> phải thuộc các client của dự án.</p>
<p><b>Khách demo</b>: người chưa có tài khoản xem nhà mẫu bằng tài khoản khách. Account tạo một người dùng Keycloak thật, vai trò <code>viewer</code>, sống <b>24 giờ</b>, nên khách đi qua đúng chuỗi kiểm tra như người thật.</p>

<h2><span class="h">▶</span>Mô phỏng: giải phẫu JWT và kiểm chữ ký</h2>
<p>Bấm vào ba phần của token để xem giải thích. Rồi chạy các kịch bản bên dưới. Token trong hình là <b>token giả</b> để học.</p>
<div class="sim" data-sim="jwt" data-title="Một JWT và đường Envoy kiểm nó"></div>

<h2><span class="h">▶</span>Thuyết trình (phần JWT của slide 5)</h2>
<div class="say"><div class="h"><span>Slide 5 · phần JWT · khoảng 30 giây, nói khi chỉ bộ lọc thứ hai</span><span>người nói: Hà</span></div><div class="b">
<p><span class="cue">chỉ khối "Kiểm JWT" và mũi tên tới Keycloak</span> Người dùng đăng nhập ở Keycloak và nhận JWT ký bằng RS256. Keycloak giữ khóa bí mật. Envoy lấy khóa công khai qua JWKS và nhớ một giờ, nên mỗi request chỉ kiểm chữ ký, issuer, audience và hạn dùng tại chỗ, không gọi Keycloak. Sai thì 401.</p>
<p>JWT không thu hồi ngay được, nên bước sau là <code>ext_authz</code> hỏi account trạng thái hiện tại. Tài khoản đang xóa thì account từ chối <code>409 account_deleting</code> dù token còn hạn.</p>
</div></div>
`,
    sims: { jwt: mountJwt },
    qa: [
      { q: 'Vì sao Envoy kiểm được JWT mà không cần gọi Keycloak mỗi request?', who: 'Hà', a: '<p>JWT ký bằng RS256: Keycloak ký bằng khóa bí mật, ai có khóa công khai cũng kiểm được chữ ký. Envoy lấy khóa công khai qua JWKS một lần và nhớ 3 600 s (<code>cache_duration</code>). Mỗi request chỉ là một phép kiểm chữ ký tại chỗ, cộng kiểm <code>iss</code>, <code>aud</code>, <code>exp</code>.</p>' },
      { q: 'Nếu ai đó sửa payload của token, ví dụ đổi sub sang người khác, chuyện gì xảy ra?', who: 'Hà', a: '<p>Chữ ký được tính trên <code>header.payload</code>. Sửa một ký tự là chữ ký không còn khớp, <code>jwt_authn</code> trả 401 <code>invalid_credentials</code>. Kẻ sửa không có khóa bí mật nên không ký lại được. Đã thử: token giả <code>abc.def.ghi</code> cũng nhận 401.</p>' },
      { q: 'JWT có mã hóa nội dung không? Có nên để thông tin nhạy cảm trong đó không?', who: 'Giang', a: '<p>Không. Header và payload chỉ là base64url của JSON, ai cũng giải ra đọc được. Chữ ký bảo đảm <b>không bị sửa</b> chứ không bảo đảm <b>bí mật</b>. Vì vậy không đặt mật khẩu hay dữ liệu nhạy cảm vào token.</p>' },
      { q: 'Tài khoản bị khóa nhưng token còn hạn 10 phút. Có gọi được API không?', who: 'Hà', a: '<p>Không. JWT qua bộ lọc kiểm token, nhưng <code>ext_authz</code> hỏi account mỗi request. Account thấy người dùng không hoạt động thì trả 403 <code>inactive_user</code>, hoặc 409 <code>account_deleting</code> khi saga xóa tài khoản đang chạy. Đây là lý do cần cả hai lớp: JWT cho tốc độ, ext_authz cho trạng thái mới nhất.</p>' },
      { q: 'Access token sống bao lâu và hết hạn thì sao?', who: 'Giang', a: '<p>900 s (15 phút). Hết hạn thì <code>exp</code> đã qua và Envoy trả 401. Ứng dụng dùng refresh token để xin access token mới; web làm việc này ở proxy khi còn dưới 60 s. Refresh token có rotation: mỗi lần dùng nhận cái mới và cái cũ không dùng lại được.</p>' },
      { q: 'Khách demo có JWT thật không?', who: 'Giang', a: '<p>Có. Account tạo một người dùng Keycloak thật, vai trò viewer, sống 24 giờ, rồi cấp token qua client <code>wattprint-web</code>. Vì vậy khách đi qua đúng Envoy và ext_authz như người dùng thật; điểm khác là quyền chỉ đọc (<code>home_read_only</code> khi ghi).</p>' },
    ],
    quiz: [
      { q: 'Ai giữ khóa bí mật dùng để ký JWT?', o: ['Envoy', 'Keycloak', 'account', 'Ứng dụng khách'], a: 1, why: 'RS256 bất đối xứng: Keycloak giữ khóa bí mật để ký. Envoy chỉ có khóa công khai lấy từ JWKS, đủ để kiểm chứ không ký được.' },
      { q: 'Envoy nhớ khóa công khai của Keycloak bao lâu?', o: ['900 s', '24 giờ', '3 600 s', 'Không nhớ, gọi Keycloak mỗi request'], a: 2, why: '<code>cache_duration: 3600s</code> trong <code>jwt_authn</code>. 900 s là hạn của access token; 24 giờ là tuổi thọ khách demo.' },
      { q: 'Sửa một ký tự trong payload của JWT rồi gửi. Kết quả?', o: ['200, vì payload là JSON hợp lệ', '401, vì chữ ký không còn khớp', '403, vì thiếu quyền', '503, vì Keycloak không trả lời'], a: 1, why: 'Chữ ký tính trên header.payload. Đổi nội dung thì chữ ký sai, và kẻ sửa không có khóa bí mật để ký lại.' },
      { q: 'Vì sao đã có jwt_authn rồi mà vẫn cần ext_authz?', o: ['jwt_authn chậm nên cần bản dự phòng', 'JWT không thu hồi ngay được: ext_authz hỏi account trạng thái hiện tại (khóa, đang xóa) và lấy vai trò trong nhà', 'ext_authz kiểm chữ ký chính xác hơn', 'Để mã hóa lại token'], a: 1, why: 'Token đã phát còn hợp lệ tới <code>exp</code>. Trạng thái tài khoản và vai trò trong nhà nằm ở account, nên cần hỏi mỗi request.' },
      { q: 'Phát biểu nào về nội dung JWT đúng?', o: ['Payload được mã hóa, chỉ Keycloak đọc được', 'Payload chỉ là base64url của JSON, ai cũng đọc được', 'Payload nằm trong header', 'Payload chứa mật khẩu đã băm'], a: 1, why: 'JWT bảo đảm toàn vẹn (chữ ký), không bảo đảm bí mật. Đừng để dữ liệu nhạy cảm trong token.' },
      { q: 'Token hợp lệ, còn hạn, nhưng người dùng đang bị xóa tài khoản. Request nhận?', o: ['200', '401 invalid_credentials', '409 account_deleting (do account trả qua ext_authz)', '504 gateway_timeout'], a: 2, why: '<code>jwt_authn</code> cho qua, <code>ext_authz</code> thấy saga xóa đang chạy và account trả 409; Envoy chuyển nguyên về client.' },
    ],
  });

  // toy signature: NOT cryptography. Stands for "only the holder of the private key can produce this".
  const SECRET = 'khoa-bi-mat-cua-keycloak';
  function toySig(s) {
    let h = 2166136261;
    for (const ch of s + SECRET) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
    let out = '';
    for (let i = 0; i < 6; i++) { h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0; out += h.toString(36); }
    return out.slice(0, 43);
  }
  const b64u = o => btoa(JSON.stringify(o)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');

  function mountJwt(host) {
    const NOW = 1766400000;
    const header = { alg: 'RS256', typ: 'JWT', kid: 'k1' };
    const payload = { iss: 'http://localhost:21095/realms/wattprint', aud: 'wattprint-api', sub: 'a1b2c3d4-0000-0000-0000-demo00000001', exp: NOW + 900, azp: 'wattprint-web', typ: 'Bearer' };
    const tk = { h: b64u(header), p: b64u(payload), mark: -1 };
    tk.sig = toySig(`${tk.h}.${tk.p}`);
    let panel, sel = 'p', sim, jwksCached = false;

    const EXPL = {
      h: ['header', 'Cho Envoy biết cách kiểm: <code>alg: RS256</code> (ký bất đối xứng) và <code>kid</code>, mã của khóa công khai cần dùng.', header],
      p: ['payload', 'Các <b>claim</b>. Envoy kiểm 3 claim: <code>iss</code> (ai phát, phải là Keycloak của mình), <code>aud</code> (phát cho API này), <code>exp</code> (hạn dùng, giây UNIX). <code>sub</code> là người dùng nào. <code>azp</code> và <code>typ</code> do account kiểm sau đó.', payload],
      s: ['signature', 'Chữ ký của Keycloak trên chuỗi <code>header.payload</code>, tạo bằng khóa bí mật. Envoy dùng khóa công khai kiểm xem nó có khớp không. Ở đây chữ ký là hàm băm đồ chơi để minh họa, không phải RSA thật.', null],
    };
    const COLORS = { h: 'var(--info)', p: 'var(--brand)', s: 'var(--warn)' };

    function paint() {
      if (!panel) return;
      const part = (k, text) => {
        let body = text;
        if (k === 'p' && tk.mark >= 0) body = `${text.slice(0, tk.mark)}<mark style="background:var(--err-bg);color:var(--err);font-weight:700">${text[tk.mark]}</mark>${text.slice(tk.mark + 1)}`;
        return `<button type="button" data-k="${k}" style="all:unset;cursor:pointer;color:${COLORS[k]};border-bottom:2px solid ${sel === k ? COLORS[k] : 'transparent'};word-break:break-all">${body}</button>`;
      };
      const [name, text, obj] = EXPL[sel];
      let json = '';
      if (obj) {
        const o = tk.mark >= 0 && sel === 'p' ? (() => { try { return JSON.parse(atob(tk.p.replace(/-/g, '+').replace(/_/g, '/'))); } catch { return { '(lỗi)': 'payload không còn là JSON hợp lệ' }; } })() : obj;
        json = Object.entries(o).map(([k, v]) => `<div><span style="color:var(--muted)">${k}</span>: ${typeof v === 'number' ? v + ' (còn ' + (v - NOW) + ' s)' : v}</div>`).join('');
      }
      panel.innerHTML = `<div style="padding:12px 16px;border-top:1px solid var(--line)">
        <div class="mono" style="color:var(--muted);font-size:12px;margin-bottom:6px">token giả · bấm vào từng phần</div>
        <div class="mono" style="font-size:13px;line-height:1.6">${part('h', tk.h)}<span style="color:var(--muted)">.</span>${part('p', tk.p)}<span style="color:var(--muted)">.</span>${part('s', tk.sig)}</div>
        <div style="margin-top:10px"><b style="color:${COLORS[sel]}">${name}</b> · ${text}</div>
        ${json ? `<div class="mono" style="margin-top:8px;font-size:12px">${json}</div>` : ''}</div>`;
      panel.querySelectorAll('button[data-k]').forEach(b => b.addEventListener('click', () => { sel = b.dataset.k; paint(); }));
    }

    const clear = () => ['cl', 'kc', 'env', 'ac', 'sv'].forEach(i => sim.state(i, ''));
    const s = sim = WP.sim(host, {
      w: 760, h: 270,
      nodes: [
        { id: 'cl', x: 10, y: 107, w: 100, h: 56, label: 'Ứng dụng', sub: 'Web / Android', kind: 'client' },
        { id: 'kc', x: 300, y: 8, w: 140, h: 50, label: 'Keycloak', sub: 'giữ khóa bí mật', kind: 'ext' },
        { id: 'env', x: 300, y: 107, w: 140, h: 56, label: 'Envoy jwt_authn', sub: 'khóa công khai (cache)', kind: 'gw' },
        { id: 'ac', x: 300, y: 205, w: 140, h: 50, label: 'account', sub: 'ext_authz' },
        { id: 'sv', x: 620, y: 107, w: 120, h: 56, label: 'service đích', sub: 'energy, ...' },
      ],
      edges: [
        { a: 'cl', b: 'kc', dash: true, label: 'đăng nhập' },
        { a: 'cl', b: 'env' },
        { a: 'env', b: 'kc', dash: true, arrow: false, label: 'JWKS 1 lần', lx: 50 },
        { a: 'env', b: 'ac', dash: true },
        { a: 'env', b: 'sv' },
      ],
      controls: [
        { label: 'Đăng nhập rồi gọi API', desc: 'Keycloak ký token, Envoy kiểm bằng khóa công khai và chỉ lấy khóa một lần.', run: normal },
        { label: 'Sửa 1 ký tự payload', desc: 'Kẻ giả mạo sửa token: chữ ký không khớp, 401.', run: tamper },
        { label: 'Token hết hạn', desc: 'exp đã qua: 401; ứng dụng đổi refresh token lấy token mới.', run: expired },
        { label: 'Token đúng nhưng đang xóa tài khoản', desc: 'JWT hợp lệ vẫn bị account từ chối, vì JWT không thu hồi được.', run: deleting },
      ],
      onReset: () => { tk.p = b64u(payload); tk.sig = toySig(`${tk.h}.${tk.p}`); tk.mark = -1; paint(); },
      intro: 'Chọn một kịch bản rồi bấm Bước tiếp. Bấm vào các phần của token ở dưới hình để đọc giải thích.',
      foot: 'Token và chữ ký là đồ chơi để minh họa. Thật: RS256, Envoy lấy khóa từ JWKS, cache_duration 3600 s.',
    });
    panel = document.createElement('div');
    host.querySelector('.stage').after(panel);

    async function login() {
      clear(); sim.state('cl', 'active'); sim.state('kc', 'active');
      sim.say('Người dùng <b>đăng nhập ở Keycloak</b>. Mật khẩu chỉ đi tới Keycloak, không tới service nào của WattPrint.');
      sim.log('→ Keycloak: đăng nhập (PKCE), realm wattprint', 't');
      await sim.send('cl', 'kc', { label: 'đăng nhập', ms: 700 });
      sim.say('Keycloak <b>ký</b> access token bằng <b>khóa bí mật</b> và trả về cùng một refresh token. Access token sống 900 s.');
      sim.log('← access_token (RS256, 900 s) + refresh_token', 'ok');
      await sim.send('kc', 'cl', { color: 'ok', label: 'JWT', ms: 700 });
      sim.state('kc', '');
    }
    async function call(who) {
      sim.state('cl', 'active'); sim.state('env', 'active');
      sim.say(`Ứng dụng gọi API với <code>Authorization: Bearer &lt;JWT&gt;</code>${who || ''}. Request tới <b>Envoy</b>.`);
      sim.log('→ GET /api/v1/energy/overview  Authorization: Bearer <jwt>', 't');
      await sim.send('cl', 'env', { label: 'Bearer', ms: 650 });
    }
    async function jwks() {
      if (!jwksCached) {
        sim.say('Lần đầu Envoy chưa có khóa công khai, nên lấy từ <b>JWKS</b> của Keycloak, rồi <b>nhớ 3 600 s</b>.');
        sim.state('kc', 'active');
        await sim.send('env', 'kc', { color: 'info', label: 'JWKS?', ms: 600 }); await sim.send('kc', 'env', { color: 'ok', label: 'khóa công khai', ms: 600 });
        sim.log('jwt_authn: tải JWKS, cache 3600 s', 'info'); sim.state('kc', ''); jwksCached = true;
      } else sim.log('jwt_authn: dùng khóa công khai đã nhớ, không gọi Keycloak', 'ok');
    }
    async function normal() {
      clear(); jwksCached = false;
      await login(); await call();
      await jwks();
      sim.say('Envoy kiểm <b>chữ ký</b> bằng khóa công khai, rồi <code>iss</code>, <code>aud</code>, <code>exp</code>. Cả bốn đúng: token hợp lệ.');
      sim.log('jwt_authn: chữ ký, iss, aud, exp đúng', 'ok'); sim.state('env', 'ok');
      sim.say('Tiếp theo <code>ext_authz</code> hỏi <b>account</b> vai trò trong nhà (bài 03). Account trả 200 kèm header danh tính.');
      sim.state('ac', 'active'); await sim.send('env', 'ac', { color: 'info', label: 'ai đây?', ms: 600 }); await sim.send('ac', 'env', { color: 'ok', label: '200', ms: 600 }); sim.state('ac', '');
      await sim.send('env', 'sv', { label: '+ headers', ms: 650 }); sim.state('sv', 'ok'); sim.log('← 200', 'ok');
      await sim.send('sv', 'cl', { color: 'ok', label: '200', ms: 800, via: [[560, 190], [60, 190]] });
      sim.say('Request thứ hai: Envoy <b>không gọi Keycloak nữa</b>, chỉ kiểm chữ ký bằng khóa đã nhớ. Đây là lợi thế của chữ ký bất đối xứng.');
      clear(); await call(' (lần thứ hai)'); sim.log('jwt_authn: dùng khóa đã nhớ, không gọi Keycloak', 'ok'); sim.state('kc', 'off'); await sim.wait(900); sim.state('kc', '');
    }
    async function tamper() {
      clear(); sim.log('token gốc: chữ ký hợp lệ', 'ok');
      sim.say('Kẻ giả mạo muốn đổi người dùng. Hắn lấy payload, <b>sửa một ký tự</b> của <code>sub</code>, giữ nguyên chữ ký cũ.');
      const j = tk.p; const idx = Math.floor(j.length / 2);
      const c = j[idx] === 'A' ? 'B' : 'A';
      tk.p = j.slice(0, idx) + c + j.slice(idx + 1); tk.mark = idx; sel = 'p'; paint();
      sim.log(`payload: ký tự thứ ${idx + 1} đổi ${j[idx]} → ${c}`, 'warn');
      await sim.wait(500);
      await call(' (token đã bị sửa)');
      sim.say('Envoy tính lại chữ ký trên <code>header.payload</code> mới và so với chữ ký đính kèm. Hắn <b>không có khóa bí mật</b> nên không ký lại được: hai chữ ký khác nhau.');
      const want = toySig(`${tk.h}.${tk.p}`);
      sim.log(`chữ ký tính lại: ${want.slice(0, 10)}…  đính kèm: ${tk.sig.slice(0, 10)}…  KHÔNG KHỚP`, 'err');
      await sim.wait(500); sim.state('env', 'err');
      sim.say('<b>401</b>, thân <code>{"code":"invalid_credentials","detail":"Could not validate credentials"}</code>. Request không tới account hay service nào, và Envoy không cần hỏi Keycloak để biết.');
      await sim.send('env', 'cl', { color: 'err', label: '401', ms: 650, via: [[370, 190], [60, 190]] });
      sim.log('← 401 invalid_credentials', 'err');
    }
    async function expired() {
      clear();
      sim.say('Token này đã phát cách đây hơn 900 s: <code>exp</code> đã qua.');
      sim.log(`exp = ${NOW - 60} < bây giờ (${NOW})`, 'warn');
      await call(' (token hết hạn)');
      sim.state('env', 'err'); sim.log('jwt_authn: token hết hạn', 'err');
      sim.say('Chữ ký vẫn đúng nhưng <code>exp</code> đã qua, nên Envoy trả <b>401</b>.');
      await sim.send('env', 'cl', { color: 'err', label: '401', ms: 650, via: [[370, 190], [60, 190]] });
      sim.say('Ứng dụng dùng <b>refresh token</b> đổi lấy access token mới. Với <b>rotation</b>, refresh token cũ vô hiệu và nhận cái mới.');
      sim.state('kc', 'active'); await sim.send('cl', 'kc', { label: 'refresh', ms: 650 }); await sim.send('kc', 'cl', { color: 'ok', label: 'JWT mới', ms: 650 });
      sim.log('refresh: access_token mới (900 s), refresh_token mới (rotation)', 'ok');
      sim.state('kc', ''); await call(' (token mới)'); sim.state('env', 'ok'); sim.log('← 200', 'ok');
    }
    async function deleting() {
      clear();
      sim.say('Người dùng bấm xóa tài khoản. Saga bắt đầu và <b>khóa tài khoản trước</b>. JWT trong tay họ vẫn còn hạn.');
      await sim.wait(400);
      await call(' (còn hạn, chữ ký đúng)');
      await jwks();
      sim.state('env', 'ok'); sim.log('jwt_authn: token hợp lệ', 'ok');
      sim.say('<code>jwt_authn</code> cho qua: chữ ký, iss, aud, exp đều đúng. Nhưng JWT không thu hồi được, nên bước tiếp theo <code>ext_authz</code> hỏi account.');
      sim.state('ac', 'active'); await sim.send('env', 'ac', { color: 'info', label: 'ai đây?', ms: 600 });
      sim.log('account: saga xóa của user đang chạy', 'warn');
      sim.state('ac', 'err'); await sim.send('ac', 'env', { color: 'err', label: '409', ms: 600 });
      sim.say('Account từ chối: <b>409 account_deleting</b>. Envoy chuyển nguyên lỗi này về client. Nhờ lớp thứ hai, tài khoản đang xóa không gọi được API dù token còn hạn.');
      await sim.send('env', 'cl', { color: 'err', label: '409', ms: 650, via: [[370, 190], [60, 190]] });
      sim.log('← 409 {"code":"account_deleting"}', 'err');
    }
    paint();
  }
}
