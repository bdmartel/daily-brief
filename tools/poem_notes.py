#!/usr/bin/env python3
"""poem_notes.py: Ben's comments on the morning poems, and how they reach the next poem (2026-12-13).

Ben: "allow me to comment on poems on the brief page so you can capture what i like and don't like
and integrate".

On the page, under this morning's poem and under every poem in All the poems: "I like this one" /
"Not this one", a comment box, and a tap on any line marks it good (once), not working (twice) or
clears it (third). Everything is saved on the droplet by console/poem-notes.php (the page is on
github.io, so a device signs in once through the shared benmartel.com sign-in and keeps a key).

  poem_notes.py page   [--repo R] [--today YYYY-MM-DD]   put the comment block into index.html
  poem_notes.py pull                                     fetch the notes into the local cache
  poem_notes.py clause [--date D] [--no-pull]            prompt text for the verse model ('' if none)
  poem_notes.py show   [--no-pull]                       print the notes, for a person to read

The morning script calls `clause` before the poem is written and `page` after all_poems.py.
Cache: ~/.claude/daily-brief-poem-notes.json. If the pull fails, the cache is used; if there are no
notes, the clause is empty and the poem prompt is unchanged.
"""
import argparse, datetime, json, os, re, sys, urllib.request

API = 'https://tasks.benmartel.com/morning/poem-notes.php'
CACHE = os.path.expanduser('~/.claude/daily-brief-poem-notes.json')
HIST = os.path.expanduser('~/.claude/daily-brief-poem-history.jsonl')
ENV = os.path.expanduser('~/.claude/.env')
BEGIN, END = '<!--poem-notes-->', '<!--/poem-notes-->'
TITLE = re.compile(r'<title>(?:Daily Brief|Morning Poem) - ([A-Za-z]+ \d{1,2}, \d{4})</title>')
COMMENT_BUDGET = 6000   # characters of his comments shown to the model, newest first
MAX_LINES = 15          # marked lines of each kind, newest first
MAX_WHOLE = 2           # whole poems of each kind, newest first


# ---------------------------------------------------------------- notes: fetch, cache

def token():
    try:
        for l in open(ENV):
            if l.startswith('BRIEF_CONSOLE_TOKEN='):
                return l.split('=', 1)[1].strip().strip('"\'')
    except OSError:
        pass
    return ''


def pull():
    t = token()
    if not t:
        raise RuntimeError('BRIEF_CONSOLE_TOKEN missing from ~/.claude/.env')
    req = urllib.request.Request(API, headers={'Authorization': 'Bearer ' + t, 'User-Agent': 'poem-notes'})
    with urllib.request.urlopen(req, timeout=8) as r:
        j = json.loads(r.read().decode('utf-8'))
    notes = j.get('notes')
    if not j.get('ok') or not isinstance(notes, dict):
        raise RuntimeError('unexpected answer from the notes endpoint')
    tmp = CACHE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(notes, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CACHE)
    return notes


def load(do_pull=True):
    if do_pull:
        try:
            return pull()
        except Exception as e:                      # offline, droplet down: the cache still counts
            sys.stderr.write(f'poem_notes: pull failed ({e}); using the cache\n')
    try:
        with open(CACHE, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def lines_of(rec):
    """[(line number, mark, text, time)] whether the server sent an object or a list."""
    ls = rec.get('lines') or {}
    items = ls.items() if isinstance(ls, dict) else enumerate(ls)
    out = []
    for k, v in items:
        if isinstance(v, dict) and v.get('m') in ('like', 'dislike') and (v.get('text') or '').strip():
            out.append((int(k), v['m'], v['text'].strip(), v.get('t', 0)))
    return sorted(out)


# ---------------------------------------------------------------- the prompt clause

def verses():
    out = {}
    try:
        for l in open(HIST, encoding='utf-8'):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if d.get('date') and d.get('verse'):
                out[d['date']] = (d['verse'].strip() + ('\n' + d['motivator'].strip() if d.get('motivator') else ''))
    except OSError:
        pass
    return out


def label(day):
    try:
        return datetime.date.fromisoformat(day).strftime('%b %-d')
    except ValueError:
        return day


def one_line(s):
    return re.sub(r'\s+', ' ', s).strip()


def clause(notes, date):
    days = sorted((d for d in notes if d <= date and isinstance(notes[d], dict)), reverse=True)
    comments, good, bad, liked, disliked = [], [], [], [], []
    for d in days:
        r = notes[d]
        v = r.get('verdict') or ''
        if v == 'like': liked.append(d)
        if v == 'dislike': disliked.append(d)
        for c in r.get('comments') or []:
            if (c.get('text') or '').strip():
                comments.append((c.get('t', 0), d, one_line(c['text'])))
        for _, m, text, t in lines_of(r):
            (good if m == 'like' else bad).append((t, d, one_line(text)))
    if not (comments or good or bad or liked or disliked):
        return ''
    out = ["Ben reads these poems and marks them. What follows is his own reaction to past mornings. It outranks "
           "every other style note in this prompt except the hard rules. Write toward what he liked and away from "
           "what he did not. A line or poem he liked shows the kind of writing that lands with him: never reuse it, "
           "its image or its phrasing. Do not mention his comments in the poem."]
    if comments:
        comments.sort(reverse=True)
        out.append('\nHis comments, newest first:')
        used = 0
        for _, d, text in comments:
            if used and used + len(text) > COMMENT_BUDGET:
                break
            r = notes[d]
            about = f'the poem that began "{r["first"]}"' if r.get('first') else 'that morning\'s poem'
            felt = {'like': '; he liked that poem', 'dislike': '; he did not like that poem'}.get(r.get('verdict') or '', '')
            out.append(f'- {label(d)}, on {about}{felt}: {text}')
            used += len(text)
    for title, rows in (('Lines he marked as good:', good), ('Lines he marked as not working:', bad)):
        if rows:
            rows.sort(reverse=True)
            out.append('\n' + title)
            out += [f'- "{text}"' for _, _, text in rows[:MAX_LINES]]
    vs = verses()
    for title, ds in (('Poems he liked as a whole:', liked), ('Poems he did not like as a whole:', disliked)):
        if ds:
            out.append('\n' + title)
            for d in ds[:MAX_WHOLE]:
                body = vs.get(d) or notes[d].get('first') or ''
                out.append(f'--- {label(d)}\n{body}\n---')
            if len(ds) > MAX_WHOLE:
                firsts = [notes[d].get('first') for d in ds[MAX_WHOLE:MAX_WHOLE + 8] if notes[d].get('first')]
                if firsts:
                    out.append('Also, by first line: ' + ' | '.join(firsts))
    return '\n'.join(out)


def show(notes):
    if not notes:
        print('No poem notes yet.')
        return
    for d in sorted(notes, reverse=True):
        r = notes[d]
        print(f'{d}  {r.get("verdict") or "-":8} {r.get("first", "")}')
        for i, m, text, _ in lines_of(r):
            print(f'    line {i + 1} {"good" if m == "like" else "not working"}: {text}')
        for c in r.get('comments') or []:
            print(f'    comment: {one_line(c.get("text", ""))}')


# ---------------------------------------------------------------- the block on the page

CSS = (
    '.pn-box{margin:14px 0 4px;padding-top:12px;border-top:1px solid rgba(216,178,90,0.15);font-family:inherit;}'
    '.all-poems-card .pn-box{margin:0 0 12px 24px;}'
    '.pn-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;}'
    'button.pn-b{background:none;border:1px solid #d8b25a;color:#d8b25a;border-radius:14px;padding:5px 13px;font-size:12px;cursor:pointer;letter-spacing:0.04em;font-family:inherit;}'
    'button.pn-b.on{background:#d8b25a;color:#1a1814;}'
    'button.pn-b.no.on{background:#c97a6a;border-color:#c97a6a;color:#1a1814;}'
    '.pn-hint{flex:1 1 100%;font-size:11px;line-height:1.5;color:var(--text-muted,#9a948a);}'
    '.pn-write{display:flex;gap:8px;align-items:flex-end;margin-top:10px;}'
    '.pn-ta{flex:1 1 auto;min-width:0;box-sizing:border-box;background:rgba(255,255,255,0.04);border:1px solid rgba(216,178,90,0.35);border-radius:8px;color:var(--text,#e8e6e1);font-size:16px;line-height:1.45;font-family:inherit;padding:8px 10px;resize:vertical;}'
    '.pn-ta:focus{outline:none;border-color:#d8b25a;}'
    '.pn-list{margin-top:8px;}'
    '.pn-c{display:flex;gap:8px;align-items:baseline;padding:6px 0;font-size:14px;line-height:1.5;color:var(--text,#e8e6e1);border-top:1px solid rgba(216,178,90,0.1);}'
    '.pn-c .pn-ct{flex:0 0 auto;font-size:11px;color:var(--text-muted,#9a948a);min-width:44px;}'
    '.pn-c .pn-cx{flex:1 1 auto;white-space:pre-wrap;overflow-wrap:anywhere;}'
    'button.pn-x{flex:0 0 auto;background:none;border:none;color:var(--text-muted,#9a948a);font-size:11px;text-decoration:underline;cursor:pointer;padding:2px 0;font-family:inherit;}'
    '.pn-status{min-height:16px;margin-top:6px;font-size:12px;color:var(--text-muted,#9a948a);}'
    '.pn-status.bad{color:#e0907f;}'
    '.pn-status button.pn-b{margin-left:8px;}'
    '.pn-l{cursor:pointer;border-radius:3px;-webkit-tap-highlight-color:rgba(216,178,90,0.2);}'
    '.pn-l.like{background:rgba(216,178,90,0.22);box-shadow:0 0 0 3px rgba(216,178,90,0.22);color:#f0d595;}'
    '.pn-l.dislike{text-decoration:line-through;text-decoration-color:#c97a6a;color:var(--text-muted,#9a948a);}'
    '.pn-flag{font-size:11px;letter-spacing:0.04em;color:#d8b25a;white-space:nowrap;}'
    '.pn-flag.no{color:#c97a6a;}'
)

JS = r'''
(function(){
  var CFG = __CFG__;
  var LS = null; try { LS = window.localStorage; LS.getItem('pn_key'); } catch (e) { LS = null; }
  function get(k){ try { return LS ? LS.getItem(k) : null; } catch (e) { return null; } }
  function put(k, v){ try { if (!LS) return; if (v === null) LS.removeItem(k); else LS.setItem(k, v); } catch (e) {} }

  // Back from the one-time sign-in: the device key rides in the #fragment. Keep it, clean the address.
  var back = /[#&]pn=([A-Za-z0-9]{16,128})/.exec(location.hash || '');
  if (back) { put('pn_key', back[1]); try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {} }

  var key = get('pn_key'), notes = {}, boxes = {};
  if (key) { try { notes = JSON.parse(get('pn_cache') || '{}') || {}; } catch (e) { notes = {}; } }

  function rec(day){ var r = notes[day] || {}; return {first: r.first || '', verdict: r.verdict || '', lines: r.lines || {}, comments: r.comments || []}; }
  function el(tag, cls, text){ var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function when(t){ try { return new Date(t * 1000).toLocaleDateString('en-US', {month:'short', day:'numeric'}); } catch (e) { return ''; } }
  function say(b, msg, bad, signin){
    b.status.textContent = msg || ''; b.status.classList.toggle('bad', !!bad);
    if (signin) {
      var s = el('button', 'pn-b', 'sign in'); s.type = 'button';
      s.addEventListener('click', function(){ location.href = CFG.api + '?link=1'; });
      b.status.appendChild(s);
    }
    if (msg && !bad && !signin) setTimeout(function(){ if (b.status.textContent === msg) b.status.textContent = ''; }, 2500);
  }

  function paintBox(b){
    var r = rec(b.day);
    b.like.classList.toggle('on', r.verdict === 'like');
    b.no.classList.toggle('on', r.verdict === 'dislike');
    b.spans.forEach(function(s){
      var m = (r.lines[s.dataset.i] || {}).m || '';
      s.classList.toggle('like', m === 'like'); s.classList.toggle('dislike', m === 'dislike');
    });
    b.list.textContent = '';
    r.comments.forEach(function(c){
      var row = el('div', 'pn-c'); row.appendChild(el('span', 'pn-ct', when(c.t))); row.appendChild(el('span', 'pn-cx', c.text));
      var x = el('button', 'pn-x', 'remove'); x.type = 'button';
      x.addEventListener('click', function(){ send(b, {del: c.id}, function(n){ n.comments = n.comments.filter(function(k){ return k.id !== c.id; }); }); });
      row.appendChild(x); b.list.appendChild(row);
    });
  }
  function paintFlags(){
    document.querySelectorAll('details.poem-fold[data-day]').forEach(function(d){
      var r = notes[d.dataset.day], sum = d.querySelector('summary'), f = sum && sum.querySelector('.pn-flag');
      var n = r ? (r.comments || []).length + Object.keys(r.lines || {}).length : 0;
      var words = r ? [r.verdict === 'like' ? 'liked' : r.verdict === 'dislike' ? 'not this one' : '', n ? n + (n === 1 ? ' note' : ' notes') : ''].filter(Boolean).join(' · ') : '';
      if (!words) { if (f) f.remove(); return; }
      if (!f && sum) { f = el('span', 'pn-flag'); var first = sum.querySelector('.pf-first'); if (first) first.insertAdjacentElement('afterend', f); else sum.appendChild(f); }
      if (f) { f.textContent = words; f.classList.toggle('no', r.verdict === 'dislike'); }
    });
  }
  function paint(day){ (boxes[day] || []).forEach(paintBox); paintFlags(); }
  function keep(){ put('pn_cache', JSON.stringify(notes)); }

  // Change one morning's notes: show it at once, save it on the server, put it back if the save fails.
  function send(b, body, apply){
    var day = b.day;
    body.day = day; body.first = b.first;
    if (!key) {
      put('pn_pending', JSON.stringify(body));
      say(b, 'Sign in once on this device and it will be saved.', false, true);
      return;
    }
    var before = JSON.stringify(notes[day] || null), n = rec(day);
    n.lines = JSON.parse(JSON.stringify(n.lines)); n.comments = n.comments.slice();
    if (apply) apply(n);
    notes[day] = n; paint(day);
    say(b, 'Saving…');
    fetch(CFG.api, {method: 'POST', headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key}, body: JSON.stringify(body)})
      .then(function(r){ return r.json().then(function(j){ return {s: r.status, j: j}; }); })
      .then(function(x){
        if (x.s === 401) {
          key = null; put('pn_key', null); put('pn_cache', null); put('pn_pending', JSON.stringify(body));
          notes[day] = JSON.parse(before); if (!notes[day]) delete notes[day]; paint(day);
          say(b, 'This device needs to sign in again to save.', true, true); return;
        }
        if (!x.j || !x.j.ok) throw new Error((x.j && x.j.error) || 'not saved');
        if (x.j.rec) notes[day] = x.j.rec; else delete notes[day];
        keep(); paint(day); say(b, 'Saved.');
        if (body.add) { b.ta.value = ''; put('pn_draft_' + day, null); }
      })
      .catch(function(){
        notes[day] = JSON.parse(before); if (!notes[day]) delete notes[day]; paint(day);
        say(b, 'Not saved. Check the connection and try again.', true);
      });
  }

  function build(textEl, day){
    if (!textEl || textEl.dataset.pn) return null;
    textEl.dataset.pn = '1';
    var raw = textEl.textContent.replace(/\r/g, '').split('\n'), spans = [], first = '';
    textEl.textContent = '';
    raw.forEach(function(line, i){
      if (line.trim()) {
        var s = el('span', 'pn-l', line); s.dataset.i = i; spans.push(s); textEl.appendChild(s);
        if (!first) first = line.trim();
      }
      if (i < raw.length - 1) textEl.appendChild(document.createTextNode('\n'));
    });
    var b = {day: day, first: first, spans: spans};
    var box = el('div', 'pn-box'), row = el('div', 'pn-row');
    b.like = el('button', 'pn-b', 'I like this one'); b.like.type = 'button';
    b.no = el('button', 'pn-b no', 'Not this one'); b.no.type = 'button';
    row.appendChild(b.like); row.appendChild(b.no);
    row.appendChild(el('span', 'pn-hint', 'Tap a line to mark it: once for good, twice for not working, a third time to clear.'));
    b.list = el('div', 'pn-list');
    var write = el('div', 'pn-write');
    b.ta = el('textarea', 'pn-ta'); b.ta.rows = 2; b.ta.placeholder = 'What worked, what didn’t?';
    b.ta.value = get('pn_draft_' + day) || '';
    b.ta.addEventListener('input', function(){ put('pn_draft_' + day, b.ta.value || null); });
    var save = el('button', 'pn-b', 'save'); save.type = 'button';
    write.appendChild(b.ta); write.appendChild(save);
    b.status = el('div', 'pn-status');
    box.appendChild(row); box.appendChild(b.list); box.appendChild(write); box.appendChild(b.status);
    textEl.insertAdjacentElement('afterend', box);

    function verdict(v){
      var next = rec(day).verdict === v ? '' : v;
      send(b, {verdict: next}, function(n){ n.verdict = next; });
    }
    b.like.addEventListener('click', function(){ verdict('like'); });
    b.no.addEventListener('click', function(){ verdict('dislike'); });
    save.addEventListener('click', function(){
      var text = b.ta.value.trim();
      if (!text) { b.ta.focus(); return; }
      send(b, {add: {text: text}}, function(n){ n.comments.push({id: 'new', t: Math.floor(Date.now() / 1000), text: text}); });
    });
    spans.forEach(function(s){
      s.addEventListener('click', function(){
        if (String(window.getSelection && window.getSelection()) !== '') return;   // selecting text is not a mark
        var cur = (rec(day).lines[s.dataset.i] || {}).m || '', next = cur === '' ? 'like' : cur === 'like' ? 'dislike' : '';
        var text = s.textContent.trim(), i = +s.dataset.i;
        send(b, {line: {i: i, text: text, m: next}}, function(n){ if (next) n.lines[i] = {m: next, text: text}; else delete n.lines[i]; });
      });
    });
    (boxes[day] = boxes[day] || []).push(b);
    paintBox(b);
    return b;
  }

  function buildRow(d){ return build(d.querySelector('.pf-text'), d.dataset.day); }
  function start(){
    var card = document.querySelector('.poem-card');
    var today = card ? build(card.querySelector('div[style*="pre-line"]'), CFG.today) : null;
    document.addEventListener('toggle', function(e){
      var d = e.target;
      if (d && d.classList && d.classList.contains('poem-fold') && d.open) buildRow(d);
    }, true);
    paintFlags();

    // Something typed or tapped before signing in: save it now that the device has its key.
    function replay(){
      var p = null; try { p = JSON.parse(get('pn_pending') || 'null'); } catch (e) {}
      if (!p || !key || !back) return;
      put('pn_pending', null);
      var b = (p.day === CFG.today && today) || null;
      if (!b) {
        var d = document.querySelector('details.poem-fold[data-day="' + p.day + '"]');
        if (d) { d.open = true; b = buildRow(d) || (boxes[p.day] || [])[0]; }
      }
      if (!b) return;
      var day = p.day; delete p.day; delete p.first;
      send(b, p, function(n){
        if ('verdict' in p) n.verdict = p.verdict;
        if (p.line) { if (p.line.m) n.lines[p.line.i] = {m: p.line.m, text: p.line.text}; else delete n.lines[p.line.i]; }
        if (p.add) n.comments.push({id: 'new', t: Math.floor(Date.now() / 1000), text: p.add.text});
      });
      try { b.status.scrollIntoView({block: 'center'}); } catch (e) {}
    }
    if (!key) return;
    fetch(CFG.api, {headers: {'Authorization': 'Bearer ' + key}})
      .then(function(r){ if (r.status === 401) { key = null; put('pn_key', null); put('pn_cache', null); notes = {}; } return r.json(); })
      .then(function(j){
        if (j && j.ok && j.notes) { notes = j.notes; keep(); }
        Object.keys(boxes).forEach(paint); paintFlags(); replay();
      })
      .catch(function(){ replay(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
'''


def block(today):
    cfg = json.dumps({'api': API, 'today': today})
    return (f'{BEGIN}\n<style>{CSS}</style>\n<script>{JS.replace("__CFG__", cfg)}</script>\n{END}\n')


def strip_block(s):
    i, j = s.find(BEGIN), s.find(END)
    if 0 <= i < j:
        return s[:i] + s[j + len(END):].lstrip('\n')
    return s


def page(repo, today):
    path = os.path.join(repo, 'index.html')
    with open(path, encoding='utf-8') as f:
        s = f.read()
    if not today:                                   # the page's morning = its title date + 1 day
        t = TITLE.search(s[:4096])
        if not t:
            raise SystemExit('poem_notes: no page title to date the poem by; pass --today')
        today = (datetime.datetime.strptime(t.group(1), '%B %d, %Y').date() + datetime.timedelta(days=1)).isoformat()
    s = strip_block(s)
    k = s.rfind('</body>')
    if k < 0:
        raise SystemExit('poem_notes: index.html has no </body>')
    s = s[:k] + block(today) + s[k:]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s)
    print(f'poem notes block written for {today}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['page', 'pull', 'clause', 'show'])
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--today', default='')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--no-pull', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'page':
        page(a.repo, a.today)
    elif a.cmd == 'pull':
        print(f'{len(pull())} mornings with notes')
    elif a.cmd == 'clause':
        try:
            text = clause(load(not a.no_pull), a.date)
        except Exception as e:                      # never let a bad note stop the morning poem
            sys.stderr.write(f'poem_notes: clause failed ({e})\n')
            text = ''
        if text:
            print(text)
    elif a.cmd == 'show':
        show(load(not a.no_pull))


if __name__ == '__main__':
    main()
