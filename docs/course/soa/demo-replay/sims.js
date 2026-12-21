/* One diagram per demo step, drawn with the study site's stage engine (study/stage.js, inlined by build.py).
 * Each entry is a WP.sim config plus run(s, T): s is the sim, T(text) prints the recorded terminal lines up to
 * the first not-yet-printed line that contains text, so the terminal follows the diagram.
 * Values come from runs/stepN.ansi, envoy/envoy.yaml (routes, ext_authz, connect_timeout 1s),
 * libs/wattprint_common/wattprint_common/http.py (ServiceClient) and events.py (exchanges, delivery limit). */
(() => {
  const pad = n => `request ${String(n).padStart(2)}`;

  // step 2 and 3: client -> Envoy (-> account ext_authz) -> service and back
  async function call(s, path, to, code, tone, { auth = true, authDown = false, ms = 240 } = {}) {
    await s.send('cl', 'gw', { label: path, ms });
    if (auth) {
      if (authDown) {
        const g = await s.send('gw', 'a', { label: 'ext_authz', color: 'info', ms, keep: true });
        await s.wait(700); // Envoy connect_timeout 1s: nobody answers
        g.remove();
        await s.send('gw', 'cl', { label: code, color: tone, ms });
        return;
      }
      await s.send('gw', 'a', { label: 'ext_authz', color: 'info', ms });
      await s.send('a', 'gw', { label: 'ok', color: 'ok', ms: ms * 0.8 });
    }
    await s.send('gw', to, { ms });
    await s.send(to, 'gw', { label: code, color: tone, ms: ms * 0.9 });
    await s.send('gw', 'cl', { label: code, color: tone, ms });
  }

  const step1 = {
    w: 760, h: 262,
    zones: [{ x: 150, y: 4, w: 604, h: 228, label: 'Docker local · 20 container chạy' }],
    nodes: [
      { id: 'cl', x: 8, y: 98, w: 118, h: 56, label: 'smoke_up.sh', sub: 'máy host', kind: 'client' },
      { id: 'gw', x: 176, y: 96, w: 110, h: 60, label: 'Envoy', sub: ':21093', kind: 'gw' },
      { id: 'a', x: 360, y: 30, w: 140, h: 44, label: 'account' },
      { id: 'e', x: 360, y: 80, w: 140, h: 44, label: 'energy', sub: 'container api' },
      { id: 'c', x: 360, y: 130, w: 140, h: 44, label: 'copilot' },
      { id: 'n', x: 360, y: 180, w: 140, h: 44, label: 'notification' },
      { id: 't', x: 580, y: 130, w: 140, h: 44, label: 'text2sql', sub: ':21101' },
    ],
    edges: [
      { a: 'cl', b: 'gw' }, { a: 'gw', b: 'a' }, { a: 'gw', b: 'e' }, { a: 'gw', b: 'c' }, { a: 'gw', b: 'n' },
      { a: 'c', b: 't', dash: true, arrow: false },
      { a: 'cl', b: 't', via: [[67, 248], [650, 248]], arrow: false, label: 'gọi thẳng 127.0.0.1:21101', lx: 300 },
    ],
    async run(s, T) {
      s.say('Stack đã chạy sẵn. <code>smoke_up.sh</code> kiểm từng phần.');
      T('container đang chạy');
      await s.wait(500);
      s.say('Docker báo 5 service <b>healthy</b> (ô xanh).');
      for (const [id, name] of [['e', 'api'], ['a', 'account'], ['c', 'copilot'], ['n', 'notification'], ['t', 'text2sql']]) {
        s.state(id, 'ok'); T('health ' + name); // green = healthy; a badge would collide with the box above
        await s.wait(260);
      }
      s.say('Gọi qua cổng Envoy và gọi thẳng text2sql.');
      await call(s, '/health', 'e', '200', 'ok', { auth: false });
      T('gateway');
      const t2s = [[67, 248], [650, 248]];
      await s.send('cl', 't', { label: '/health', via: t2s, ms: 500 });
      await s.send('t', 'cl', { label: '200', color: 'ok', via: [...t2s].reverse(), ms: 500 });
      T('text2sql http');
      s.say('Lấy nhà demo 2 và token khách, rồi gọi một route thật.');
      await call(s, '/demo/homes', 'a', '200', 'ok', { auth: false });
      T('demo home 2');
      await call(s, 'guest', 'a', 'token', 'ok', { auth: false });
      T('guest token');
      await call(s, '/energy/overview', 'e', '200 · 39 ms', 'ok');
      T('GET /energy/overview');
      s.state('cl', 'ok'); s.badge('cl', 'PASS · 8 s', 'ok');
      s.say('<b>smoke: PASS</b> trong 8 s.');
      T('smoke: PASS');
    },
  };

  const step2 = {
    w: 760, h: 262,
    nodes: [
      { id: 'cl', x: 8, y: 100, w: 104, h: 56, label: 'demo.sh', sub: 'curl', kind: 'client' },
      { id: 'gw', x: 160, y: 94, w: 130, h: 68, label: 'Envoy', sub: 'JWT · ext_authz', kind: 'gw' },
      { id: 'a', x: 380, y: 10, w: 150, h: 46, label: 'account', sub: 'quyền, hồ sơ' },
      { id: 'kc', x: 604, y: 10, w: 130, h: 46, label: 'Keycloak', sub: 'ký JWT', kind: 'ext' },
      { id: 'e', x: 380, y: 74, w: 150, h: 46, label: 'energy', sub: 'container api' },
      { id: 'n', x: 380, y: 138, w: 150, h: 46, label: 'notification' },
      { id: 'c', x: 380, y: 202, w: 150, h: 46, label: 'copilot' },
    ],
    edges: [
      { a: 'cl', b: 'gw' }, { a: 'gw', b: 'a', label: 'ext_authz', lx: -14, ly: 2 }, { a: 'gw', b: 'e' }, { a: 'gw', b: 'n' }, { a: 'gw', b: 'c' },
      { a: 'a', b: 'kc', dash: true, arrow: false },
    ],
    async run(s, T) {
      s.say('Route công khai: Envoy chuyển thẳng, không cần token.');
      await call(s, '/health', 'e', '200', 'ok', { auth: false });
      T('/health');
      s.say('Không có token: bộ lọc JWT của Envoy chặn ngay, không tới service.');
      await s.send('cl', 'gw', { label: '/energy/overview', ms: 260 });
      s.state('gw', 'warn'); s.badge('gw', 'thiếu token', 'warn');
      await s.send('gw', 'cl', { label: '401', color: 'warn', ms: 260 });
      T('invalid_credentials');
      await s.wait(300);
      s.state('gw', ''); s.badge('gw', '');
      s.say('Đăng nhập khách demo: account xin Keycloak ký JWT.');
      await s.send('cl', 'gw', { label: 'POST guest', ms: 240 });
      await s.send('gw', 'a', { ms: 220 });
      await s.send('a', 'kc', { ms: 220 });
      await s.send('kc', 'a', { label: 'JWT', color: 'info', ms: 220 });
      await s.send('a', 'gw', { label: 'JWT', color: 'info', ms: 220 });
      await s.send('gw', 'cl', { label: 'JWT', color: 'info', ms: 240 });
      s.badge('cl', 'JWT viewer', 'info');
      T('Đăng nhập');
      s.say('Có token: Envoy hỏi account về quyền (ext_authz), rồi chuyển tới đúng service.');
      for (const [path, to] of [['/users/me', 'a'], ['/energy/overview', 'e'], ['/notifications', 'n'], ['/copilot/conversations', 'c']]) {
        await call(s, path, to, '200', 'ok');
        s.state(to, 'ok');
        T(path + ' ');
      }
      s.say('Quy tắc nghiệp vụ nằm trong service: viewer sửa nhà, khách tự xóa tài khoản đều bị 403.');
      await call(s, 'PATCH /homes/current', 'e', '403 home_read_only', 'warn');
      s.state('e', 'warn');
      T('PATCH');
      await call(s, 'DELETE /users/me', 'a', '403 guest_account', 'warn');
      s.state('a', 'warn');
      T('DELETE');
    },
  };

  const ROUTES3 = [['/health', 'e', false], ['/homes/provinces', 'e', false], ['/users/me', 'a', true], ['/energy/overview', 'e', true], ['/notifications', 'n', true]];
  const step3 = {
    w: 760, h: 214,
    nodes: [
      { id: 'cl', x: 8, y: 80, w: 104, h: 56, label: 'demo.sh', sub: 'curl', kind: 'client' },
      { id: 'gw', x: 170, y: 74, w: 140, h: 68, label: 'Envoy', sub: 'connect_timeout 1 s', kind: 'gw' },
      { id: 'a', x: 420, y: 14, w: 150, h: 46, label: 'account', sub: 'ext_authz' },
      { id: 'e', x: 420, y: 86, w: 150, h: 46, label: 'energy', sub: 'container api' },
      { id: 'n', x: 420, y: 158, w: 150, h: 46, label: 'notification' },
    ],
    edges: [{ a: 'cl', b: 'gw' }, { a: 'gw', b: 'a', label: 'ext_authz', lx: -16, ly: 2 }, { a: 'gw', b: 'e' }, { a: 'gw', b: 'n' }],
    async run(s, T) {
      const phase = async (down, after) => {
        for (const [p, to, auth] of ROUTES3) {
          if (down && auth) await call(s, p, to, '503', 'err', { authDown: true, ms: 200 });
          else await call(s, p, to, '200', 'ok', { auth, ms: 200 });
          if (after) T(p + ' ');
        }
      };
      s.say('Trước: cả 5 route đều 200.');
      await phase(false, false);
      s.say('<code>docker stop</code> account.');
      s.state('a', 'off'); s.badge('a', 'DỪNG', 'err');
      T('docker stop');
      await s.wait(500);
      s.say('Route cần đăng nhập: Envoy không hỏi được account, chờ tối đa 1 s rồi trả <b>503</b>. Route công khai không qua ext_authz nên vẫn 200.');
      s.state('gw', 'err'); s.badge('gw', 'fail-closed', 'err'); s.clock('≈ 1 s mỗi route 503');
      await phase(true, false);
      await s.wait(600);
      s.say('<code>docker start</code> account, chờ healthy.');
      s.state('a', 'ok'); s.badge('a', 'healthy', 'ok'); s.state('gw', ''); s.badge('gw', ''); s.clock('');
      T('docker start');
      await s.wait(400);
      s.say('Bật lại: cả 5 route về 200.');
      await phase(false, true);
      T('route công khai');
    },
  };

  const step4 = {
    w: 760, h: 162,
    zones: [{ x: 4, y: 30, w: 520, h: 124, label: 'container copilot · ServiceClient("energy")' }],
    nodes: [
      { id: 'sc', x: 16, y: 76, w: 120, h: 60, label: 'script', sub: 'fault_breaker.py', kind: 'client' },
      { id: 'bh', x: 176, y: 76, w: 130, h: 60, label: 'bulkhead', sub: 'max_concurrent' },
      { id: 'br', x: 346, y: 76, w: 160, h: 60, label: 'breaker', sub: '5 lần hỏng → mở' },
      { id: 'e', x: 610, y: 76, w: 136, h: 60, label: 'energy', sub: 'container api' },
    ],
    edges: [{ a: 'sc', b: 'bh' }, { a: 'bh', b: 'br' }, { a: 'br', b: 'e', label: '2 s/lần' }],
    async run(s, T) {
      let fails = 0;
      const brState = (st, text, tone) => { s.state('br', st); s.badge('br', text, tone); };
      const ask = async (ms = 200) => { await s.send('sc', 'bh', { ms }); await s.send('bh', 'br', { ms }); };
      const back = (code, tone, ms = 260) => s.send('br', 'sc', { label: code, color: tone, ms });
      const ok = async n => {
        await ask(150); await s.send('br', 'e', { ms: 150 }); await s.send('e', 'br', { label: '200', color: 'ok', ms: 150 });
        await back('200', 'ok', 180); T(pad(n));
      };
      // one attempt that energy (paused) never answers: the packet waits at energy, then times out
      const hang = async (wait = 380, count = true) => {
        const g = await s.send('br', 'e', { ms: 220, keep: true });
        await s.wait(wait); g.remove();
        if (!count) return;
        fails++;
        if (fails >= 5) brState('err', 'MỞ', 'err'); else s.badge('br', `hỏng ${fails}/5`, 'warn');
      };
      s.badge('bh', '32 chỗ', 'mute'); brState('ok', 'ĐÓNG', 'ok');
      s.say('Trước khi treo: energy trả 200 trong vài ms.');
      for (let n = 1; n <= 5; n++) await ok(n);
      s.say('<code>docker pause</code> energy. Mỗi lần thử chờ tối đa 2 s, GET được thử lại 2 lần.');
      s.state('e', 'off'); s.badge('e', 'PAUSE', 'warn');
      await s.wait(400);
      await ask(); for (let i = 0; i < 3; i++) await hang();
      await back('504', 'warn'); s.clock('request 1: 6612 ms'); T('6612');
      s.say('Lần thử hỏng thứ 5: breaker <b>mở</b>, lần thử còn lại bị chặn.');
      await ask(); await hang(); await hang();
      await back('504', 'warn'); s.clock('request 2: 4207 ms'); T('4207');
      s.say('Breaker mở: trả <b>503</b> ngay, không gọi energy.');
      for (const n of [3, 4, 5]) { await ask(); await back('503', 'err'); s.clock(`request ${n}: 0 ms`); T(pad(n)); }
      s.say('Chờ 10 s: breaker <b>nửa mở</b>, cho đúng 1 request thử.');
      T('wait 10 s'); brState('warn', 'NỬA MỞ', 'warn'); s.clock('');
      await s.wait(500);
      await ask(); await hang(500, false);
      brState('err', 'MỞ', 'err');
      await back('504', 'warn'); s.clock('request 6: 2003 ms'); T(pad(6));
      await ask(); await back('503', 'err'); s.clock('request 7: 0 ms'); T(pad(7));
      s.say('So sánh: tắt breaker. Request nào cũng chờ đủ 3 lần thử, 6,6 s.');
      brState('', 'tắt', 'mute');
      for (const n of [1, 2, 3]) {
        await ask(150); for (let i = 0; i < 3; i++) await hang(160, false);
        await back('504', 'warn', 200); s.clock(`request ${n}: 6610 ms`); T(pad(n));
      }
      s.say('Bulkhead: 10 request cùng lúc, giới hạn 4. 4 request được gọi, 6 request bị từ chối <b>503</b> ngay.');
      T('-- bulkhead'); s.clock(''); s.badge('bh', '0/4', 'mute');
      let used = 0;
      const held = [];
      await Promise.all(Array.from({ length: 10 }, async (_, i) => {
        await s.wait(i * 70);
        await s.send('sc', 'bh', { ms: 220 });
        if (used < 4) {
          used++; s.badge('bh', `${used}/4`, used === 4 ? 'warn' : 'mute'); if (used === 4) s.state('bh', 'warn');
          await s.send('bh', 'br', { ms: 160 });
          held.push(await s.send('br', 'e', { ms: 200, keep: true }));
        } else await s.send('bh', 'sc', { label: '503', color: 'err', ms: 220 });
      }));
      T(pad(10));
      await s.wait(700);
      held.forEach(g => g.remove());
      await Promise.all([0, 1, 2, 3].map(async i => { await s.wait(i * 60); await back('504', 'warn'); }));
      s.state('bh', ''); s.badge('bh', '32 chỗ', 'mute'); s.clock('4 × 504 sau 2 s');
      T(pad(4));
      s.say('<code>docker unpause</code>: request đầu tiên tới được energy, breaker <b>đóng</b>.');
      s.state('e', 'ok'); s.badge('e', ''); s.clock(''); brState('warn', 'NỬA MỞ', 'warn');
      await s.wait(400);
      await ask(); await s.send('br', 'e', { ms: 200 }); await s.send('e', 'br', { label: '200', color: 'ok', ms: 200 });
      brState('ok', 'ĐÓNG', 'ok');
      await back('200', 'ok'); T(pad(1)); T('breaker closed');
      for (const n of [1, 2, 3]) await ok(n);
    },
  };

  const step5 = {
    w: 760, h: 258,
    nodes: [
      { id: 'sc', x: 8, y: 30, w: 110, h: 52, label: 'demo_dlq', sub: 'script', kind: 'client' },
      { id: 'x', x: 150, y: 30, w: 136, h: 52, label: 'exchange', sub: 'wattprint.events', kind: 'gw' },
      { id: 'q', x: 330, y: 30, w: 194, h: 52, label: 'core.energy.member', sub: 'quorum · delivery-limit 5', kind: 'q' },
      { id: 'co', x: 576, y: 30, w: 170, h: 52, label: 'energy', sub: 'consumer account.member.*' },
      { id: 'dlx', x: 360, y: 112, w: 134, h: 46, label: 'dlx', sub: 'wattprint.dlx', kind: 'gw' },
      { id: 'dlq', x: 330, y: 190, w: 194, h: 52, label: 'core.energy.member.dlq', sub: 'hàng đợi lỗi', kind: 'q' },
    ],
    edges: [
      { a: 'sc', b: 'x' }, { a: 'x', b: 'q' }, { a: 'q', b: 'co' },
      { a: 'q', b: 'dlx', dash: true, label: 'sau 6 lần', lx: 40, ly: 4 }, { a: 'dlx', b: 'dlq' },
      { a: 'dlq', b: 'x', via: [[218, 216]], dash: true, label: 'replay_dlq', lx: -44, ly: -6 },
    ],
    async run(s, T) {
      const depth = (id, n) => s.badge(id, `${n} tin`, n ? (id === 'dlq' ? 'err' : 'warn') : 'mute');
      const deliver = async (k, ms) => {
        await s.send('q', 'co', { ms });
        s.state('co', 'err'); s.badge('co', `lỗi · lần ${k}/6`, 'err');
        if (k < 6) await s.send('co', 'q', { label: 'giao lại', color: 'warn', ms });
        else await s.wait(ms);
        s.state('co', '');
      };
      depth('q', 0); depth('dlq', 0);
      s.say('Trước: queue và hàng đợi lỗi đều rỗng.');
      T('1. before');
      await s.wait(400);
      s.say('Phát một tin consumer không đọc được.');
      await s.send('sc', 'x', { label: 'tin hỏng · demo.dlq', color: 'err', ms: 420 });
      await s.send('x', 'q', { color: 'err', ms: 320 });
      depth('q', 1); T('2. published');
      s.say('Consumer lỗi, quorum queue giao lại. Tối đa 6 lần (<code>x-delivery-limit 5</code>).');
      for (let k = 1; k <= 6; k++) await deliver(k, 260);
      T('3. delivery');
      s.say('Lần thứ 6 vẫn lỗi: tin sang <b>hàng đợi lỗi</b>. Các tin khác không bị kẹt.');
      depth('q', 0);
      await s.send('q', 'dlx', { color: 'err', ms: 300 });
      await s.send('dlx', 'dlq', { color: 'err', ms: 300 });
      depth('dlq', 1); s.state('dlq', 'err'); s.badge('co', '');
      T('4. dead-lettered');
      await s.wait(500);
      s.say('<code>replay_dlq</code> đưa tin về exchange. Consumer vẫn lỗi nên tin lại sang DLQ sau 6 lần.');
      depth('dlq', 0); s.state('dlq', '');
      await s.send('dlq', 'x', { label: 'replay_dlq', color: 'info', via: [[218, 216]], ms: 500 });
      await s.send('x', 'q', { color: 'err', ms: 300 });
      depth('q', 1); T('5. replay');
      for (let k = 1; k <= 6; k++) await deliver(k, 150);
      depth('q', 0);
      await s.send('q', 'dlx', { color: 'err', ms: 220 });
      await s.send('dlx', 'dlq', { color: 'err', ms: 220 });
      depth('dlq', 1); s.state('dlq', 'err'); s.badge('co', '');
      T('--cleanup');
      await s.wait(500);
      s.say('Dọn: gỡ binding demo, xóa tin demo.');
      depth('dlq', 0); s.state('dlq', '');
      T('removed');
    },
  };

  const COLL = [['a', 'account', 16, 25], ['e', 'energy', 17, 26], ['c', 'copilot', 17, 27], ['n', 'notification', 14, 18]];
  const step6 = {
    w: 760, h: 250,
    nodes: [
      { id: 'cl', x: 8, y: 98, w: 110, h: 56, label: 'newman', sub: '4 collection', kind: 'client' },
      { id: 'gw', x: 170, y: 92, w: 120, h: 68, label: 'Envoy', sub: ':21093', kind: 'gw' },
      { id: 'a', x: 390, y: 16, w: 150, h: 44, label: 'account' },
      { id: 'e', x: 390, y: 76, w: 150, h: 44, label: 'energy' },
      { id: 'c', x: 390, y: 136, w: 150, h: 44, label: 'copilot' },
      { id: 'n', x: 390, y: 196, w: 150, h: 44, label: 'notification' },
    ],
    edges: [{ a: 'cl', b: 'gw' }, { a: 'gw', b: 'a' }, { a: 'gw', b: 'e' }, { a: 'gw', b: 'c' }, { a: 'gw', b: 'n' }],
    // counts sit right of each box (a badge is wider than the box and covers the arrows); reset clears them
    onReset: s => s.svg.querySelectorAll('.cnt').forEach(t => t.remove()),
    async run(s, T) {
      const count = (id, text, fill) => {
        const n = s.N[id];
        let t = s.svg.querySelector(`.cnt-${id}`);
        t ||= WP.svgEl('text', { class: `cnt cnt-${id}`, x: n.x + n.w + 14, y: n.cy + 4, 'font-size': 12 }, s.svg);
        t.setAttribute('fill', fill); t.textContent = text;
      };
      s.say('Postman (newman) gọi qua Envoy như client thật: JWT, ext_authz, định tuyến, mã lỗi.');
      let req = 0, asr = 0;
      for (const [id, name, nReq, nAsr] of COLL) {
        s.state(id, 'active');
        let k = 0;
        await Promise.all(Array.from({ length: nReq }, async (_, i) => {
          await s.wait(i * 60);
          await s.send('cl', 'gw', { ms: 220, r: 5 });
          await s.send('gw', id, { ms: 220, r: 5 });
          count(id, `${++k} request`, 'var(--muted)');
        }));
        req += nReq; asr += nAsr;
        s.state(id, 'ok'); count(id, `${nReq} request · ${nAsr} assertion`, 'var(--ok)');
        s.badge('cl', `${req} request`, 'mute');
        T(name + '  ');
      }
      s.state('cl', 'ok'); s.badge('cl', `${req} · ${asr} · 0 lỗi`, 'ok');
      s.say(`<b>${req}</b> request, <b>${asr}</b> assertion, <b>0</b> lỗi.`);
    },
  };

  window.DEMO_SIMS = [step1, step2, step3, step4, step5, step6];
})();
