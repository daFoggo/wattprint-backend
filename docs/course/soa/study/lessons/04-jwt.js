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

<h2><span class="h">#</span>Toàn cảnh: từ đăng nhập tới service</h2>
<p>Đọc từ trên xuống. Mỗi bước ghi rõ ai cầm gì, gửi gì và nhận lại gì.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>#</th><th>Ai → ai</th><th>Gửi gì</th><th>Nhận lại gì</th></tr></thead>
<tbody>
<tr><td>1</td><td>Người dùng → <b>Keycloak</b></td><td>Email và mật khẩu, nhập ở trang đăng nhập của Keycloak (theo luồng Authorization Code + PKCE)</td><td>Ba token: <b>access token</b> (JWT, 15 phút), <b>refresh token</b> (để lấy access token mới), <b>id token</b> (thông tin hiển thị)</td></tr>
<tr><td>2</td><td>Nơi giữ token</td><td colspan="2">Web: máy chủ Next.js cất token trong cookie <code>httpOnly</code>, nên JavaScript trên trình duyệt không đọc được. Android: app giữ token trong bộ nhớ an toàn của máy</td></tr>
<tr><td>3</td><td>Web/app → <b>Envoy</b></td><td>Chỉ <b>access token</b>, trong header <code>Authorization: Bearer &lt;JWT&gt;</code></td><td>(chưa trả, Envoy đang kiểm)</td></tr>
<tr><td>4</td><td>Envoy (<code>jwt_authn</code>)</td><td><b>Không gửi gì cho Keycloak theo từng request.</b> Envoy chỉ tải <b>khóa công khai</b> (JWKS) một lần rồi nhớ 1 giờ</td><td>Tự kiểm chữ ký, <code>iss</code>, <code>aud</code>, <code>exp</code>. Sai thì <b>401</b>. Đúng thì đọc được payload: <code>sub</code> (mã người dùng), <code>email</code>, <code>azp</code>, vai trò</td></tr>
<tr><td>5</td><td>Envoy → <b>account</b> (<code>ext_authz</code>)</td><td>Payload đã kiểm (header <code>x-jwt-payload</code>), method, đường dẫn và <code>X-Service-Key</code></td><td>Account kiểm <code>typ</code>, <code>azp</code>, tìm người dùng theo <code>sub</code> (lần đầu thì tạo hồ sơ), xem tài khoản còn hoạt động không và thuộc nhà nào. Trả 200 kèm <b>header danh tính</b>: <code>x-account-id</code>, <code>x-home-id</code>, <code>x-home-role</code>, <code>x-home-detail</code>, <code>x-consents</code>…</td></tr>
<tr><td>6</td><td>Envoy → <b>service</b></td><td>Request gốc + các header danh tính + <code>X-Gateway-Key</code></td><td>Service <b>không kiểm JWT lại</b>. Nó tin header danh tính vì có <code>X-Gateway-Key</code>, rồi áp quy tắc nghiệp vụ, ví dụ <code>x-home-role = viewer</code> mà sửa nhà thì <b>403 home_read_only</b></td></tr>
<tr><td>7</td><td>Sau 15 phút</td><td>Web/app gửi <b>refresh token</b> cho Keycloak (không qua Envoy)</td><td>Access token mới và refresh token mới, refresh token cũ hết hiệu lực</td></tr>
</tbody></table></div>
<div class="callout"><span class="t">nhớ một câu</span><p>Keycloak <b>phát vé</b> (JWT). Envoy <b>kiểm vé</b> bằng khóa công khai, không gọi Keycloak. account <b>tra hồ sơ</b> (người này là ai trong WattPrint, thuộc nhà nào, vai trò gì). Service chỉ đọc kết quả tra hồ sơ trong header.</p></div>
<div class="callout warn"><span class="t">dễ nhầm</span><p>Envoy <b>không đổi</b> token lấy thứ gì từ Keycloak. Thứ Envoy "nhận được" để chuyển đi là các header <code>x-account-id</code>, <code>x-home-*</code>, và chúng đến từ <b>account</b>, không đến từ Keycloak. JWT chỉ nói "người này là <code>sub</code> X". Chuyện X thuộc nhà nào là dữ liệu của WattPrint, nằm trong database của account.</p></div>
<p class="src">packages/auth (web) · envoy/envoy.yaml · services/account/account_service/routes/internal.py</p>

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

<h3>Khóa công khai kiểm được gì, và không làm gì</h3>
<p>Khóa công khai <b>không giải mã ra thông tin</b>, vì thông tin trong payload vốn không bị giấu: ai cũng đọc được bằng base64. Khóa công khai chỉ trả lời một câu: <b>chữ ký này có đúng do người giữ khóa bí mật tạo ra, trên đúng nội dung này không?</b></p>
<div class="scroll"><table class="stack">
<thead><tr><th>Bước</th><th>Keycloak (có khóa bí mật)</th><th>Envoy (chỉ có khóa công khai)</th></tr></thead>
<tbody>
<tr><td>1</td><td>Băm <code>header.payload</code> ra một con số, ví dụ <b>65</b></td><td>Cũng băm <code>header.payload</code> nhận được: ra <b>65</b></td></tr>
<tr><td>2</td><td>Ký: 65<sup>2753</sup> mod 3233 = <b>588</b>, gắn 588 vào cuối token</td><td>Mở chữ ký bằng khóa công khai: 588<sup>17</sup> mod 3233 = <b>65</b></td></tr>
<tr><td>3</td><td></td><td>So hai số: 65 = 65, vậy token <b>đúng do Keycloak ký</b> và <b>không bị sửa</b></td></tr>
</tbody></table></div>
<p>Đây là RSA đồ chơi với số nhỏ: khóa bí mật là 2753, khóa công khai là (17, 3233). Keycloak dùng RSA 2048 bit, nên từ khóa công khai không tính ngược ra được khóa bí mật. Sửa payload thì bước 1 của Envoy ra số khác 65, còn chữ ký 588 vẫn mở ra 65, nên không khớp và Envoy trả <b>401</b>. Kẻ sửa không có 2753 nên không tạo được chữ ký mới.</p>
<p>Khi chữ ký đã khớp, Envoy chỉ việc <b>đọc</b> các claim trong payload và so với cấu hình của mình: <code>iss</code> có bằng địa chỉ realm không, <code>aud</code> có chứa <code>wattprint-api</code> không, <code>exp</code> còn lớn hơn giờ hiện tại không. Đó là so sánh chuỗi và so sánh giờ, không cần hỏi ai.</p>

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
    let panel, carry, sel = 'p', sim, jwksCached = false;
    // "Gói tin đang đi": what the current hop actually carries, so each arrow has visible contents.
    const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
    function show(step, rows) {
      if (!carry) return;
      carry.innerHTML = `<div class="carry-h">gói tin đang đi · <b>${step}</b></div>` +
        `<div class="carry-b">${rows.map(([k, v, note]) => `<div><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span>${note ? `<span class="n">${esc(note)}</span>` : ''}</div>`).join('')}</div>`;
    }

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

    const clear = () => { ['cl', 'kc', 'env', 'ac', 'sv'].forEach(i => sim.state(i, '')); show('chưa chạy', [['', 'Bấm Bắt đầu: ô này hiện đúng nội dung của mũi tên đang chạy.']]); };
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
    carry = document.createElement('div'); carry.className = 'carry';
    host.querySelector('.view').after(carry); host.querySelector('.stage').after(panel); clear();

    async function login() {
      clear(); sim.state('cl', 'active'); sim.state('kc', 'active');
      sim.say('Người dùng <b>đăng nhập ở Keycloak</b>. Mật khẩu chỉ đi tới Keycloak, không tới service nào của WattPrint.');
      show('1 · người dùng → Keycloak', [['email', 'giang@…'], ['mật khẩu', '••••••••', 'nhập ở trang của Keycloak, WattPrint không bao giờ thấy']]);
      sim.log('→ Keycloak: đăng nhập (PKCE), realm wattprint', 't');
      await sim.send('cl', 'kc', { label: 'mật khẩu', ms: 700 });
      show('2 · Keycloak → ứng dụng: 3 token', [
        ['access_token', 'eyJhbGciOiJSUzI1NiIs…', 'JWT, sống 900 s. Thứ duy nhất dùng để gọi API'],
        ['refresh_token', 'eyJhbGciOiJIUzUxMiIs…', 'hết 15 phút thì đổi lấy access token mới'],
        ['id_token', 'eyJhbGciOiJSUzI1NiIs…', 'tên, email để hiển thị trên giao diện'],
      ]);
      sim.say('Keycloak <b>ký</b> access token bằng <b>khóa bí mật</b> và trả <b>3 token</b> (ô dưới hình). Web cất chúng trong cookie <code>httpOnly</code> ở máy chủ Next.js; Android cất trong SecureStore.');
      sim.log('← access_token (RS256, 900 s) + refresh_token + id_token', 'ok');
      await sim.send('kc', 'cl', { color: 'ok', label: '3 token', ms: 700 });
      sim.state('kc', '');
    }
    async function call(who) {
      sim.state('cl', 'active'); sim.state('env', 'active');
      sim.say(`Ứng dụng gọi API với <code>Authorization: Bearer &lt;JWT&gt;</code>${who || ''}. Request tới <b>Envoy</b>.`);
      show('3 · ứng dụng → Envoy', [['GET', '/api/v1/energy/overview'], ['Authorization', 'Bearer eyJhbGciOiJSUzI1NiIs…', 'chỉ access token, không gửi mật khẩu']]);
      sim.log('→ GET /api/v1/energy/overview  Authorization: Bearer <jwt>', 't');
      await sim.send('cl', 'env', { label: 'Bearer JWT', ms: 650 });
    }
    async function jwks() {
      if (!jwksCached) {
        show('4 · Envoy ↔ Keycloak (chỉ lần đầu)', [['GET', '…/realms/wattprint/protocol/openid-connect/certs'], ['←', '{ keys: [{ kid: "k1", kty: "RSA", n: "…", e: "AQAB" }] }', 'khóa công khai, nhớ 3 600 s']]);
        sim.say('Envoy <b>không gửi token cho Keycloak</b>. Lần đầu nó chỉ xin <b>khóa công khai</b> (JWKS), rồi <b>nhớ 3 600 s</b>.');
        sim.state('kc', 'active');
        await sim.send('env', 'kc', { color: 'info', label: 'JWKS?', ms: 600 }); await sim.send('kc', 'env', { color: 'ok', label: 'khóa công khai', ms: 600 });
        sim.log('jwt_authn: tải JWKS, cache 3600 s', 'info'); sim.state('kc', ''); jwksCached = true;
      } else sim.log('jwt_authn: dùng khóa công khai đã nhớ, không gọi Keycloak', 'ok');
    }
    async function normal() {
      clear(); jwksCached = false;
      await login(); await call();
      await jwks();
      show('5 · Envoy tự kiểm, không gọi ai', [
        ['chữ ký', 'khớp khóa công khai kid=k1  ✓'], ['iss', '…/realms/wattprint  ✓'], ['aud', 'wattprint-api  ✓'], ['exp', 'còn 900 s  ✓'],
        ['→ đọc được', 'sub, email, azp, typ, vai trò realm', 'payload đã được chứng thực'],
      ]);
      sim.say('Envoy kiểm <b>chữ ký</b> bằng khóa công khai, rồi <code>iss</code>, <code>aud</code>, <code>exp</code>. Đúng hết thì Envoy <b>tin được payload</b>. Nhưng payload chỉ nói "đây là <code>sub</code> a1b2…", chưa nói người này thuộc nhà nào.');
      sim.log('jwt_authn: chữ ký, iss, aud, exp đúng', 'ok'); sim.state('env', 'ok');
      show('6 · Envoy → account /internal/authz', [
        ['x-jwt-payload', '{"sub":"a1b2…","azp":"wattprint-web","typ":"Bearer",…}', 'payload Envoy vừa kiểm'],
        ['x-service-key', '***', 'chứng minh bên gọi là Envoy'],
        ['method + path', 'GET /api/v1/energy/overview'],
      ]);
      sim.say('<code>ext_authz</code> gửi <b>payload đã kiểm</b> sang <b>account</b>, vì chỉ account có dữ liệu "người này trong WattPrint là ai".');
      sim.state('ac', 'active'); await sim.send('env', 'ac', { color: 'info', label: 'payload', ms: 600 });
      show('7 · account → Envoy: 200 + header danh tính', [
        ['x-account-id', '9f1c…', 'tìm theo sub trong DB của account'], ['x-home-id', '3e7a…', 'nhà người này thuộc về'],
        ['x-home-role', 'owner', 'owner / member / viewer'], ['x-home-detail', 'full'], ['x-consents', 'wappi,email', 'đã đồng ý những gì'],
      ]);
      sim.say('Account kiểm <code>typ</code>, <code>azp</code>, tìm người dùng theo <code>sub</code>, xem tài khoản còn hoạt động không, rồi trả <b>200 kèm header danh tính</b>. Đây là thứ Envoy dùng cho phần sau.');
      await sim.send('ac', 'env', { color: 'ok', label: 'x-account-id, x-home-*', ms: 700 }); sim.state('ac', '');
      show('8 · Envoy → energy', [
        ['GET', '/api/v1/energy/overview'], ['x-account-id, x-home-*', '9f1c…, 3e7a…, owner …', 'từ account'],
        ['x-gateway-key', '***', 'chứng minh các header trên do cổng đặt'],
      ]);
      sim.say('Envoy gắn header danh tính và <code>X-Gateway-Key</code> rồi chuyển tới <b>energy</b>. Energy <b>không kiểm JWT lại</b>: nó đọc <code>x-home-id</code> để lấy đúng dữ liệu nhà, đọc <code>x-home-role</code> để áp quy tắc.');
      await sim.send('env', 'sv', { label: 'x-home-* + key', ms: 700 }); sim.state('sv', 'ok'); sim.log('← 200', 'ok');
      await sim.send('sv', 'cl', { color: 'ok', label: '200', ms: 800, via: [[560, 190], [60, 190]] });
      show('9 · request thứ hai', [['Keycloak', 'không được gọi', 'khóa công khai đã nhớ'], ['account', 'vẫn được hỏi', 'mỗi request, để có trạng thái mới nhất']]);
      sim.say('Request thứ hai: Envoy <b>không gọi Keycloak nữa</b>, chỉ kiểm chữ ký bằng khóa đã nhớ. account thì vẫn được hỏi mỗi request.');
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
