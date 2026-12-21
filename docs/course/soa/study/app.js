/* Router, navigation, quiz and progress. Lessons register with WP.lesson({...}) in lessons/*.js.
 * Lesson shape: {id, n, group, nav, title, lead, slides:[...], req:'...', html:'...',
 *                sims:{key: host => void}, quiz:[{q, o:[...], a, why}], qa:[{q, a, who}]}
 */
{
  const L = [];
  const GROUPS = ['Bắt đầu', 'Nền tảng', 'Kiến trúc', 'Giao tiếp', 'Kiểm chứng', 'Bảo vệ'];
  const KEY = 'wp-soa-study-v1';
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { saved = {}; }
  saved.quiz ||= {};
  saved.missed ||= {}; // questions once answered wrong, kept so practice can flag them
  const store = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch {} };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  WP.lesson = def => { L.push(def); };

  const status = l => {
    const q = l.quiz || [], s = saved.quiz[l.id] || {};
    const answered = q.filter((_, i) => s[i] != null).length;
    const right = q.filter((x, i) => s[i] === x.a).length;
    if (!q.length) return '';
    return right === q.length ? 'done' : answered ? 'half' : '';
  };

    const pad = n => String(n).padStart(2, '0');
  // #id/3 = third section; #id/say = the section with the slide script
  const route = () => { const [id, k] = location.hash.slice(1).split('/'); return { id, k: k === 'say' ? 'say' : Math.max(0, (+k || 1) - 1) }; };
  const serialize = n => (n.nodeType === 1 ? n.outerHTML : esc(n.textContent));
  // one lesson = its <h2> sections, then Q&A, then the quiz
  function stepsOf(l) {
    if (l._steps) return l._steps;
    const tpl = document.createElement('template');
    tpl.innerHTML = l.html || '';
    const steps = [];
    let cur = { title: 'Mở đầu', html: '' };
    for (const n of tpl.content.childNodes) {
      if (n.nodeName === 'H2') {
        if (cur.html.trim()) steps.push(cur);
        const c = n.cloneNode(true); c.querySelector('.h')?.remove();
        cur = { title: c.textContent.trim(), html: n.outerHTML };
      } else cur.html += serialize(n);
    }
    if (cur.html.trim()) steps.push(cur);
    if (l.qa?.length) steps.push({ title: 'Vấn đáp', kind: 'qa' });
    if (l.quiz?.length) steps.push({ title: 'Tự kiểm tra', kind: 'quiz' });
    return (l._steps = steps);
  }

  function nav() {
    const { id, k } = route();
    const cur = L.find(x => x.id === id) || L[0];
    document.querySelector('nav.side').innerHTML = GROUPS.map(g => {
      const items = L.filter(l => l.group === g);
      if (!items.length) return '';
      return `<h4>${g}</h4>` + items.map(l => {
        return `<a href="#${l.id}"${l === cur ? ' aria-current="page"' : ''}><span class="n">${pad(l.n)}</span><span>${l.nav}</span>${l.quiz?.length ? `<span class="d ${status(l)}"></span>` : '<span></span>'}</a>`;
      }).join('');
    }).join('');
    const toc = cur.practice ? [...document.querySelectorAll('main .sec>h2')].map(h => h.textContent) : stepsOf(cur).map(st => st.title);
    document.querySelector('aside.toc').innerHTML = `<h4>Trong bài này</h4>${toc.map((t, i) => `<a href="#${cur.id}/${i + 1}">${t}</a>`).join('')}`;
    const withQ = L.filter(l => l.quiz?.length);
    const total = withQ.reduce((a, l) => a + l.quiz.length, 0);
    const right = withQ.reduce((a, l) => a + l.quiz.filter((x, i) => (saved.quiz[l.id] || {})[i] === x.a).length, 0);
    const lessonsDone = withQ.filter(l => status(l) === 'done').length;
    document.querySelector('.top .prog b').textContent = `${right}/${total}`;
    document.querySelector('.top .prog .ls').textContent = `bài ${lessonsDone}/${withQ.length}`;
    document.querySelector('.top .bar i').style.width = total ? `${(100 * right) / total}%` : '0';
  }

  function quizHTML(qs, lid) {
    return `<div class="quiz">${qs.map((x, i) => `
      <div class="q" data-l="${lid ?? x._l}" data-i="${lid != null ? i : x._i}">
        <p class="qt"><span class="n">Q${i + 1}</span><span>${x.q}${lid == null && saved.missed[x._l]?.[x._i] ? ' <span class="tag c4">đã sai</span>' : ''}</span></p>
        <div class="opts">${x.o.map((o, j) => `<button type="button" class="o" data-j="${j}"><span class="x">${'ABCD'[j]}</span><span>${o}</span></button>`).join('')}</div>
        <div class="why">${x.why || ''}</div><button type="button" class="linkbtn qredo" hidden>Làm lại câu này</button>
      </div>`).join('')}</div><p class="score" aria-live="polite"></p>`;
  }

  function wireQuiz(root, onChange) {
    const paint = q => {
      const l = L.find(x => x.id === q.dataset.l), qi = +q.dataset.i, item = l.quiz[qi];
      const pick = (saved.quiz[l.id] || {})[qi];
      q.querySelector('.qredo').hidden = pick == null || pick === item.a; // only a wrong answer is worth redoing
      q.classList.toggle('done', pick != null);
      if (pick == null) { q.querySelectorAll('button.o').forEach(b => { b.disabled = false; b.classList.remove('right', 'wrong'); }); return; }
      q.querySelectorAll('button.o').forEach(b => {
        const j = +b.dataset.j;
        b.disabled = true;
        b.classList.toggle('right', j === item.a);
        b.classList.toggle('wrong', j === pick && j !== item.a);
      });
    };
    root._repaint = () => root.querySelectorAll('.q').forEach(paint);
    root.querySelectorAll('.q').forEach(q => {
      paint(q);
      q.addEventListener('click', e => {
        if (e.target.closest('.qredo')) { delete saved.quiz[q.dataset.l]?.[q.dataset.i]; store(); paint(q); onChange?.(); nav(); return; }
        const b = e.target.closest('button.o'); if (!b || b.disabled) return;
        (saved.quiz[q.dataset.l] ||= {})[q.dataset.i] = +b.dataset.j;
        const ok = +b.dataset.j === L.find(x => x.id === q.dataset.l).quiz[q.dataset.i].a;
        if (!ok) (saved.missed[q.dataset.l] ||= {})[q.dataset.i] = 1;
        store(); paint(q); onChange?.(); nav();
      });
    });
    onChange?.();
  }

  function scoreLine(root, items) {
    const el = root.querySelector('.score'); if (!el) return () => {};
    const render = () => {
      const done = items.filter(x => (saved.quiz[x._l] || {})[x._i] != null);
      const right = done.filter(x => saved.quiz[x._l][x._i] === x.a);
      const all = done.length === items.length, perfect = all && right.length === items.length;
      el.classList.toggle('win', perfect);
      el.innerHTML = !done.length ? '' : perfect ? `Xong bài · đúng ${right.length}/${items.length} câu` :
        `Đúng ${right.length}/${done.length} câu đã làm · tổng ${items.length} câu` +
        (done.length > right.length ? ' <button type="button" class="btn redo" data-m="wrong">Làm lại câu sai</button>' : '');
      if (done.length > right.length) el.insertAdjacentHTML('beforeend', ' <button type="button" class="btn redo" data-m="all">Làm lại cả bài</button>');
      el.querySelectorAll('.redo').forEach(b => b.addEventListener('click', () => {
        for (const x of items) if (b.dataset.m === 'all' || saved.quiz[x._l]?.[x._i] !== x.a) delete saved.quiz[x._l]?.[x._i];
        store(); root._repaint?.(); render(); nav(); // in place: keep the scroll position
      }));
    };
    return render;
  }

  function lessonPage(l) {
    const steps = stepsOf(l), i = L.indexOf(l);
    const prevL = L[i - 1], nextL = L[i + 1];
    const items = (l.quiz || []).map((x, j) => ({ ...x, _l: l.id, _i: j }));
    const body = steps.map((st, j) => {
      let h;
      if (st.kind === 'qa') h = `<h2>Vấn đáp</h2><p>Tự trả lời thành tiếng trước, rồi mới mở đáp án.</p><div>${l.qa.map(x => `<details class="qa"><summary>${x.q}</summary><div class="a">${x.a}${x.who ? `<p class="who">Trả lời chính: ${x.who}</p>` : ''}</div></details>`).join('')}</div>`;
      else if (st.kind === 'quiz') h = `<h2>Tự kiểm tra</h2>${quizHTML(items, l.id)}`;
      else h = st.html;
      return `<section class="sec" id="${l.id}/${j + 1}">${h}</section>`;
    }).join('');
    const words = (l.html || '').replace(/<[^>]+>/g, ' ').split(/\s+/).length + (l.qa || []).reduce((a, x) => a + (x.q + x.a).split(/\s+/).length, 0);
    const meta = [...((l.slides || []).length ? [`Slide ${l.slides.join(', ')}`] : []), ...(l.req ? [l.req] : []), `~${Math.max(3, Math.round(words / 180))} phút đọc`, ...(l.quiz?.length ? [`${l.quiz.length} câu tự kiểm tra`] : [])];
    return `
      <nav class="crumb" aria-label="Vị trí"><a href="#${L[0].id}">Ôn SOA</a><span class="sep">/</span><span class="pos">Bài ${pad(l.n)}</span></nav>
      <h1>${l.title}</h1>
      ${l.lead ? `<p class="lead">${l.lead}</p>` : ''}
      ${meta.length ? `<div class="meta">${meta.map(m => `<span>${m}</span>`).join('')}</div>` : ''}
      <div class="prose">${body}</div>
      <div class="next">${prevL ? `<a class="btn" href="#${prevL.id}">← Bài ${pad(prevL.n)} · ${prevL.nav}</a>` : '<span></span>'}${nextL ? `<a class="btn pri" href="#${nextL.id}">Bài ${pad(nextL.n)} · ${nextL.nav} →</a>` : '<span></span>'}</div>`;
  }

  function practicePage(l) {
    // wrong answers become open questions again, flagged as "đã sai"
    for (const x of L) for (const [k, v] of Object.entries(saved.quiz[x.id] || {})) if (v !== x.quiz[k].a) { (saved.missed[x.id] ||= {})[k] = 1; delete saved.quiz[x.id][k]; }
    store();
    const open = x => (x.quiz || []).map((q, k) => ({ ...q, _l: x.id, _i: k })).filter(q => saved.quiz[x.id]?.[q._i] == null);
    const groups = L.filter(x => open(x).length);
    const qaCount = L.reduce((a, x) => a + (x.qa?.length || 0), 0);
    return `
      <nav class="crumb" aria-label="Vị trí"><a href="#${L[0].id}">Ôn SOA</a><span class="sep">/</span><span class="pos">Bài ${pad(l.n)}</span></nav>
      <h1>${l.title}</h1>
      <p class="lead">${l.lead}</p>
      <div class="facts" id="pfacts"></div>
      <div class="prose">
      ${groups.length ? groups.map(x => `<section class="sec"><h2>Bài ${pad(x.n)} · ${x.nav}</h2>${quizHTML(open(x))}</section>`).join('') : '<section class="sec"><h2>Trắc nghiệm</h2><p>Bạn đã làm đúng hết. Chuyển sang phần vấn đáp và tập nói to từng câu.</p></section>'}
      <section class="sec"><h2>Vấn đáp · ${qaCount} câu</h2><p>Tự trả lời thành tiếng trước, rồi mới mở đáp án.</p>
      ${L.filter(x => x.qa?.length).map(x => `<h3>Bài ${pad(x.n)} · ${x.nav}</h3>${x.qa.map(q => `<details class="qa"><summary>${q.q}</summary><div class="a">${q.a}${q.who ? `<p class="who">Trả lời chính: ${q.who}</p>` : ''}</div></details>`).join('')}`).join('')}
      </section></div>
      <p class="reset"><button type="button" class="linkbtn" id="reset-all">Xóa toàn bộ kết quả trắc nghiệm</button></p>`;
  }

  function practiceFacts() {
    const el = document.getElementById('pfacts'); if (!el) return;
    const all = L.flatMap(x => (x.quiz || []).map((q, k) => ({ a: q.a, p: saved.quiz[x.id]?.[k], m: saved.missed[x.id]?.[k] })));
    const right = all.filter(x => x.p === x.a).length, wrongNow = all.filter(x => x.p != null && x.p !== x.a).length;
    const missedOpen = all.filter(x => x.m && x.p == null).length;
    el.innerHTML = `<div><b>${right}/${all.length}</b><span>câu đã đúng</span></div><div><b>${missedOpen + wrongNow}</b><span>câu từng sai, cần làm lại</span></div><div><b>${all.length - right - wrongNow}</b><span>câu còn mở</span></div>`;
  }

  function show() {
    const { id } = route();
    const l = L.find(x => x.id === id) || L[0];
    const k = route().k;
    const main = document.querySelector('main');
    if (shown === l.id) { scrollToSec(k); nav(); document.body.classList.remove('nav-open'); return; }
    shown = l.id;
    main.innerHTML = l.practice ? practicePage(l) : lessonPage(l);
    document.title = `${l.nav} · Ôn SOA WattPrint`;
    main.focus({ preventScroll: true });
    if (l.practice) {
      wireQuiz(main, practiceFacts);
      main.querySelector('#reset-all')?.addEventListener('click', e => {
        if (e.target.dataset.sure) { saved.quiz = {}; saved.missed = {}; store(); shown = null; show(); return; }
        e.target.dataset.sure = 1; e.target.textContent = 'Bấm lần nữa để xóa hết, không hoàn tác được';
      });
    } else {
      const items = (l.quiz || []).map((x, k) => ({ ...x, _l: l.id, _i: k }));
      wireQuiz(main, scoreLine(main, items));
      for (const host of main.querySelectorAll('[data-sim]')) {
        const f = l.sims?.[host.dataset.sim];
        if (f) try { f(host); } catch (e) { console.error(e); host.textContent = 'Không dựng được minh họa: ' + e.message; }
      }
    }
    main.querySelectorAll('.code[data-copy]').forEach(c => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'copy'; b.textContent = 'Copy';
      b.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(c.querySelector('pre').innerText); b.textContent = 'Đã copy'; } catch { b.textContent = 'Không copy được'; }
        setTimeout(() => (b.textContent = 'Copy'), 1500);
      });
      c.querySelector('.h').appendChild(b);
    });
    nav();
    document.body.classList.remove('nav-open');
    scrollToSec(k);
    spy(l);
    try { saved.last = location.hash.slice(1) || l.id; store(); } catch {}
  }

  let shown = null, io = null;
  function scrollToSec(k) {
    const secs = [...document.querySelectorAll('main .sec')];
    const el = k === 'say' ? secs.find(x => x.querySelector('.say')) : k > 0 && secs[k];
    el ? el.scrollIntoView({ block: 'start' }) : scrollTo({ top: 0 });
  }
  // highlight the section in view in the sidebar
  function spy(l) {
    io?.disconnect();
    io = new IntersectionObserver(es => {
      for (const e of es) if (e.isIntersecting) {
        const k = [...document.querySelectorAll('main .sec')].indexOf(e.target);
        document.querySelectorAll('aside.toc a').forEach((a, j) => j === k ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current'));
      }
    }, { rootMargin: '-64px 0px -70% 0px' });
    document.querySelectorAll('main .sec').forEach(x => io.observe(x));
  }
  addEventListener('hashchange', show);
  addEventListener('DOMContentLoaded', () => {
    document.querySelector('.menu-btn').addEventListener('click', () => document.body.classList.toggle('nav-open'));
    document.querySelector('.theme-btn').addEventListener('click', () => {
      const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = t;
      try { localStorage.setItem('wp-theme', t); } catch {}
    });
    if (!location.hash && saved.last && L.some(x => x.id === saved.last.split('/')[0])) history.replaceState(null, '', '#' + saved.last);
    show();
  });
  addEventListener('claude:export', e => {
    const rows = L.flatMap(l => [
      ...(l.quiz || []).map(q => ({ 'Bài': l.nav, 'Loại': 'Trắc nghiệm', 'Câu': q.q.replace(/<[^>]+>/g, ''), 'Đáp án': q.o[q.a].replace(/<[^>]+>/g, '') })),
      ...(l.qa || []).map(q => ({ 'Bài': l.nav, 'Loại': 'Vấn đáp', 'Câu': q.q.replace(/<[^>]+>/g, ''), 'Đáp án': q.a.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim() })),
    ]);
    e.detail?.setRows?.('main', rows);
  });
}
