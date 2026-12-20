/* FIELD NOTES kit. Master: design-language/field-notes. Pulled copies are overwritten by the next pull. */
(function () {
  // Poem, lesson, poem: one player for the page. Each track lists URLs to try in order (this
  // morning's sounds move from audio/ to the archive at the next run).
  // Ben, 2026-11-17: "add pause options on the hear buttons". The playing button pauses and
  // resumes; a Stop button appears beside it while a sequence is loaded.
  var audio = new Audio(), list = null, btn = null, stopBtn = null, t = 0, s = 0;
  var PLAY = "<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M7 4v16l13-8z\"/></svg>", STOP = "<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M6 6h12v12H6z\"/></svg>", PAUSE = "<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M6 4h4v16H6zM14 4h4v16h-4z\"/></svg>", NAMES = ['Poem', 'Lesson', 'Poem again'];
  function label(b, state) {
    var txt = state === 'playing' ? 'Pause &middot; ' + NAMES[t] : state === 'paused' ? 'Resume &middot; ' + NAMES[t] : b.getAttribute('data-label');
    b.innerHTML = (state === 'playing' ? PAUSE : PLAY) + '<span>' + txt + '</span>';
  }
  function stop() {
    audio.pause(); audio.removeAttribute('src');
    if (btn) label(btn, null);
    if (stopBtn) stopBtn.remove();
    btn = null; list = null; stopBtn = null;
  }
  // Repeat (Ben, 2026-11-17): off, this part (poem / lesson / poem again), or the whole segment.
  var REP = ['off', 'part', 'all'], repLabel = {off: 'Repeat: off', part: 'Repeat: this part', all: 'Repeat: whole segment'}, rep = 'off';
  function paint() {
    if (!stopBtn) return;
    stopBtn.querySelectorAll('.chip').forEach(function (c, k) { c.classList.toggle('on', k === t); });
    var r = stopBtn.querySelector('.rep'); r.innerHTML = '<span>' + repLabel[rep] + '</span>'; r.classList.toggle('on', rep !== 'off');
  }
  function load() {
    if (list && t >= list.length && rep === 'all') t = 0;
    if (!list || t >= list.length) { stop(); return; }
    paint();
    if (s >= list[t].length) { t++; s = 0; load(); return; }
    audio.src = list[t][s]; audio.play().catch(function () {}); label(btn, 'playing');
  }
  audio.addEventListener('ended', function () { if (rep !== 'part') t++; s = 0; load(); });
  audio.addEventListener('error', function () { if (list) { s++; load(); } });
  document.querySelectorAll('.play').forEach(function (b) {
    b.addEventListener('click', function () {
      if (btn === b) {
        if (audio.paused) { audio.play().catch(function () {}); label(b, 'playing'); }
        else { audio.pause(); label(b, 'paused'); }
        return;
      }
      if (btn) stop();
      btn = b; list = JSON.parse(b.getAttribute('data-tracks')); t = 0; s = 0;
      // Controls while playing: jump to any part, repeat, stop.
      stopBtn = document.createElement('div');
      stopBtn.className = 'play-ctl';
      stopBtn.innerHTML = NAMES.map(function (nm, k) { return '<button type="button" class="btn chip" data-k="' + k + '"><span>' + nm + '</span></button>'; }).join('')
        + '<button type="button" class="btn rep"></button>'
        + '<button type="button" class="btn play-stop">' + STOP + '<span>Stop</span></button>';
      stopBtn.querySelectorAll('.chip').forEach(function (c) {
        c.addEventListener('click', function () { t = +c.getAttribute('data-k'); s = 0; load(); });
      });
      stopBtn.querySelector('.rep').addEventListener('click', function () { rep = REP[(REP.indexOf(rep) + 1) % 3]; paint(); });
      stopBtn.querySelector('.play-stop').addEventListener('click', stop);
      b.insertAdjacentElement('afterend', stopBtn);
      load();
    });
  });
  // Theme: light (the paper) or dark.
  var tb = document.querySelector('.theme-btn'), ORDER = ['light', 'dark'];
  function cur() { var m = document.documentElement.getAttribute('data-theme'); return ORDER.indexOf(m) < 0 ? 'light' : m; }
  function setTheme(m) {
    document.documentElement.setAttribute('data-theme', m);
    try { localStorage.setItem('pw-theme', m); } catch (e) {}
    if (tb) tb.textContent = 'Theme: ' + m;
  }
  if (tb) { tb.textContent = 'Theme: ' + cur(); tb.addEventListener('click', function () { setTheme(ORDER[(ORDER.indexOf(cur()) + 1) % ORDER.length]); }); }
  window.addEventListener('beforeprint', function () { document.querySelectorAll('details').forEach(function (d) { d.open = true; }); });
  // Field Guide: the phone bar's sheet, section links that unfold what they point at, and the
  // current section marked in the list.
  var tog = document.querySelector('[data-sheet]'), sheet = document.getElementById('sheet');
  if (tog) tog.addEventListener('click', function () { sheet.hidden = !sheet.hidden; tog.setAttribute('aria-expanded', String(!sheet.hidden)); });

  function secFor(key) { return document.getElementById('b-' + key); }
  document.querySelectorAll('.secnav a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var el = secFor(a.getAttribute('href').slice(1));
      e.preventDefault(); if (el) setTimeout(function () { el.scrollIntoView(); }, 0);
      if (el && el.tagName === 'DETAILS') el.open = true;
      if (sheet) { sheet.hidden = true; tog.setAttribute('aria-expanded', 'false'); }
    });
  });
  var all = [].slice.call(document.querySelectorAll('[data-sec]'));
  function here() {
    var secs = all.filter(function (x) { return x.getClientRects().length; }), cur = secs[0];
    var best = -Infinity;
    secs.forEach(function (x) { var y = x.getBoundingClientRect().top; if (y <= 110 && y > best) { best = y; cur = x; } });
    return cur;
  }
  function spy() {
    var cur = here(); if (!cur) return;
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      if (a.getAttribute('data-nav') === cur.id.replace(/^b-/, '')) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
  }
  window.addEventListener('scroll', spy, { passive: true }); spy();
  // Margin notes hang beside their lines without opening gaps in the poem; a long one nudges the next down.
  function hang() {
    var end = -Infinity, flow = window.innerWidth <= 760;
    document.querySelectorAll('.b-notes').forEach(function (n) {
      n.style.top = '0px';
      if (flow || !n.getClientRects().length) return;
      var y = n.getBoundingClientRect().top, d = Math.max(0, end + 6 - y);
      n.style.top = d + 'px'; end = y + d + n.scrollHeight;
    });
    var poem = document.querySelector('.b-poem');
    if (poem) { poem.style.marginBottom = '0px'; if (end > -Infinity) poem.style.marginBottom = Math.max(0, end + 20 - poem.getBoundingClientRect().bottom) + 'px'; }
  }
  // Point at a step, a question, a note or a quoted phrase: its words light up in the poem. Point at a line of
  // the poem: the steps that speak of it answer. If the poem is off screen, its lines come to you in a small card.
  (function () {
    var poem = document.querySelector('.b-poem'); if (!poem) return;
    var rows = [].slice.call(poem.querySelectorAll('.b-ln:not(.gap)')), svg = document.querySelector('.b-shape'), bars = svg ? svg.querySelectorAll('rect') : [];
    var echo = document.querySelector('.b-echo'), held = null, can = window.Highlight && window.CSS && CSS.highlights;
    function nodes(row) {
      var out = [], w = document.createTreeWalker(row.querySelector('.t'), NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) if (!n.parentNode.closest('.dot')) out.push(n);
      return out;
    }
    function text(row) { return nodes(row).map(function (n) { return n.data; }).join(''); }
    function range(row, words) {
      var at = text(row).toLowerCase().indexOf(words.toLowerCase()), end = at + words.length, pos = 0, r = document.createRange(), ok = false;
      if (at < 0) return null;
      nodes(row).forEach(function (n) {
        var a = pos, b = pos + n.data.length; pos = b;
        if (at >= a && at < b) r.setStart(n, at - a);
        if (end > a && end <= b) { r.setEnd(n, end - a); ok = true; }
      });
      return ok ? r : null;
    }
    document.querySelectorAll('.b-prose b').forEach(function (b) {
      var w = b.textContent.trim(), hit = [];
      rows.forEach(function (row, k) { if (w.length > 2 && range(row, w)) hit.push([k + 1, w]); });
      if (hit.length) { b.setAttribute('data-hl', JSON.stringify(hit.slice(0, 4))); b.tabIndex = 0; }
    });
    var src = [].slice.call(document.querySelectorAll('[data-hl]'));
    function off() {
      poem.classList.remove('on'); if (svg) svg.classList.remove('on');
      document.querySelectorAll('.b-ln.lit, .b-shape .lit').forEach(function (x) { x.classList.remove('lit'); });
      src.forEach(function (x) { x.classList.remove('act'); });
      if (can) CSS.highlights.delete('poem');
      echo.hidden = true;
    }
    function on(el) {
      off();
      var picks = JSON.parse(el.getAttribute('data-hl')), rs = [], seen = {}, card = '', shown = true;
      picks.forEach(function (p) {
        var row = rows[p[0] - 1]; if (!row) return;
        row.classList.add('lit'); if (bars[p[0] - 1]) bars[p[0] - 1].classList.add('lit');
        var r = range(row, p[1]); if (r) rs.push(r);
        var q = row.getBoundingClientRect(); if (q.bottom < 70 || q.top > window.innerHeight - 70) shown = false;
        if (!seen[p[0]]) { seen[p[0]] = 1; card += '<div><span class="n">' + p[0] + '</span><span></span></div>'; }
      });
      poem.classList.add('on'); if (svg) svg.classList.add('on'); el.classList.add('act');
      if (!shown) {
        echo.innerHTML = card;
        [].forEach.call(echo.children, function (d) {
          var row = rows[+d.firstChild.textContent - 1], to = d.lastChild; to.textContent = text(row);
          picks.forEach(function (p) {
            if (rows[p[0] - 1] !== row || !to.firstChild) return;
            var at = to.textContent.toLowerCase().indexOf(p[1].toLowerCase()); if (at < 0) return;
            var r = document.createRange(); r.setStart(to.firstChild, at); r.setEnd(to.firstChild, at + p[1].length); rs.push(r);
          });
        });
        echo.hidden = false;
      }
      if (can) { var h = new Highlight(); rs.forEach(function (r) { h.add(r); }); CSS.highlights.set('poem', h); }
    }
    var mouse = window.matchMedia('(hover: hover)').matches;
    src.forEach(function (el) {
      if (mouse) {
        el.addEventListener('mouseenter', function () { on(el); });
        el.addEventListener('mouseleave', function () { if (held) on(held); else off(); });
      }
      el.addEventListener('focus', function () { if (el.matches(':focus-visible')) on(el); });
      el.addEventListener('blur', function () { if (!held) off(); });
      el.addEventListener('click', function (e) { e.stopPropagation(); if (held === el) { held = null; off(); } else { held = el; on(el); } });
    });
    document.addEventListener('click', function () { if (held) { held = null; off(); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { held = null; off(); } });
    if (mouse) rows.forEach(function (row, k) {
      var mine = src.filter(function (x) { return x.classList.contains('num') && JSON.parse(x.getAttribute('data-hl')).some(function (p) { return p[0] === k + 1; }); });
      row.querySelector('.t').addEventListener('mouseenter', function () { mine.forEach(function (x) { x.classList.add('back'); }); });
      row.querySelector('.t').addEventListener('mouseleave', function () { mine.forEach(function (x) { x.classList.remove('back'); }); });
    });
  })();
  window.addEventListener('resize', hang); window.addEventListener('load', hang);

  hang();
  // Claude session links: desktop Macs try the app first, then the web.
  var isMac = /Mac/.test(navigator.platform) && !('ontouchstart' in window);
  document.querySelectorAll('.foot a[href^="https://claude.ai"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var href = a.href;
      if (!isMac || href.indexOf('https://claude.ai') !== 0) return;
      e.preventDefault();
      var tm = setTimeout(function () { window.location.href = href; }, 800);
      window.addEventListener('blur', function () { clearTimeout(tm); }, { once: true });
      window.location.href = 'claude://' + href.replace(/^https:\/\//, '');
    });
  });
})();
