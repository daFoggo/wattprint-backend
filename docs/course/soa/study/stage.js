/* Stage: the shared animation engine for every lesson's simulator.
 *
 * Markup a lesson writes:  <div class="sim" data-sim="KEY" data-title="..."></div>
 * The lesson's sims[KEY](host) builds it with WP.sim(host, {...}) and returns nothing.
 *
 * WP.sim(host, {
 *   title, w, h,                       // svg viewBox size
 *   nodes: [{id, x, y, w, h, label, sub, kind}],   // x,y = top-left; kind: svc|gw|db|ext|q|client
 *   edges: [{a, b, label, dash, via:[[x,y],...]}],  // drawn under nodes
 *   zones: [{x,y,w,h,label}],          // dashed boundary boxes
 *   controls: [{label, desc, run: async s => {...}}],   // guided scenarios, shown as tabs (max 4)
 *   toggles:  [{id, label, options:[[value,label],...], value}], // inside the folded "Tự thử" box; s.opt(id)
 *   foot: 'text under the sim (source)', noLog: false, fit: false
 * })
 *
 * Inside run(s):
 *   await s.send(a, b, {label, color:'ok|err|warn|info|brand', ms, back:false, keep:false})
 *   s.state(id, 'active|ok|err|warn|info|off|'), s.badge(id, text, color), s.hot(a,b,on)
 *   s.say(html)   big plain-language caption; in a guided run each say() is one beat: the next
 *                 s.wait/s.send blocks until the learner presses "Bước tiếp" (or auto-play moves on)
 *   s.log(text, cls)   terminal line; cls ok|err|warn|info|t
 *   await s.wait(ms)   sleeps (scaled by speed); s.opt(id) current toggle value
 *   s.clock(t)  optional mono clock text in the corner
 * Every await throws WP.CANCEL when another scenario starts; the engine swallows it.
 */
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const RM = matchMedia('(prefers-reduced-motion: reduce)');
  const CANCEL = Symbol('cancel');
  const el = (tag, attrs = {}, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const COLOR = { ok: 'var(--ok)', err: 'var(--err)', warn: 'var(--warn)', info: 'var(--info)', brand: 'var(--brand)', mute: 'var(--muted)' };
  const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

  function sim(host, cfg) {
    const speeds = [['0.5×', 0.5], ['1×', 1], ['2×', 2]];
    host.innerHTML = `
      <div class="bar"><span class="ttl"></span></div>
      <div class="tabs" role="tablist" aria-label="Kịch bản"></div>
      <div class="say-now" aria-live="polite"></div>
      <div class="stage"><div class="view${cfg.fit ? ' fit' : ''}"></div><div class="log" role="log" aria-label="Nhật ký"></div></div>
      <div class="drive"><button type="button" class="btn pri go">Bắt đầu</button><button type="button" class="btn auto" aria-pressed="false">Tự chạy</button><span class="spd" role="group" aria-label="Tốc độ">${speeds.map(([l, v]) => `<button type="button" data-v="${v}" aria-pressed="${v === 1}">${l}</button>`).join('')}</span><span class="beat"></span><span class="kbd-hint">phím <kbd>→</kbd> = bước tiếp</span></div>
      <details class="adv"><summary>Tự thử: đổi điều kiện</summary><div class="ctl"></div></details>
      ${cfg.foot ? `<div class="foot"></div>` : ''}`;
    host.querySelector('.ttl').textContent = cfg.title || host.dataset.title || '';
    if (cfg.foot) host.querySelector('.foot').textContent = cfg.foot;
    if (cfg.noLog) { host.querySelector('.log').remove(); host.querySelector('.stage').style.gridTemplateColumns = 'minmax(0,1fr)'; }
    const view = host.querySelector('.view'), logBox = host.querySelector('.log'), sayBox = host.querySelector('.say-now');
    const svg = el('svg', { viewBox: `0 0 ${cfg.w} ${cfg.h}`, role: 'img', 'aria-label': cfg.title || '' }, view);
    const defs = el('defs', {}, svg);
    const mk = el('marker', { id: `ar-${Math.random().toString(36).slice(2, 8)}`, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, defs);
    el('path', { d: 'M0,0 L10,5 L0,10 z', fill: 'var(--line2)' }, mk);
    const gZone = el('g', {}, svg), gEdge = el('g', {}, svg), gNode = el('g', {}, svg), gPk = el('g', {}, svg);
    const clockT = el('text', { x: cfg.w - 10, y: 18, 'text-anchor': 'end', fill: 'var(--muted)', 'font-size': 12 }, svg);

    const N = {}, E = {};
    for (const z of cfg.zones || []) {
      el('rect', { class: 'zone', x: z.x, y: z.y, width: z.w, height: z.h, rx: 12 }, gZone);
      el('text', { class: 'zone-t', x: z.x + 12, y: z.y + 16 }, gZone).textContent = z.label || '';
    }
    for (const n of cfg.nodes) {
      const g = el('g', { class: `nd k-${n.kind || 'svc'}` }, gNode);
      el('rect', { x: n.x, y: n.y, width: n.w, height: n.h, rx: n.kind === 'db' ? 14 : 9 }, g);
      const cy = n.y + n.h / 2 + (n.sub ? -3 : 5);
      el('text', { class: 'l', x: n.x + n.w / 2, y: cy, 'text-anchor': 'middle' }, g).textContent = n.label;
      if (n.sub) el('text', { class: 's', x: n.x + n.w / 2, y: cy + 15, 'text-anchor': 'middle' }, g).textContent = n.sub;
      const b = el('text', { class: 'badge', x: n.x + n.w - 6, y: n.y - 6, 'text-anchor': 'end' }, g);
      N[n.id] = { ...n, g, b, cx: n.x + n.w / 2, cy: n.y + n.h / 2 };
    }
    const edgePts = (a, b) => {
      const A = N[a], B = N[b];
      const clip = (P, Q) => { // point on P's border toward Q
        const dx = Q.cx - P.cx, dy = Q.cy - P.cy;
        const sx = dx ? (P.w / 2) / Math.abs(dx) : Infinity, sy = dy ? (P.h / 2) / Math.abs(dy) : Infinity;
        const k = Math.min(sx, sy);
        return [P.cx + dx * k, P.cy + dy * k];
      };
      return [clip(A, B), clip(B, A)];
    };
    for (const e of cfg.edges || []) {
      const g = el('g', { class: `eg${e.dash ? ' dash' : ''}` }, gEdge);
      let pts;
      if (e.via) pts = [[N[e.a].cx, N[e.a].cy], ...e.via, [N[e.b].cx, N[e.b].cy]];
      else pts = edgePts(e.a, e.b);
      el('path', { d: 'M' + pts.map(p => p.join(',')).join(' L'), ...(e.arrow === false ? {} : { 'marker-end': `url(#${mk.id})` }) }, g);
      if (e.label) {
        const m = pts.length > 2 ? pts[1] : [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2];
        el('text', { x: m[0] + (e.lx || 0), y: m[1] - 6 + (e.ly || 0), 'text-anchor': 'middle' }, g).textContent = e.label;
      }
      E[`${e.a}>${e.b}`] = { g, pts };
    }

    let speed = 1, run = 0, active = null, guided = false, auto = false, pending = null, beats = 0, release = null, done = true;
    const goBtn = host.querySelector('.go'), autoBtn = host.querySelector('.auto'), beatEl = host.querySelector('.beat');
    const drive = () => {
      goBtn.textContent = done ? (active && beats ? 'Chạy lại từ đầu' : 'Bắt đầu') : pending ? 'Bước tiếp →' : 'Đang chạy…';
      goBtn.disabled = !done && !pending;
      beatEl.textContent = active && beats ? `bước ${beats}${done ? ' · xong' : ''}` : '';
    };
    // a pending caption waits here until the learner (or auto-play) releases it
    let gating = null;
    const gate = t => {
      if (!pending) return Promise.resolve();
      // parallel sends share one beat
      gating ||= (async () => {
        const html = pending;
        if (!auto) await new Promise(r => { release = r; drive(); });
        else await new Promise(r => setTimeout(r, 700 / speed));
        gating = null;
        if (t !== run) throw CANCEL;
        pending = null; release = null; beats++;
        sayBox.innerHTML = `<span>${html}</span>`;
        drive();
      })();
      return gating.then(() => { if (t !== run) throw CANCEL; });
    };

    const S = {
      host, svg, N,
      get speed() { return speed; },
      check(t) { if (t !== run) throw CANCEL; },
      async wait(ms) {
        const t = run;
        await gate(t);
        return new Promise((res, rej) => setTimeout(() => (t === run ? res() : rej(CANCEL)), RM.matches ? Math.min(ms, 60) : ms / speed));
      },
      say(html) {
        if (guided && beats) { pending = html; drive(); return; }
        if (guided) { beats = 1; drive(); }
        sayBox.innerHTML = `<span>${html}</span>`;
      },
      log(text, cls = '') {
        if (!logBox.isConnected) return;
        const d = document.createElement('div');
        if (cls) d.className = cls;
        d.textContent = text;
        logBox.appendChild(d);
        logBox.scrollTop = logBox.scrollHeight;
      },
      clock(t) { clockT.textContent = t || ''; },
      state(id, st) { if (st) N[id].g.dataset.st = st; else delete N[id].g.dataset.st; },
      badge(id, text = '', color = 'mute') { N[id].b.textContent = text; N[id].b.setAttribute('fill', COLOR[color] || color); },
      hot(a, b, on = true) { const e = E[`${a}>${b}`] || E[`${b}>${a}`]; if (e) e.g.classList.toggle('hot', on); },
      opt(id) { const w = host.querySelector(`[data-tg="${id}"]`); return w?.querySelector('select')?.value ?? w?.querySelector('[aria-pressed=true]')?.dataset.v; },
      async send(a, b, o = {}) {
        const t = run;
        await gate(t);
        const color = COLOR[o.color || 'brand'] || o.color;
        const e = E[`${a}>${b}`], r = E[`${b}>${a}`];
        let pts = e ? e.pts : r ? [...r.pts].reverse() : edgePts(a, b);
        if (o.via) pts = [[N[a].cx, N[a].cy], ...o.via, [N[b].cx, N[b].cy]];
        const g = el('g', { class: 'pk' }, gPk);
        el('circle', { r: o.r || 7, fill: color }, g);
        if (o.label) {
          const tx = el('text', { x: 11, y: 4 }, g);
          tx.textContent = o.label;
          const w = o.label.length * 6.6 + 10;
          const bg = el('rect', { x: 6, y: -9, width: w, height: 18, rx: 4 }, g);
          g.insertBefore(bg, tx);
        }
        const lens = [], segs = [];
        let total = 0;
        for (let i = 1; i < pts.length; i++) { const L = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); segs.push(L); total += L; }
        const at = p => {
          let d = p * total;
          for (let i = 0; i < segs.length; i++) {
            if (d <= segs[i] || i === segs.length - 1) { const f = segs[i] ? d / segs[i] : 1; return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f]; }
            d -= segs[i];
          }
        };
        const ms = (o.ms || 650) / speed;
        return new Promise((res, rej) => {
          const place = p => { const [x, y] = at(p); g.setAttribute('transform', `translate(${x},${y})`); };
          let over = false;
          const end = () => { if (over) return; over = true; clearTimeout(safety); place(1); if (!o.keep) g.remove(); t === run ? res(g) : rej(CANCEL); };
          // rAF stops in hidden tabs: the timer finishes the move anyway
          const safety = setTimeout(end, RM.matches ? 40 : ms + 120);
          if (RM.matches) return place(1);
          const t0 = performance.now();
          const f = now => {
            if (over) return;
            if (t !== run) { g.remove(); over = true; clearTimeout(safety); return rej(CANCEL); }
            const p = Math.min(1, (now - t0) / ms);
            place(ease(p));
            p < 1 ? requestAnimationFrame(f) : end();
          };
          place(0);
          requestAnimationFrame(f);
        });
      },
      reset() {
        run++;
        pending = null; release = null; gating = null; beats = 0; done = true; guided = false;
        gPk.replaceChildren();
        for (const id in N) { delete N[id].g.dataset.st; N[id].b.textContent = ''; }
        for (const k in E) E[k].g.classList.remove('hot');
        if (logBox.isConnected) logBox.replaceChildren();
        clockT.textContent = '';
        cfg.onReset?.(S);
      },
      select(c) {
        S.reset();
        active = c;
        host.querySelectorAll('.tabs [role=tab]').forEach((b, i) => b.setAttribute('aria-selected', cfg.controls[i] === c));
        const adv = host.querySelector('.adv'); if (c.adv && adv) adv.open = true;
        S.say(`${c.desc || c.label}<br><small class="hint">${c.adv ? 'Chọn điều kiện ở mục <b>Tự thử</b> bên dưới, rồi bấm <b>Bắt đầu</b>.' : 'Bấm <b>Bắt đầu</b>, rồi <b>Bước tiếp</b> (hoặc phím →) để đi từng bước.'}</small>`);
        drive();
      },
      async play(c = active) {
        S.reset();
        active = c;
        const t = run;
        guided = true; done = false; drive();
        try { await c.run(S); await gate(t); } catch (e) { if (e !== CANCEL) { console.error(e); S.log('lỗi mô phỏng: ' + e.message, 'err'); } }
        if (t === run) { guided = false; done = true; drive(); }
      },
    };

    const ctl = host.querySelector('.ctl');
    for (const tg of cfg.toggles || []) {
      const wrap = document.createElement('span');
      wrap.dataset.tg = tg.id;
      wrap.style.display = 'contents';
      if (tg.options.length > 6) { // long lists read better as one menu than a wall of buttons
        wrap.innerHTML = `<label class="lbl" for="tg-${tg.id}">${tg.label}</label><select class="sel" id="tg-${tg.id}">${tg.options.map(([v, l]) => `<option value="${v}"${v === tg.value ? ' selected' : ''}>${l.replace(/<[^>]+>/g, '')}</option>`).join('')}</select>`;
        wrap.querySelector('select').addEventListener('change', e => tg.onChange?.(e.target.value, S));
      } else {
        wrap.innerHTML = `<span class="lbl">${tg.label}</span>` + tg.options.map(([v, l]) => `<button type="button" class="btn" data-v="${v}" aria-pressed="${v === tg.value}">${l}</button>`).join('');
        wrap.addEventListener('click', e => {
          const b = e.target.closest('button'); if (!b) return;
          wrap.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
          tg.onChange?.(b.dataset.v, S);
        });
      }
      ctl.appendChild(wrap);
      const br = document.createElement('span'); br.className = 'sp'; ctl.appendChild(br);
    }
    const tabs = host.querySelector('.tabs');
    (cfg.controls || []).forEach((c, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('role', 'tab');
      b.innerHTML = `<span class="i">${i + 1}</span>${c.label}`;
      b.addEventListener('click', () => S.select(c));
      tabs.appendChild(b);
    });
    if (!tabs.children.length) { tabs.remove(); host.querySelector('.drive').remove(); }
    queueMicrotask(() => { if (!ctl.children.length) host.querySelector('.adv').hidden = true; });
    goBtn.addEventListener('click', () => (pending && release ? release() : done ? S.play() : null));
    autoBtn.addEventListener('click', () => {
      auto = !auto; autoBtn.setAttribute('aria-pressed', auto);
      if (auto && release) release();
    });
    host.addEventListener('keydown', e => {
      if (e.key !== 'ArrowRight' || e.target.closest('select,input,textarea') || goBtn.disabled || !goBtn.isConnected) return;
      e.preventDefault(); goBtn.click();
    });
    host.querySelector('.spd').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      speed = +b.dataset.v;
      host.querySelectorAll('.spd button').forEach(x => x.setAttribute('aria-pressed', x === b));
    });
    cfg.onReset?.(S);
    if (cfg.controls?.length) S.select(cfg.controls[0]);
    else S.say(cfg.intro || '');
    return S;
  }

  window.WP = window.WP || {};
  Object.assign(window.WP, { sim, svgEl: el, CANCEL, reducedMotion: RM });
})();
