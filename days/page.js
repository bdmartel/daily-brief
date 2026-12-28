(function () {
  var D = JSON.parse(document.getElementById('d').textContent), A = D.asks, $ = function (s) { return document.querySelector(s); };
  var fig = $('.a-sheet'), box = $('#stem'), card = $('.a-card'), first = card.innerHTML, held = -1, leaves = [], stem, len, wide;
  // Each ask: [time, chapter, state, his words, what came of it, where it sits on the stem from 0 to 1]. The day's number picks the plant.
  var SEED = Math.round(Date.parse(D.day + 'T12:00:00Z') / 864e5), KIND = SEED % 6;
  function r(k, n) { var x = Math.sin(k * 127.1 + n * 311.7 + SEED * 17.3) * 43758.5453; return x - Math.floor(x); }
  // One plant, two ways up: lying along the day on a wide screen, climbing it on a phone.
  function draw() {
    wide = window.innerWidth > 760;
    var L = wide ? 1160 : Math.max(520, 180 + 17 * A.length), W = wide ? 410 : 390, m = wide ? 50 : 40, mid = W / 2;
    function P(u, v) { return wide ? [u, mid + v] : [mid + v, L - u]; }
    function f(p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }
    function U(x) { return m + x * (L - 2 * m); }
    function V(u) { return Math.sin(u / 118 + SEED) * 15 + Math.sin(u / 47 + SEED * 2) * 4; }
    var h = '', a, b, k, u;
    D.night.forEach(function (n) { a = P(n[0] ? U(n[0]) : 0, -mid); b = P(n[1] < 1 ? U(n[1]) : L, mid);
      h += '<rect class="a-night" x="' + Math.min(a[0], b[0]) + '" y="' + Math.min(a[1], b[1]) + '" width="' + Math.abs(a[0] - b[0]) + '" height="' + Math.abs(a[1] - b[1]) + '"/>';
      if (n[2] && n[0] && n[0] < .93) { a = P(U(n[0]) + (wide ? 6 : 16), wide ? -mid + 18 : mid - 8); h += '<text x="' + a[0] + '" y="' + a[1] + '"' + (wide ? '' : ' text-anchor="end"') + '>' + n[2] + '</text>'; } });
    D.ticks.forEach(function (n) { u = U(n[0]); a = P(u, wide ? mid - 26 : -mid + 8); b = P(u, wide ? mid - 34 : -mid + 16);
      h += '<path class="a-tick" d="M' + f(a) + 'L' + f(b) + '"/>'; a = P(u, wide ? mid - 10 : -mid + 20); h += '<text x="' + a[0] + '" y="' + (a[1] + (wide ? 0 : 4)) + '"' + (wide ? ' text-anchor="middle"' : '') + '>' + n[1] + '</text>'; });
    for (k = 0; k < 9; k++) { var s = (k - 4) / 4, z = 20 + r(k, 1) * 22; h += '<path class="a-root" d="M' + f(P(m, V(m))) + 'Q' + f(P(m - z * .4, V(m) + s * 14)) + ' ' + f(P(m - z, V(m) + s * (36 + r(k, 2) * 26))) + '"/>'; }
    var d = 'M' + f(P(m, V(m))); for (u = m + 6; u <= L - m; u += 6) d += 'L' + f(P(u, V(u)));
    h += '<path class="a-stem" id="st" stroke-width="2.4" d="' + d + '"/>';
    A.forEach(function (x, i) {
      var u = U(x[5]), side = i % 2 ? 1 : -1, ring = Math.floor(i / 2) % 3, far = [36, 76, 116][ring] + r(i, 4) * 14, lean = (r(i, 5) - .35) * 30, size = 27 + r(i, 6) * 9;
      if (!wide) far = far * .9 - (side < 0 ? 6 : 0);
      var p = P(u, V(u)), q = P(u + lean, V(u) + side * far), an = Math.atan2(q[1] - p[1], q[0] - p[0]) * 180 / Math.PI, bud = x[2] === 'bud', fell = x[2] === 'fell', w = bud ? size * .2 : size * .36, l = bud ? size * .7 : size, g = '';
      if (fell) g += '<path class="drop" d="M' + f(p) + 'L' + f(q) + '"/>'; else g += '<path class="vein" d="M' + f(p) + 'Q' + f([(p[0] + q[0]) / 2 + (wide ? 5 : 0), (p[1] + q[1]) / 2 + (wide ? 0 : 5)]) + ' ' + f(q) + '"/>';
      g += '<g transform="translate(' + f(q) + ') rotate(' + (an + (fell ? 70 : (r(i, 7) - .5) * 40)).toFixed(0) + ')"><path class="body" d="' + blade(bud ? 0 : KIND, l, w) + '"/>';
      g += '<path class="vein" d="M0 0L' + l * .9 + ' 0' + (bud ? '' : 'M' + l * .3 + ' 0L' + l * .5 + ' ' + -w * .6 + 'M' + l * .3 + ' 0L' + l * .5 + ' ' + w * .6 + 'M' + l * .55 + ' 0L' + l * .72 + ' ' + -w * .45 + 'M' + l * .55 + ' 0L' + l * .72 + ' ' + w * .45) + '"/><circle class="hit" cx="' + l / 2 + '" r="17"/></g>';
      h += '<g class="leaf ' + x[2] + '" data-leaf="' + i + '" tabindex="0" role="button" aria-label="' + x[0] + ', ' + x[3].replace(/"/g, '') + '"><g class="g" style="transform-origin:' + p[0].toFixed(0) + 'px ' + p[1].toFixed(0) + 'px">' + g + '</g></g>';
    });
    box.innerHTML = '<svg viewBox="0 0 ' + (wide ? L + ' ' + W : W + ' ' + L) + '" role="group" aria-label="A pressed plant. Each leaf is one thing you asked for.">' + h + '</svg>';
    leaves = [].slice.call(box.querySelectorAll('.leaf')); stem = $('#st'); len = stem.getTotalLength(); stem.style.strokeDasharray = len;
    leaves.forEach(function (g) { var i = +g.getAttribute('data-leaf');
      g.addEventListener('mouseenter', function () { show(i); }); g.addEventListener('focus', function () { show(i); }); g.addEventListener('click', function () { show(i); }); });
    grow(1);
  }
  // Six leaves, one for each day in turn: plain, round, heart, toothed, lobed like an oak, long like a willow.
  function blade(k, l, w) {
    function p(x, y) { return (l * x).toFixed(1) + ' ' + (w * y).toFixed(1); }
    if (k === 1) return 'M0 0C' + p(.02, -1.7) + ' ' + p(.98, -1.7) + ' ' + p(1, 0) + 'C' + p(.98, 1.7) + ' ' + p(.02, 1.7) + ' 0 0Z';
    if (k === 2) return 'M0 0C' + p(-.3, -1.5) + ' ' + p(.4, -1.7) + ' ' + p(1, 0) + 'C' + p(.4, 1.7) + ' ' + p(-.3, 1.5) + ' 0 0Z';
    if (k === 5) return 'M0 0C' + p(.3, -.7) + ' ' + p(.8, -.6) + ' ' + p(1.2, 0) + 'C' + p(.8, .6) + ' ' + p(.3, .7) + ' 0 0Z';
    if (k === 3 || k === 4) { var up = [], n = k === 3 ? 6 : 4, j, x, y; for (j = 0; j < n; j++) { x = (j + .5) / n; y = Math.sin(Math.PI * Math.pow(x, .8)) * 1.15 + .1; up.push([x, y]); }
      var d = 'M0 0', side = function (s, list, back) { list.forEach(function (q, j) { var step = .5 / n, x0 = q[0] - (back ? -step : step), x1 = q[0] + (back ? -step : step), dip = q[1] * (k === 3 ? .78 : .5);
        d += k === 3 ? 'L' + p(q[0] + step * .7, s * q[1]) + 'L' + p(back ? x1 : x1, s * dip) : 'Q' + p(x0, s * q[1] * 1.25) + ' ' + p(q[0], s * q[1] * 1.1) + 'Q' + p(x1, s * q[1] * 1.25) + ' ' + p(x1, s * dip); }); };
      side(-1, up, false); d += 'L' + p(1.06, 0); side(1, up.slice().reverse(), true); return d + 'Z'; }
    return 'M0 0C' + p(.25, -1.3) + ' ' + p(.7, -1) + ' ' + p(1, 0) + 'C' + p(.7, 1) + ' ' + p(.25, 1.3) + ' 0 0Z';
  }
  function grow(x) {
    stem.style.strokeDashoffset = len * (1 - x);
    leaves.forEach(function (g, i) { g.classList.toggle('not', x < 1 && A[i][5] > x); });
  }
  function light(list) { fig.classList.toggle('some', !!list); leaves.forEach(function (g, i) { g.classList.toggle('lit', !!list && list.indexOf(i) >= 0); }); }
  function tell(i) { var x = A[i]; card.innerHTML = '<span class="lab"></span><q></q><p></p>'; card.children[0].textContent = x[0] + ({bud: ' · in bud', fell: ' · dropped'}[x[2]] || ''); card.children[1].textContent = x[3]; card.children[2].textContent = x[4]; }
  function show(i) { held = i; light([i]); tell(i); }
  function rest() { held = -1; card.innerHTML = first; light(null); }
  box.addEventListener('mouseleave', function () { rest(); if (!V.paused) follow(true); });
  document.querySelectorAll('[data-k]').forEach(function (e) { var i = +e.getAttribute('data-k'); e.addEventListener('mouseenter', function () { light([i]); }); e.addEventListener('mouseleave', function () { light(null); if (!V.paused) follow(true); });
    e.addEventListener('click', function () { show(i); fig.scrollIntoView({behavior: 'smooth', block: 'center'}); }); });

  // The narrator: the free voice made on Ben's Mac, made as one file for the whole page, only after a tap, then kept (stars/site/speak.js). Sentences light as they are read; tap one to start there.
  var play = $('#play'), seek = $('#seek'), now = $('#now'), clockEl = $('#left'), rate = $('#rate'), pickv = $('#voice'), S = [], ch = -1, cur = null, saved = 0, RATES = [1, 1.25, 1.5, .85], drag = false, t0 = 0, first0 = [], said = '';
  document.querySelectorAll('.a-say span').forEach(function (s) { var t = s.textContent, c = +s.getAttribute('data-c'), z = t0 + Math.max(.9, t.length / 14.5) + .25; if (first0[c] === undefined) first0[c] = t0;
    var x = {t: t, b: t0, e: z, h: D.names[c], d: null, el: s.parentNode, s: s, c: c}; S.push(x); t0 = z; s.addEventListener('click', function () { if (cur === x && !V.paused) V.pause(); else go(x.b); }); });
  var DUR = t0;
  FREE.forEach(function (v) { var o = document.createElement('option'); o.value = v[0]; o.textContent = v[1]; pickv.appendChild(o); });
  var V = Speaker({el: $('#au'), url: '/say', VS: S, shut: function () { return false; }, voice: function () { return pickv.value || 'af_heart'; }, fail: function (m) { said = m; follow(); label(); }, rec: null});
  function mmss(x) { x = Math.max(0, Math.round(x)); return Math.floor(x / 60) + ':' + ('0' + x % 60).slice(-2); }
  function go(t) { V.currentTime = t; V.play(); }
  function follow(force) {
    var t = V.currentTime, s = S[0]; S.forEach(function (x) { if (t >= x.b - .02) s = x; }); var c = s.c;
    if (!drag) seek.value = t; clockEl.textContent = mmss((DUR - t) / V.playbackRate); now.textContent = said || (V.wait ? 'Loading' + (V.pct > 0 && V.pct < 100 ? ' ' + V.pct + '%' : '') : D.names[c]); now.classList.toggle('bad', !!said);
    if (V.paused && !force) return;
    if (s !== cur) { if (cur) cur.s.classList.remove('now'); cur = s; s.s.classList.add('now'); var b = s.s.getBoundingClientRect(); if (Date.now() - touched > 5000 && (b.top < 90 || b.bottom > innerHeight - 120)) s.s.scrollIntoView({behavior: 'smooth', block: 'center'}); }
    if (c === 0) grow(Math.min(1, .02 + t / Math.max(1, first0[1] - 1.5))); else if (ch !== c || force) grow(1);
    if (ch !== c || force) { ch = c; document.querySelectorAll('.a-say').forEach(function (p) { p.classList.toggle('on', +p.getAttribute('data-c') === c); });
      if (held < 0) light(c ? A.map(function (x, i) { return x[1] === c ? i : -1; }).filter(function (i) { return i >= 0; }) : null); }
  }
  var touched = 0; ['wheel', 'touchmove'].forEach(function (e) { addEventListener(e, function () { touched = Date.now(); }, {passive: true}); });
  function save(p) { saved = Date.now(); fetch('/state', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json'}, body: JSON.stringify({day: D.day, pos: p === undefined ? V.currentTime : p, rate: V.playbackRate, voice: pickv.value})}).catch(function () {}); }
  function label() { play.querySelector('span').textContent = V.paused ? (V.currentTime > 1 ? 'Resume' : 'Listen') : 'Pause'; }
  play.addEventListener('click', function () { if (V.paused) V.play(); else V.pause(); }); $('#play2').addEventListener('click', function () { go(0); });
  V.addEventListener('play', function () { said = ''; held = -1; label(); follow(true); });
  V.addEventListener('wait', function () { follow(); }); V.addEventListener('load', function () { if (V.wait) follow(); });
  V.addEventListener('pause', function () { label(); save(); grow(1); light(null); document.querySelectorAll('.a-say').forEach(function (p) { p.classList.remove('on'); }); if (cur) cur.s.classList.remove('now'); cur = null; ch = -1; follow(); });
  V.addEventListener('ended', function () { save(0); label(); follow(); });
  V.addEventListener('timeupdate', function () { follow(); if (Date.now() - saved > 8000 && !V.paused) save(); });
  seek.max = DUR; seek.addEventListener('input', function () { drag = true; clockEl.textContent = mmss((DUR - seek.value) / V.playbackRate); }); seek.addEventListener('change', function () { drag = false; V.currentTime = +seek.value; follow(!V.paused); label(); });
  function hop(n) { V.currentTime = Math.max(0, Math.min(DUR - .5, V.currentTime + n)); follow(); label(); }
  $('#back').addEventListener('click', function () { hop(-15); }); $('#fwd').addEventListener('click', function () { hop(15); });
  function setRate(x) { V.playbackRate = x; rate.setAttribute('data-r', x); rate.textContent = x + 'x'; }
  rate.addEventListener('click', function () { setRate(RATES[(RATES.indexOf(+rate.getAttribute('data-r')) + 1) % RATES.length]); save(); follow(); });
  pickv.addEventListener('change', function () { V.again(); save(); });
  addEventListener('pagehide', function () { if (!V.paused) save(); });
  if ('mediaSession' in navigator && window.MediaMetadata) { navigator.mediaSession.metadata = new MediaMetadata({title: D.title, artist: D.when, artwork: [{src: '/icon-512.png', sizes: '512x512', type: 'image/png'}]});
    [['play', function () { V.play(); }], ['pause', function () { V.pause(); }], ['seekbackward', function () { hop(-15); }], ['seekforward', function () { hop(15); }]].forEach(function (a) { try { navigator.mediaSession.setActionHandler(a[0], a[1]); } catch (e) {} }); }
  fetch('/state?day=' + D.day).then(function (r) { return r.json(); }).then(function (s) { if (!V.paused) return; if (s.voice && FREE.some(function (v) { return v[0] === s.voice; })) pickv.value = s.voice; if (s.rate) setRate(+s.rate); if (s.pos > 3 && s.pos < DUR - 5) V.currentTime = s.pos; follow(); label(); if (V.warm) V.warm(); }).catch(function () {});   // warm only brings in a reading that was already made; nothing is made before a tap
  draw(); follow(); var was = wide; addEventListener('resize', function () { if ((innerWidth > 760) !== was) { was = !was; draw(); } });
})();
