#!/usr/bin/env python3
"""poem_roundup.py: the weekly poetry workshop at poetry.benmartel.com (2026-10-15).

Ben, 2026-10-15: "make a sort of lesson roundup weekly for the poems that gets published once a
week for me to sit down and really get inspired to write some of my own poetry, lean in on what's
been learned, how to utilize it, and the lesson should be visually laid out as well, divided in 7
parts, with further examples, an expound of the week's poem lessons".

Every morning's lesson (poem-preface) teaches one technique on that morning's poem. Once a week this
gathers seven mornings (poem, lesson, technique) and builds a workshop page with one part per
morning: the technique in a sentence, the morning's lines with the technique marked, the lesson
taken further, more examples (real poems quoted only from tools/anthology.json, so every quoted line
is verbatim, plus a fresh example), steps for using it, an exercise and a checklist for the draft.

  poem_roundup.py --end 2026-10-15     build the week ending that morning and deploy it
  poem_roundup.py --if-due             what the guard runs: Sundays (or the first run after), the
                                       week Sunday to Saturday, unless the last one overlaps it
  poem_roundup.py --render             re-render every saved week from poetry/data (no API call)
  --collect                            only gather the week; --no-deploy skips the upload

Each morning's lesson comes from lesson.json in its audio folder (the morning script writes it;
older mornings are transcribed once from poem-preface.mp3). Data: poetry/data/<end>.json (in git).
Site: poetry/site/ (gitignored), uploaded by poetry/deploy.sh.
"""
import argparse, datetime, html, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import recent_mornings  # noqa: E402  (morning_of: an archive folder's morning)
import sounds  # noqa: E402  (where each morning's sounds are online)

DATA = os.path.join(REPO, 'poetry', 'data')
SITE = os.path.join(REPO, 'poetry', 'site')
DEPLOY = os.path.join(REPO, 'poetry', 'deploy.sh')
ANTHOLOGY = os.path.join(HERE, 'anthology.json')
STATE = os.path.expanduser('~/.claude/poem-roundup-state')
LOCK = os.path.expanduser('~/.claude/poem-roundup.lock')
MODEL = 'claude-opus-5-5'
SITE_URL = 'https://poetry.benmartel.com'
BRIEF_URL = 'https://bdmartel.github.io/daily-brief'
SESSION_URL = 'https://claude.ai/code/session_01NbSUjahHck8yBftYTDzmE1'
# Each morning's sounds are on Cloudflare (tools/sounds.py). GitHub only as the fallback for a
# morning whose upload failed (the morning script then commits that day's sounds there).
GH = BRIEF_URL + '/'

# Same list and order as PREFACE_TECHNIQUES in ~/.claude/scripts/daily-dashboard.sh; the morning
# of day D teaches TECHNIQUES[(day of year + 5) % 12]. Only used for mornings before lesson.json.
TECHNIQUES = [
    "entering mid-action, with no setup at all",
    "letting one plain object carry the feeling",
    "the turn — the exact line where picture becomes meaning, and how the poem earns it",
    "line breaks — where the breath falls, and what the break withholds for a beat",
    "sound — the consonants and vowels doing quiet work, worth saying aloud",
    "verbs over adjectives — how the action words carry the weight",
    "the second person — how 'you' pulls the reader into the room",
    "withholding — what the poem refuses to name or explain, and why that works",
    "the exit — leaving on an image instead of a statement",
    "scale — moving between the tiny and the large in a few lines",
    "repetition with a difference — a word or shape returning changed",
    "time — how the poem moves through it, or holds still",
]
KEYS = ['mid-action', 'plain-object', 'turn', 'line-breaks', 'sound', 'verbs', 'second-person',
        'withholding', 'exit', 'scale', 'repetition', 'time']


# ---------------------------------------------------------------- the week's mornings

def page_morning(page):
    """The morning a brief page played: its title's date + 1 day (the title names the day summarized)."""
    try:
        with open(page, encoding='utf-8') as f:
            m = re.search(r'<title>(?:Daily Brief|Morning Poem) - ([A-Za-z]+ \d{1,2}, \d{4})</title>', f.read(4096))
        if m:
            return datetime.datetime.strptime(m.group(1), '%B %d, %Y').date() + datetime.timedelta(days=1)
    except (OSError, ValueError):
        pass
    return None


def locate(day):
    """Folder, page and audio URL bases for one morning, or None if it isn't on disk."""
    if page_morning(os.path.join(REPO, 'index.html')) == day:
        folder = os.path.join(REPO, 'audio')
        if os.path.exists(os.path.join(folder, sounds.MARK)):
            bases = [f'{sounds.URL}/m/{day}/']
        else:  # not uploaded: on GitHub until the next run archives it to archive/<next run's date>-audio/
            nxt = (day + datetime.timedelta(days=1)).isoformat()
            bases = [GH + f'archive/{nxt}-audio/', GH + 'audio/']
        return {'folder': folder, 'page': os.path.join(REPO, 'index.html'), 'bases': bases}
    for d in sorted(os.listdir(os.path.join(REPO, 'archive')), reverse=True):
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}-audio', d) and recent_mornings.morning_of(REPO, d[:-6]) == day:
            folder = os.path.join(REPO, 'archive', d)
            rel = sounds.rel_for(folder)
            bases = [f'{sounds.URL}/{rel}/'] if rel in sounds.online() else [GH + f'archive/{d}/']
            return {'folder': folder, 'page': os.path.join(REPO, 'archive', d[:-6] + '.html'), 'bases': bases}
    return None


def poem_from_page(page):
    with open(page, encoding='utf-8') as f:
        s = f.read()
    i = s.find('class="poem-card"')
    m = re.search(r'<div style="font-family:Georgia[^>]*>(.*?)</div>', s[i:], re.S) if i >= 0 else None
    return html.unescape(m.group(1)).strip() if m else ''


CLOSER = re.compile(r'^[\s"“”]*so\s*[—–\-,]*\s*up\s*[.!?…"“”]*\s*$', re.I)


def norm(t):
    return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()


def tidy_poem(text):
    """The poem as it should have read: the closer once, at the end. On 7 of 33 mornings (Sep 19 to
    Oct 14) the verse model wrote its own ending too, so the page showed the motivator and So, up
    twice. Drop every closer line but the last, and verse lines that repeat the closing motivator."""
    lines = text.split('\n')
    closers = [i for i, t in enumerate(lines) if CLOSER.match(t)]
    if len(closers) < 2:
        return text
    last = closers[-1]
    motivator = norm(' '.join(t for t in lines[closers[-2] + 1:last] if t.strip()))
    keep = [t for i, t in enumerate(lines) if i == last or not CLOSER.match(t)]
    cut = keep.index(lines[last]) if lines[last] in keep else len(keep)
    head, tail = keep[:cut], keep[cut:]
    body = [t for t in head]
    # the motivator's last appearance (just before the closer) stays; an earlier copy goes
    end = len(body)
    while end and not body[end - 1].strip():
        end -= 1
    start = end
    while start and body[start - 1].strip():
        start -= 1
    if motivator and norm(' '.join(body[start:end])) == motivator:
        k = start
        while k and not body[k - 1].strip():
            k -= 1
        for a in range(k, -1, -1):
            for b in range(a + 1, k + 1):
                if norm(' '.join(t for t in body[a:b] if t.strip())) == motivator and \
                        all(not t.strip() for t in body[b:k]):
                    body = body[:a] + body[start:end] + body[end:]
                    k = -1
                    break
            if k < 0:
                break
    out = '\n'.join(body + tail)
    return re.sub(r'\n{3,}', '\n\n', out).strip()


_whisper = []


def transcribe(mp3):
    if not _whisper:
        import warnings
        warnings.filterwarnings('ignore')
        import whisper
        _whisper.append(whisper.load_model('small'))
    return _whisper[0].transcribe(mp3, language='en', fp16=False)['text'].strip()


def week(end, count=7):
    """The mornings from end-6 to end that exist, oldest first."""
    out = []
    for k in range(count - 1, -1, -1):
        day = end - datetime.timedelta(days=k)
        loc = locate(day)
        if not loc:
            continue
        path = os.path.join(loc['folder'], 'lesson.json')
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
        else:
            d = {'morning': day.isoformat(),
                 'technique': TECHNIQUES[(day.timetuple().tm_yday + 5) % 12],
                 'poem': poem_from_page(loc['page']), 'lesson': '', 'lesson_source': 'transcribed'}
            if os.path.exists(os.path.join(loc['folder'], 'poem-preface.mp3')):
                d['lesson'] = transcribe(os.path.join(loc['folder'], 'poem-preface.mp3'))
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
        if not d.get('poem'):
            continue
        d['poem'] = tidy_poem(d['poem'])
        files = {f: os.path.exists(os.path.join(loc['folder'], f))
                 for f in ('poem-first.mp3', 'poem-preface.mp3', 'poem-again.mp3', 'poem.mp3')}
        d.update(date=day, bases=loc['bases'], files=files)
        out.append(d)
    return out


# ---------------------------------------------------------------- asking Claude

def api_key():
    if os.environ.get('ANTHROPIC_API_KEY'):
        return os.environ['ANTHROPIC_API_KEY']
    try:
        with open(os.path.expanduser('~/.claude/.env'), encoding='utf-8') as f:
            for line in f:
                m = re.match(r'\s*(?:export\s+)?ANTHROPIC_API_KEY\s*=\s*["\']?([^"\'\s]+)', line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    sys.exit('poem_roundup: no ANTHROPIC_API_KEY')


def verse(lines):
    """Indexes of the lines that count: blank stanza-break lines get no number."""
    return [i for i, t in enumerate(lines) if t.strip()]


def numbered(lines):
    out, n = [], 0
    for t in lines:
        if t.strip():
            n += 1
            out.append(f'{n:>3}  {t}')
        else:
            out.append('')
    return '\n'.join(out)


SYSTEM = """You are a plainspoken poetry-writing teacher. You write Ben's weekly workshop, the kind of \
lesson he works through at a table with a pen. Ben is a beginner who is building a farming life in the \
New Hampshire hills and wants to learn to write poems of his own. Every morning this week he heard a \
short poem and a spoken lesson of 100 to 150 words that taught one technique on it. The workshop takes \
those seven lessons further: what each one is really doing, more examples, how to use it, and a \
writing exercise. It should leave him wanting to write."""

SPEC = """Write the workshop as one JSON object, nothing before or after it, in this shape:
{
  "intro": "2 or 3 sentences: what this week's seven lessons add up to, and how the techniques work together",
  "week_prompt": "one writing exercise that uses two or three of this week's techniques at once, at most 40 words",
  "parts": [ one object per morning, in the order given:
    {
      "technique": "2 to 4 words naming the technique the lesson actually taught",
      "definition": "one plain sentence, at most 20 words",
      "excerpt": [first_line, last_line],
      "marks": [ {"line": n, "words": "exact words copied from line n", "note": "at most 10 words"} ],
      "deeper": ["paragraph", "paragraph", "paragraph"],
      "examples": [ {"poem": "anthology id", "lines": [first_line, last_line], "note": "one or two sentences"} ],
      "fresh": {"lines": ["line", "line"], "note": "one sentence"},
      "steps": [ {"head": "2 to 4 words", "detail": "at most 22 words"} ],
      "exercise": "one writing task for 10 to 15 minutes, at most 35 words",
      "checklist": ["at most 12 words"],
      "keep": "the one rule to remember, at most 8 words"
    }
  ]
}

Rules for each part:
- technique: follow what the lesson actually taught. The lesson sometimes swapped the scheduled technique for the nearest one the poem really uses.
- excerpt: line numbers from that morning's poem (numbered below), 3 to 8 lines that show the technique best.
- marks: 2 to 4 marks inside the excerpt. "words" must be copied exactly, character for character, from that line, and be short (1 to 6 words). The note says what the marked words are doing.
- deeper: 2 or 3 short paragraphs, 150 to 230 words in all, that go well past the morning lesson: what the technique is really doing to a reader or listener and why it works; the most common beginner mistake with it and how to fix it; and how it works together with another technique from earlier in this week, by name (lean on what he has already learned). Point at the morning poem's actual words.
- examples: exactly 2, from the anthology only, by id and line numbers, at most 8 lines each, from 2 different poems that clearly show this technique. The note says exactly what to notice in those lines. Never use the same anthology poem twice in the workshop.
- fresh: 3 to 6 lines you write now that show the technique cleanly, set in Ben's world (barn, woodpile, stove, sheep, garden beds, frost, a truck, the hills). Not a copy of the morning poem. The note says what it does.
- steps: 3 or 4 steps, in order, for using the technique while drafting or revising.
- exercise: one specific task with a concrete subject from his life. checklist: 3 or 4 checks for the draft.
- keep: short, plain, worth taping above the desk.

Rules for all prose:
- Plain, literal sentences, mostly short. Speak to him as you. No jargon unless you define it in the same sentence.
- When you mention words from a poem, wrap them in double square brackets, like [[throws]]. Never use quotation marks of any kind.
- Never use an em dash or an en dash anywhere. Use commas, periods or colons.
- No gushing, no exclamation marks, no talk about the magic of words or painting pictures.
"""


def build_prompt(days, anthology, last):
    parts = []
    for i, d in enumerate(days):
        lines = d['poem'].split('\n')
        parts.append(
            f"PART {i + 1}: {d['date']:%A %B} {d['date'].day}\n"
            f"Scheduled technique: {d['technique']}\n"
            f"The morning lesson ({'transcribed from the audio, so a few words may be off' if d.get('lesson_source') == 'transcribed' else 'as spoken'}):\n"
            f"{d['lesson'] or '(no lesson that morning; teach the scheduled technique on this poem)'}\n"
            f"The morning poem, numbered:\n{numbered(lines)}")
    anth = []
    for p in anthology:
        anth.append(f"id: {p['id']} | {p['poet']}, {p['title']} ({p['year']}) | good for: {', '.join(p.get('good_for', []))}\n"
                    f"{numbered(p['lines'])}")
    avoid = ''
    if last:
        used = sorted({e['poem'] for prt in last.get('parts', []) for e in prt.get('examples', [])})
        ex = [prt.get('exercise', '') for prt in last.get('parts', [])]
        avoid = ("\n\nLAST WEEK'S WORKSHOP already used these anthology poems; choose others: "
                 + ', '.join(used) + "\nLast week's exercises, so yours are different:\n- " + '\n- '.join(ex))
    return (SPEC + '\n\nTHE WEEK\n\n' + '\n\n'.join(parts)
            + '\n\nTHE ANTHOLOGY (public-domain poems; quote only these, by id and line numbers)\n\n'
            + ('\n\n'.join(anth) if anth else '(empty: leave "examples" as an empty list)') + avoid)


def ask(system, user, max_tokens=48000):
    body = json.dumps({'model': MODEL, 'max_tokens': max_tokens, 'system': system,
                       'messages': [{'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
        'content-type': 'application/json', 'x-api-key': api_key(), 'anthropic-version': '2023-06-01'})
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.load(r)
    text = ''.join(b.get('text', '') for b in d.get('content', []) if b.get('type') == 'text')
    try:  # the last reply, kept for when something goes wrong
        with open(os.path.join(REPO, 'poetry', 'last-reply.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return text, d.get('stop_reason'), d.get('usage', {})


def parse(text):
    a, b = text.find('{'), text.rfind('}')
    return json.loads(text[a:b + 1])


# ---------------------------------------------------------------- checking what came back

def clean_prose(s):
    """The Utility rules: no em or en dashes and no quotation marks in copy."""
    s = str(s or '').strip()
    s = re.sub(r'\s*[—–]\s*', ', ', s)
    s = re.sub(r'[“"]([^”"\n]{1,80})[”"]', r'[[\1]]', s)
    return s.replace('“', '').replace('”', '').replace('"', '')


def clean_line(s):
    return re.sub(r'\s*[—–]\s*', ', ', str(s or '')).rstrip()


def span(pair, n, longest):
    try:
        a, b = int(pair[0]), int(pair[1])
    except (TypeError, ValueError, IndexError):
        return None
    a, b = max(1, a), min(n, b)
    if a > b:
        return None
    return a, min(b, a + longest - 1)


def check(raw, days, anthology):
    """Keep only what can be shown truthfully: real line numbers, words that are really on the line,
    anthology quotes that exist. Everything else is dropped, not guessed."""
    poems = {p['id']: p for p in anthology}
    out = {'intro': clean_prose(raw.get('intro')), 'week_prompt': clean_prose(raw.get('week_prompt')), 'parts': []}
    rparts = raw.get('parts') or []
    used = set()
    for i, d in enumerate(days):
        r = rparts[i] if i < len(rparts) and isinstance(rparts[i], dict) else {}
        lines = d['poem'].split('\n')
        V = verse(lines)
        ex = span(r.get('excerpt') or [], len(V), 9) or (1, min(len(V), 6))
        marks = []
        for m in (r.get('marks') or [])[:4]:
            words, note = str(m.get('words', '')).strip(), clean_prose(m.get('note'))
            if not words:
                continue
            try:
                ln = int(m.get('line'))
            except (TypeError, ValueError):
                ln = 0
            if not (ex[0] <= ln <= ex[1] and words in lines[V[ln - 1]]):
                ln = next((k for k in range(ex[0], ex[1] + 1) if words in lines[V[k - 1]]), 0)
            if ln:
                marks.append({'line': ln, 'words': words, 'note': note})
        examples = []
        for e in (r.get('examples') or [])[:3]:
            p = poems.get(str(e.get('poem', '')))
            if not p or p['id'] in used:
                continue
            sp = span(e.get('lines') or [], len(verse(p['lines'])), 8)
            if not sp:
                continue
            used.add(p['id'])
            examples.append({'poem': p['id'], 'lines': list(sp), 'note': clean_prose(e.get('note'))})
            if len(examples) == 2:
                break
        fresh = r.get('fresh') or {}
        out['parts'].append({
            'morning': d['date'].isoformat(),
            'technique': clean_prose(r.get('technique')) or d['technique'].split(' —')[0].split(',')[0].capitalize(),
            'definition': clean_prose(r.get('definition')),
            'excerpt': list(ex), 'marks': marks,
            'deeper': [clean_prose(p) for p in (r.get('deeper') or []) if str(p).strip()][:4],
            'examples': examples,
            'fresh': {'lines': [clean_line(t) for t in (fresh.get('lines') or [])][:8], 'note': clean_prose(fresh.get('note'))},
            'steps': [{'head': clean_prose(s.get('head')), 'detail': clean_prose(s.get('detail'))}
                      for s in (r.get('steps') or [])[:5] if isinstance(s, dict)],
            'exercise': clean_prose(r.get('exercise')),
            'checklist': [clean_prose(c) for c in (r.get('checklist') or [])[:5] if str(c).strip()],
            'keep': clean_prose(r.get('keep')),
        })
    return out


# ---------------------------------------------------------------- the page (Field Guide look)

CSS = """
/* Field Guide (~/.claude/design/field-guide.md), Ben 2026-12-19: "remake the poetry page with it".
   One thing per page: a cover for the week, then a page for each lesson. */
:root { color-scheme: light; --paper: #f8f6ef; --panel: #f1eee4; --ink: #1d1b18; --muted: #6a655b; --rule: #d8d3c5; --bar: 3.75rem;
  --serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", "URW Palladio L", Georgia, serif;
  --mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
/* Dark (Ben, 2026-11-17: "add dark mode optionality"): the same page by lamplight, on the button only,
   so the paper is what opens. */
:root[data-theme="dark"] { color-scheme: dark; --paper: #181612; --panel: #22201a; --ink: #ece8dc; --muted: #a29c8d; --rule: #403c31; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink); font-family: var(--serif); font-size: 1.125rem; line-height: 1.5; overflow-wrap: break-word; -webkit-text-size-adjust: 100%; }
a { color: inherit; }
:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
.mono, .top, .pn, .lab, .count, .btn, .n, .cap b, .foot, .dock button { font-family: var(--mono); font-size: .75rem; letter-spacing: .06em; text-transform: uppercase; font-weight: 400; }

.top { position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: .9rem; min-height: var(--bar); padding: 0 2rem; background: var(--paper); border-bottom: 1px solid var(--rule); }
.top a { text-decoration: none; display: inline-flex; align-items: center; min-height: 2.75rem; }
.brand { padding-right: 1rem; border-right: 1px dashed var(--rule); white-space: nowrap; }
.crumbs { display: flex; align-items: center; gap: .7rem; flex: 1; min-width: 0; color: var(--muted); }
.top .theme-btn { margin-left: auto; }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: .6rem; min-height: 2.75rem; padding: 0 .8rem; border: 1px solid var(--rule); border-radius: 0; background: var(--panel); color: var(--ink); cursor: pointer; }
.btn:hover { border-color: var(--ink); }
.btn.primary { border-color: var(--ink); }
.btn svg { width: .8rem; height: .8rem; fill: currentColor; }

.frame { display: grid; grid-template-columns: 248px minmax(0, 1fr) 248px; }
.rail { position: sticky; top: var(--bar); align-self: start; max-height: calc(100vh - var(--bar)); overflow: auto; padding: 1.75rem 1.25rem 2rem 1.5rem; }
.main { min-width: 0; padding: 1.6rem 2rem 4.5rem; border-left: 1px solid var(--rule); border-right: 1px solid var(--rule); min-height: calc(100vh - var(--bar)); }
.col { max-width: 42.5rem; margin: 0 auto; }
.railhead { margin: 0 0 .7rem; padding-bottom: .45rem; border-bottom: 1px solid var(--ink); font-size: .8rem; letter-spacing: .18em; text-transform: uppercase; font-weight: 400; line-height: 1.3; }
ol + .railhead, .list + .railhead { margin-top: 2rem; }
.secnav { list-style: none; margin: 0; padding: 0; }
.secnav a { display: flex; align-items: baseline; gap: .8rem; padding: .45rem .5rem; text-decoration: none; font-size: 1rem; line-height: 1.3; }
.secnav a:hover, .secnav a[aria-current] { background: var(--panel); }
.n { color: var(--muted); letter-spacing: 0; }

.pn { display: flex; justify-content: space-between; gap: 1rem; margin: 0 -1rem 2rem; }
.pn a { display: inline-flex; align-items: center; min-height: 2.75rem; text-decoration: none; }
h1 { max-width: 36rem; margin: 0 auto; font-weight: 400; font-size: clamp(2rem, 1.1rem + 3vw, 3rem); line-height: 1.1; letter-spacing: -.015em; text-align: center; text-wrap: balance; }
.aside { margin: .9rem 0 0; text-align: center; font-style: italic; color: var(--muted); }
.hr { width: 12.5rem; max-width: 60%; height: 1px; margin: 1.5rem auto 2rem; background: var(--ink); }
.status { border: 1px solid var(--rule); background: var(--panel); }
.row { display: grid; grid-template-columns: 6.5rem minmax(0, 1fr); gap: .2rem 1rem; align-items: baseline; padding: .95rem 1.5rem 1.05rem; }
.row + .row { border-top: 1px dashed var(--rule); }
.row p { margin: 0; line-height: 1.45; }
.lab { color: var(--muted); }

details > summary { list-style: none; cursor: pointer; }
details > summary::-webkit-details-marker { display: none; }
.pm { position: relative; flex: none; align-self: center; width: .95rem; height: .95rem; margin-left: auto; transition: transform .2s; }
.pm::before, .pm::after { content: ""; position: absolute; background: var(--ink); }
.pm::before { left: 0; right: 0; top: calc(50% - .5px); height: 1px; }
.pm::after { top: 0; bottom: 0; left: calc(50% - .5px); width: 1px; }
details[open] > summary .pm { transform: rotate(45deg); }
[data-sec] { scroll-margin-top: calc(var(--bar) + 1rem); }
.lead { margin: 3rem 0 2rem; border-top: 1px dashed var(--rule); border-bottom: 1px dashed var(--rule); }
.lead > summary { display: grid; grid-template-columns: .95rem 1fr .95rem; align-items: center; gap: .75rem; padding: 1.05rem 0 .95rem; }
.lead h2 { grid-column: 2; margin: 0; font-weight: 400; font-size: .9rem; letter-spacing: .2em; text-transform: uppercase; text-align: center; line-height: 1.3; }
.lead .body { padding: .4rem 0 1.5rem; }
.fold { margin-top: .75rem; border: 1px solid var(--rule); background: var(--panel); }
.fold > summary { display: flex; align-items: baseline; gap: .8rem; padding: 1.35rem 1.5rem; }
.fold h2 { margin: 0; font-weight: 400; font-size: 1.6rem; line-height: 1.15; letter-spacing: -.01em; }
.count { color: var(--muted); }
.fold .body { padding: 0 1.5rem 1.5rem; }
.fold .body > p { margin: 0 0 .9rem; }

.poem { line-height: 1.6; }
.ln { display: grid; grid-template-columns: 2.25rem 1fr; }
.ln .n { text-align: right; padding: .35rem .9rem 0 0; }
.ln.gap { height: .8rem; }
.mk { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: .22em; }
.dot { font-family: var(--mono); font-size: .68rem; vertical-align: super; line-height: 1; margin-left: .15rem; color: var(--muted); }
.legend { list-style: none; margin: 1.25rem 0 0; padding: .9rem 0 0; border-top: 1px dashed var(--rule); }
.legend li { display: grid; grid-template-columns: 2.25rem 1fr; margin: .45rem 0; font-size: 1rem; line-height: 1.4; }
.legend .dot { vertical-align: 0; text-align: right; padding: .25rem .9rem 0 0; margin: 0; }
.playrow { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: 1.5rem; }
.playrow > .btn { flex: 1 1 14rem; }
.play-ctl { flex: 1 1 100%; order: 3; display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; }
.play-ctl .btn { padding: 0 .4rem; }
.play-ctl .chip.on, .play-ctl .rep.on { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.play-ctl .rep, .play-ctl .play-stop { grid-column: span 3; }
.whole { display: none; margin-top: 1.5rem; padding-top: 1.25rem; border-top: 1px dashed var(--rule); }
.whole.open { display: block; }
.ex + .ex { margin-top: 1.5rem; padding-top: 1.25rem; border-top: 1px dashed var(--rule); }
.cap b { display: block; margin-bottom: .1rem; color: var(--muted); }
.cap i { display: block; margin-bottom: .8rem; }
.note { margin: .8rem 0 0; font-style: italic; color: var(--muted); font-size: 1rem; line-height: 1.45; }
.num { display: grid; grid-template-columns: 2.25rem 1fr; margin: 0 0 1rem; }
.num .n { padding-top: .3rem; }
.num h3 { margin: 0; font-weight: 400; font-size: 1.2rem; line-height: 1.3; }
.num p { margin: .15rem 0 0; font-size: 1rem; }
.checks { list-style: none; margin: 0; padding: 0; }
.checks li { position: relative; padding: .55rem 0 .55rem 1.9rem; }
.checks li + li { border-top: 1px dashed var(--rule); }
.checks li::before { content: ""; position: absolute; left: 0; top: .9rem; width: .8rem; height: .8rem; border: 1px solid var(--ink); }
.keep { margin: 2.5rem auto 0; max-width: 30rem; padding-top: 1.25rem; border-top: 1px solid var(--ink); text-align: center; font-style: italic; }

.intro { margin: 2.25rem 0; }
.list { border-top: 1px solid var(--rule); }
.list a { display: grid; grid-template-columns: 2.25rem minmax(0, 1fr); align-items: baseline; padding: 1.05rem .25rem; border-bottom: 1px solid var(--rule); text-decoration: none; }
.list a:hover { background: var(--panel); }
.list strong { display: block; font-weight: 400; font-size: 1.5rem; line-height: 1.2; letter-spacing: -.01em; }
.list small { display: block; margin-top: .15rem; font-size: 1rem; font-style: italic; color: var(--muted); }
.foot { margin: 0; padding: 1.2rem 2rem; border-top: 1px solid var(--rule); color: var(--muted); line-height: 1.8; }

.dock { display: none; position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; background: var(--paper); border-top: 1px solid var(--rule); padding-bottom: env(safe-area-inset-bottom); }
.dock > button { width: 100%; min-height: 3.25rem; border: 0; background: none; color: inherit; cursor: pointer; }
.sheet { max-height: min(70vh, 34rem); overflow: auto; padding: 1rem 1rem 1.25rem; border-bottom: 1px solid var(--rule); }
.sheet[hidden] { display: none; }
.sheet .secnav a { padding: .7rem .5rem; }

@media (max-width: 999px) {
  .top { padding: 0 1rem; position: static; }
  .frame { display: block; }
  .rail { display: none; }
  .main { padding: .9rem 1rem 3rem; border: 0; min-height: 0; }
  .pn { margin: 0 0 1.6rem; }
  .row { grid-template-columns: 1fr; padding-left: 1rem; padding-right: 1rem; }
  .fold > summary { padding: 1.15rem 1rem; }
  .fold .body { padding: 0 1rem 1.25rem; }
  [data-sec] { scroll-margin-top: 1rem; }
  .foot { padding: 1.2rem 1rem; }
  body { padding-bottom: calc(3.25rem + env(safe-area-inset-bottom)); }
  .dock { display: block; }
}
@media (max-width: 480px) { .crumbs .wk { display: none; } }

/* Two takes on one page (Ben, 2026-12-19: "try again and keep the previous iteration i can tap through").
   Take 1 is the panels and folds above. Take 2, .b-*, is the annotated page: poem first, notes in the margin. */
[data-v="1"] .v2, [data-v="2"] .v1 { display: none !important; }
.flip { position: fixed; left: 1rem; bottom: 1rem; z-index: 35; display: flex; border: 1px solid var(--ink); background: var(--paper); }
.flip button { min-width: 3rem; min-height: 2.75rem; border: 0; border-radius: 0; background: none; color: var(--ink); font-family: var(--mono); font-size: .9rem; cursor: pointer; }
.flip button[aria-pressed="true"] { background: var(--ink); color: var(--paper); }
/* Ben, 2026-12-19: the sidebar from take 1, the full page from take 2, and no bigger text on a bigger screen. */
.b-frame { display: grid; grid-template-columns: 248px minmax(0, 1fr); }
.b-frame > .rail { min-height: calc(100vh - var(--bar)); border-right: 1px solid var(--rule); }
.rail { padding-bottom: 5.5rem; }
.b { width: 100%; margin: 0; padding: 1.5rem 2.5rem 6rem; }
/* Ben, 2026-12-19: "left align scale near and far and put another part right". Title hard left by the
   sidebar; the definition and the sound on the right, over the same column the notes use. */
.b-head { display: grid; grid-template-columns: minmax(0, 1fr) 36%; gap: 1rem 2.5rem; align-items: start; padding: 1rem 0 2rem; border-bottom: 1px solid var(--ink); }
.b-head .play { width: 100%; margin-top: 1.25rem; }
.b-head .play-ctl { margin-top: .5rem; }
.b-strip { display: flex; gap: .25rem; margin-left: -.8rem; }
.b-strip a { display: grid; place-items: center; min-width: 2.75rem; min-height: 2.75rem; font-family: var(--mono); font-size: .8rem; color: var(--muted); text-decoration: none; }
.b-strip a[aria-current] { color: var(--ink); text-decoration: underline; text-underline-offset: .5em; }
.b h1 { max-width: none; margin: 0; text-align: left; font-size: clamp(2rem, 1.1rem + 3vw, 3rem); line-height: 1.1; letter-spacing: -.015em; }
.b-def { margin: .55rem 0 0; font-size: 1.125rem; line-height: 1.45; font-style: italic; color: var(--muted); }
.b-jump { display: flex; flex-wrap: wrap; gap: 0 1.4rem; }
.b-jump a { display: inline-flex; align-items: center; min-height: 2.75rem; font-family: var(--mono); font-size: .75rem; letter-spacing: .06em; text-transform: uppercase; text-decoration: none; color: var(--muted); }
.b-jump a:hover { color: var(--ink); }
.b-poem { padding: 3rem 0 3.5rem; font-size: 1.125rem; line-height: 1.6; }
.b-ln { display: grid; grid-template-columns: minmax(0, 1fr) 36%; gap: 0 2.5rem; align-items: baseline; color: var(--muted); }
.b-ln.in { color: var(--ink); }
.b-ln > span:first-child { padding-left: 1.2em; text-indent: -1.2em; }
.b-ln.gap { height: 1.2rem; }
.b-notes { position: relative; }
.b-ln .mk { text-decoration-color: var(--muted); }
.b-note { font-size: 1rem; line-height: 1.35; font-style: italic; color: var(--ink); padding-left: 1rem; border-left: 1px solid var(--ink); }
.b-note + .b-note { display: block; margin-top: .35rem; }
.b-notes { display: block; }
.b-notes > span { display: block; }
.b-sec { display: grid; grid-template-columns: 11rem minmax(0, 40rem); gap: 1rem 2.5rem; padding: 2.25rem 0 2.5rem; border-top: 1px solid var(--rule); }
.b-sec > h2 { margin: .3rem 0 0; font-weight: 400; font-size: .8rem; letter-spacing: .18em; text-transform: uppercase; line-height: 1.4; }
.b-sec p { margin: 0 0 1rem; } .b-sec p:last-child { margin-bottom: 0; }
.b-sec .in .note { margin-top: 1rem; }
.b b { font-weight: 400; font-style: italic; } .b .note b, .b .b-note b, .b .b-def b { font-style: normal; }
.b-ex { border-bottom: 1px dashed var(--rule); }
.b-ex > summary { display: flex; align-items: baseline; gap: 1rem; padding: .8rem 0; min-height: 2.75rem; }
.b-ex:first-child > summary { padding-top: 0; }
.b-ex summary i { color: var(--muted); }
.b-ex .in { padding: .25rem 0 1.5rem; }
.b-keep { margin: 0; padding: 2.5rem 0; border-top: 1px solid var(--ink); text-align: center; font-size: 1.25rem; line-height: 1.4; font-style: italic; }
.b-next { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1rem 2rem; padding-top: 1.25rem; border-top: 1px solid var(--rule); }
.b-next a { text-decoration: none; line-height: 1.35; }
.b-next a:last-child { margin-left: auto; text-align: right; }
.b-next .lab { display: block; font-size: .75rem; }
.b-toc a { display: grid; grid-template-columns: 3rem minmax(0, 1fr) 36%; gap: .2rem 0; align-items: baseline; padding: 1.05rem 0; border-top: 1px solid var(--rule); text-decoration: none; }
.b-toc strong { padding-right: 2.5rem; font-weight: 400; font-size: 1.5rem; line-height: 1.2; letter-spacing: -.01em; }
.b-toc small { display: block; margin-top: .25rem; font-size: 1rem; line-height: 1.4; letter-spacing: 0; }
.b-toc a:first-child { border-top: 0; }
.b-toc a:hover strong { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: .15em; }
.b-toc em { color: var(--muted); line-height: 1.35; }
.b-weeks { display: flex; flex-wrap: wrap; gap: 0 1.6rem; }
.b-weeks a { display: inline-flex; align-items: center; min-height: 2.75rem; text-underline-offset: .25em; text-decoration-color: var(--rule); }
.b-weeks a[aria-current] { text-decoration-color: var(--ink); }
@media (max-width: 1299px) {
  /* one column: the two halves fold back into reading order */
  .b-two { display: flex; flex-direction: column; } .b-two > div { display: contents; }
  .b-try { order: 1; } #b-deeper { order: 2; } #b-examples { order: 3; } #b-use { order: 4; } #b-check { order: 5; }
}
@media (min-width: 761px) { .b-notes { height: 0; } }
/* Ben, 2026-12-19: "i want to see more content on the page the wider screen". Width buys columns, not bigger type. */
@media (min-width: 1300px) {
  .b { padding: 1.25rem 2.5rem 4rem; }
  .b-head { padding: .75rem 0 1.5rem; }
  .b-head, .b-two { grid-template-columns: minmax(0, 1fr) 35%; gap: 0 3rem; }
  .b-two { display: grid; align-items: start; }
  .b-two .b-ln { grid-template-columns: minmax(0, 1fr) minmax(14.5rem, 30%); gap: 0 1.25rem; }
  .b-steps { display: grid; grid-template-columns: 1fr 1fr; gap: .25rem 2rem; }
  .b-poem { padding: 1.75rem 0 2.5rem; }
  .b-sec { display: block; padding: 1.75rem 0; }
  .b-sec > h2 { margin: 0 0 .9rem; }
  .b-two .b-sec:first-child { border-top: 0; }
  .b-toc a { grid-template-columns: 2.5rem minmax(0, 1fr) 40%; padding: .85rem 0; }
  .b-keep { padding: 1.75rem 0; }
}
@media (min-width: 1000px) { .b-strip, .b-jump, .b-past { display: none; } }
@media (max-width: 999px) { .b-frame { display: block; } .flip { bottom: calc(4rem + env(safe-area-inset-bottom)); } .b-jump { display: none; } }
@media (max-width: 760px) {
  .b { padding: .5rem 1rem 4.5rem; }
  .b-head { display: block; padding: .75rem 0 1.5rem; }
  .b-poem { padding: 2rem 0 2.5rem; }
  .b-ln { display: block; padding: .1rem 0; }
  .b-ln > span:first-child { display: block; }
  .b-notes { margin: .4rem 0 .9rem 1.2em; }
  .b-sec { display: block; padding: 1.75rem 0; } .b-sec > h2 { margin-bottom: 1rem; }
  .b-toc a { grid-template-columns: 2.25rem minmax(0, 1fr); } .b-toc em { grid-column: 2; }
  .b-keep { padding: 3rem 0; }
}
@page { size: letter; margin: 0.6in; }
@media print {
  :root:root:root { color-scheme: light; --paper: #fff; --panel: #fff; --ink: #000; --muted: #333; --rule: #999; }
  .top, .rail, .pn, .dock, .playrow, .foot, .flip, .b-strip, .b-jump, .b .play, .b-next { display: none !important; }
  .frame, .b-frame { display: block; } .main { border: 0; padding: 0; min-height: 0; } body { padding: 0; }
  .whole { display: block; }
}
"""

PLAY_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16l13-8z"/></svg>'
PAUSE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4h4v16H6zM14 4h4v16h-4z"/></svg>'
STOP_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6h12v12H6z"/></svg>'

JS = """
(function () {
  // Poem, lesson, poem: one player for the page. Each track lists URLs to try in order (this
  // morning's sounds move from audio/ to the archive at the next run).
  // Ben, 2026-11-17: "add pause options on the hear buttons". The playing button pauses and
  // resumes; a Stop button appears beside it while a sequence is loaded.
  var audio = new Audio(), list = null, btn = null, stopBtn = null, t = 0, s = 0;
  var PLAY = %(play)s, STOP = %(stop)s, PAUSE = %(pause)s, NAMES = ['Poem', 'Lesson', 'Poem again'];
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
  // The whole poem opens and closes right where you press play (Ben, 2026-11-17), and starting
  // the poem opens it so you can read along.
  function whole(sec, open) {
    var w = sec.querySelector('.whole'), tg = sec.querySelector('.whole-toggle');
    if (!w || !tg) return;
    w.classList.toggle('open', open);
    tg.setAttribute('aria-expanded', open ? 'true' : 'false');
    tg.innerHTML = '<span>' + (open ? 'Hide the whole poem' : 'Show the whole poem') + '</span>';
  }
  document.querySelectorAll('.whole-toggle').forEach(function (tg) {
    tg.addEventListener('click', function () {
      var sec = tg.closest('.sec'); whole(sec, !sec.querySelector('.whole').classList.contains('open'));
    });
  });
  document.querySelectorAll('.play').forEach(function (b) {
    b.addEventListener('click', function () {
      if (btn !== b && b.closest('.sec')) whole(b.closest('.sec'), true);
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
      stopBtn.querySelector('.rep').addEventListener('click', function () { rep = REP[(REP.indexOf(rep) + 1) %% 3]; paint(); });
      stopBtn.querySelector('.play-stop').addEventListener('click', stop);
      b.insertAdjacentElement('afterend', stopBtn);
      load();
    });
  });
  // Theme: light (the paper) or dark.
  var tb = document.querySelector('.theme-btn'), ORDER = ['light', 'dark'];
  function cur() { return document.documentElement.getAttribute('data-theme') || 'light'; }
  function setTheme(m) {
    document.documentElement.setAttribute('data-theme', m);
    try { localStorage.setItem('pw-theme', m); } catch (e) {}
    if (tb) tb.textContent = 'Theme: ' + m;
  }
  if (tb) { tb.textContent = 'Theme: ' + cur(); tb.addEventListener('click', function () { setTheme(ORDER[(ORDER.indexOf(cur()) + 1) %% 3]); }); }
  window.addEventListener('beforeprint', function () { document.querySelectorAll('details').forEach(function (d) { d.open = true; }); });
  // Field Guide: the phone bar's sheet, section links that unfold what they point at, and the
  // current section marked in the list.
  var tog = document.querySelector('[data-sheet]'), sheet = document.getElementById('sheet');
  if (tog) tog.addEventListener('click', function () { sheet.hidden = !sheet.hidden; tog.setAttribute('aria-expanded', String(!sheet.hidden)); });
  function take() { return document.documentElement.getAttribute('data-v'); }
  function secFor(key) { return document.getElementById((take() === '2' ? 'b-' : '') + key); }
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
  // The 1 / 2 switch: same lesson, same section, other take. Sound keeps playing across it.
  function flip(v) {
    if (v === take()) return;
    var cur = here(), y = cur ? cur.getBoundingClientRect().top : 0, deep = cur && y <= 110;
    document.documentElement.setAttribute('data-v', v);
    try { localStorage.setItem('pw-take', v); } catch (e) {}
    if (btn) {
      var other = document.querySelector('.v' + v + ' .play');
      if (other) { label(btn, null); btn = other; btn.insertAdjacentElement('afterend', stopBtn); label(btn, audio.paused ? 'paused' : 'playing'); }
    }
    var to = deep && secFor(cur.id.replace(/^b-/, ''));
    if (to) to.scrollIntoView(); else if (!deep) window.scrollTo(0, Math.min(window.scrollY, 200));
    hang(); press(); spy();
  }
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
  window.addEventListener('resize', hang); window.addEventListener('load', hang);
  function press() { document.querySelectorAll('.flip button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-take') === take())); }); }
  document.querySelectorAll('.flip button').forEach(function (b) { b.addEventListener('click', function () { flip(b.getAttribute('data-take')); }); });
  document.addEventListener('keydown', function (e) { if ((e.key === '1' || e.key === '2') && !e.metaKey && !e.ctrlKey && !e.altKey) flip(e.key); });
  press(); hang();
  // Claude session links: desktop Macs try the app first, then the web.
  var isMac = /Mac/.test(navigator.platform) && !('ontouchstart' in window);
  document.querySelectorAll('.foot a[href^="https://claude.ai"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var href = a.href;
      if (!isMac || href.indexOf('https://claude.ai') !== 0) return;
      e.preventDefault();
      var tm = setTimeout(function () { window.location.href = href; }, 800);
      window.addEventListener('blur', function () { clearTimeout(tm); }, { once: true });
      window.location.href = 'claude://' + href.replace(/^https:\\/\\//, '');
    });
  });
})();
""" % {'play': json.dumps(PLAY_SVG), 'stop': json.dumps(STOP_SVG), 'pause': json.dumps(PAUSE_SVG)}


def esc(s):
    return html.escape(str(s or ''), quote=True)


def prose(s):
    """Escape, then show [[poem words]] in bold."""
    return re.sub(r'\[\[(.+?)\]\]', r'<b>\1</b>', esc(s))


def marked(line, marks):
    """One poem line with its marked words underlined and numbered."""
    spans = []
    for n, words in marks:
        i = line.find(words)
        if i >= 0 and all(i >= b or i + len(words) <= a for a, b, _ in spans):
            spans.append((i, i + len(words), n))
    out, pos = [], 0
    for a, b, n in sorted(spans):
        out.append(esc(line[pos:a]))
        out.append(f'<span class="mk">{esc(line[a:b])}</span><span class="dot">{n}</span>')
        pos = b
    out.append(esc(line[pos:]))
    return ''.join(out)


def poem_block(lines, a=None, b=None, marks=None):
    """Lines a to b of a poem, by verse-line number (stanza breaks don't count), marks drawn in."""
    V = verse(lines)
    if not V:
        return ''
    a, b = a or 1, b or len(V)
    rows, n = [], a - 1
    for i in range(V[a - 1], V[b - 1] + 1):
        t = lines[i]
        if not t.strip():
            rows.append('<div class="ln gap"></div>')
            continue
        n += 1
        here = [(m['n'], m['words']) for m in (marks or []) if m['line'] == n]
        rows.append(f'<div class="ln"><span class="n">{n}</span><span>{marked(t, here) if here else esc(t)}</span></div>')
    return '<div class="poem">' + '\n'.join(rows) + '</div>'


def day_label(d):
    return f'{d:%A} {d:%b} {d.day}'


def week_label(first, last):
    if first.month == last.month:
        return f'{first:%b} {first.day} to {last.day}, {last.year}'
    return f'{first:%b} {first.day} to {last:%b} {last.day}, {last.year}'


def tracks(day):
    """[[urls for the poem once], [the lesson], [the poem again]] for one morning, or None."""
    f = day['files']
    names = ['poem-first.mp3', 'poem-preface.mp3', 'poem-again.mp3']
    if not all(f.get(n) for n in names):
        return None
    return [[b + n for b in day['bases']] for n in names]


def shell(title, desc, crumbs, left, body, body2, sheet_label, sheet):
    """The page around one thing: top bar, section list, reading column, phone bar."""
    dock = (f'<div class="dock"><div class="sheet" id="sheet" hidden>{sheet}</div>'
            f'<button type="button" data-sheet aria-expanded="false" aria-controls="sheet">{sheet_label}</button></div>')
    return f"""<!doctype html>
<html lang="en" data-v="2">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<script>try {{ var t = localStorage.getItem('pw-theme'); if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t); if (localStorage.getItem('pw-take') === '1') document.documentElement.setAttribute('data-v', '1'); }} catch (e) {{}}</script>
<style>{CSS}</style>
</head>
<body>
<header class="top">
  <a class="brand" href="/">Poetry Workshop</a>
  <nav class="crumbs" aria-label="Where this page sits">{crumbs}</nav>
  <button type="button" class="btn theme-btn" aria-label="Switch between light and dark">Theme: light</button>
</header>
<div class="frame v1">
  <aside class="rail" aria-label="On this page">{left}</aside>
  <main class="main"><div class="col">
{body}
  </div></main>
  <aside></aside>
</div>
<div class="b-frame v2">
<aside class="rail" aria-label="On this page">{left}</aside>
<main class="b">
{body2}
</main>
</div>
<div class="flip" role="group" aria-label="Which take on the design"><button type="button" data-take="1" aria-label="Take 1">1</button><button type="button" data-take="2" aria-label="Take 2">2</button></div>
<p class="foot">Built every Sunday from the lessons in the <a href="{BRIEF_URL}">daily brief</a>. The poems quoted from others are in the public domain. <a href="{SESSION_URL}">Claude session</a></p>
{dock}
<script>{JS}</script>
</body>
</html>
"""


def render(data, days_by_date, anthology, editions, end):
    """{file name under weeks/: page} for one week: the cover, then a page per lesson."""
    poems = {p['id']: p for p in anthology}
    parts = data['parts']
    first = datetime.date.fromisoformat(parts[0]['morning'])
    last = datetime.date.fromisoformat(parts[-1]['morning'])
    n = len(parts)
    week_name = week_label(first, last)
    cover_url = f'/weeks/{end}.html'
    url = lambda i: f'/weeks/{end}-{i + 1}.html'

    def lesson_list(here=None):
        return '<ol class="secnav">' + ''.join(
            f'<li><a href="{url(i)}"{" aria-current=page" if i == here else ""}><span class="n">{i + 1:02d}</span>{esc(p["technique"])}</a></li>'
            for i, p in enumerate(parts)) + '</ol>'

    past = '<ol class="secnav">' + ''.join(
        f'<li><a href="/weeks/{e}.html"{" aria-current=page" if e == end else ""}>{esc(lbl)}</a></li>' for e, lbl in editions) + '</ol>'

    # the cover
    rows = ''.join(
        f'<a href="{url(i)}"><span class="n">{i + 1:02d}</span><span><strong>{esc(p["technique"])}</strong>'
        f'<small>{esc(day_label(datetime.date.fromisoformat(p["morning"])))}</small></span></a>'
        for i, p in enumerate(parts))
    body = f"""<h1>Poetry Workshop</h1>
<p class="aside">{esc(week_name)}</p>
<div class="hr"></div>
<div class="status"><div class="row"><span class="lab">This week</span><p>{prose(data.get('week_prompt'))}</p></div></div>
<p class="intro">{prose(data.get('intro'))}</p>
<nav class="list" aria-label="The lessons">{rows}</nav>"""
    def teaser(p):
        src = days_by_date.get(datetime.date.fromisoformat(p['morning']))
        ls = (src or {}).get('poem', '').split('\n')
        V = verse(ls)
        k = p['marks'][0]['line'] if p['marks'] else p['excerpt'][0]
        return ls[V[k - 1]].strip() if V and k and k <= len(V) else ''
    rows2 = ''.join(f'<a href="{url(i)}"><span class="n">{i + 1:02d}</span><strong>{esc(p["technique"])}<small>{prose(p["definition"])}</small></strong><em>{esc(teaser(p))}</em></a>' for i, p in enumerate(parts))
    weeks2 = ''.join(f'<a href="/weeks/{e}.html"{" aria-current=page" if e == end else ""}>{esc(lbl)}</a>' for e, lbl in editions)
    body2 = f"""<header class="b-head"><h1>Poetry Workshop</h1><div><p class="b-def">{prose(data.get('intro'))}</p></div></header>
<div class="b-two"><nav class="b-toc" aria-label="The lessons">{rows2}</nav>
<div><section class="b-sec"><h2>Write this week</h2><div><p>{prose(data.get('week_prompt'))}</p></div></section>
<section class="b-sec"><h2>To keep</h2><div>{''.join(f'<p>{esc(p["keep"])}</p>' for p in parts)}</div></section></div></div>
<section class="b-sec b-past"><h2>Past weeks</h2><div class="b-weeks">{weeks2}</div></section>"""
    pages = {f'{end}.html': shell('Poetry Workshop', f"Ben's weekly poetry workshop, {week_name}",
                                  f'<span>{esc(week_name)}</span>', f'<h2 class="railhead">Past weeks</h2>{past}', body, body2,
                                  'Past weeks', f'<h2 class="railhead">Past weeks</h2>{past}')}

    for i, p in enumerate(parts):
        day = datetime.date.fromisoformat(p['morning'])
        src = days_by_date.get(day)
        lines = (src or {}).get('poem', '').split('\n')
        a, b = p['excerpt']
        marks = [dict(m, n=k + 1) for k, m in enumerate(p['marks'])]
        legend = ''.join(f'<li><span class="dot">{m["n"]}</span><span>{prose(m["note"])}</span></li>' for m in marks)
        tr = tracks(src) if src else None
        play = (f'<button type="button" class="btn primary play" data-label="Hear it: poem, lesson, poem" data-tracks="{esc(json.dumps(tr))}">'
                f'{PLAY_SVG}<span>Hear it: poem, lesson, poem</span></button>') if tr else ''
        exs = []
        for e in p['examples']:
            q = poems.get(e['poem'])
            if not q:
                continue
            exs.append(f'<div class="ex"><div class="cap"><b>{esc(q["poet"])}, {q["year"]}</b><i>{esc(q["title"])}</i></div>'
                       f'{poem_block(q["lines"], e["lines"][0], e["lines"][1])}'
                       f'<p class="note">{prose(e["note"])}</p></div>')
        if p['fresh']['lines']:
            exs.append('<div class="ex"><div class="cap"><b>Written for this lesson</b></div>'
                       + '<div class="poem">' + ''.join(f'<div class="ln"><span class="n"></span><span>{esc(t)}</span></div>' if t.strip() else '<div class="ln gap"></div>' for t in p['fresh']['lines']) + '</div>'
                       + f'<p class="note">{prose(p["fresh"]["note"])}</p></div>')
        steps = ''.join(f'<div class="num"><span class="n">{k + 1:02d}</span><div><h3>{esc(x["head"])}</h3><p>{prose(x["detail"])}</p></div></div>'
                        for k, x in enumerate(p['steps']))
        checks = ''.join(f'<li>{prose(c)}</li>' for c in p['checklist'])

        secs = [('lines', "The morning's lines"), ('deeper', 'Go deeper'), ('examples', 'Further examples'), ('use', 'How to use it'), ('check', 'Check your draft')]
        filled = {'lines': bool(lines and lines != ['']), 'deeper': bool(p['deeper']), 'examples': bool(exs), 'use': bool(steps), 'check': bool(checks)}
        secs = [x for x in secs if filled[x[0]]]
        nav = '<ol class="secnav">' + ''.join(f'<li><a href="#{k}" data-nav="{k}"><span class="n">{j:02d}</span>{esc(t)}</a></li>' for j, (k, t) in enumerate(secs, 1)) + '</ol>'
        side = f'<h2 class="railhead">On this page</h2>{nav}<h2 class="railhead">This week</h2>{lesson_list(i)}'

        def fold(key, title, inner, count=''):
            if not filled[key]:
                return ''
            c = f'<span class="count">{count}</span>' if count else ''
            return f'<details class="fold" id="{key}" data-sec><summary><h2>{esc(title)}</h2>{c}<span class="pm"></span></summary><div class="body">{inner}</div></details>'

        lead = f"""<details class="lead sec" id="lines" data-sec open><summary><h2>The morning's lines</h2><span class="pm"></span></summary><div class="body">
{poem_block(lines, a, b, marks)}
<ol class="legend">{legend}</ol>
<div class="playrow">{play}<button type="button" class="btn whole-toggle" aria-expanded="false"><span>Show the whole poem</span></button></div>
<div class="whole">{poem_block(lines)}</div>
</div></details>""" if filled['lines'] else '<div class="hr"></div>'
        prev = f'<a href="{url(i - 1)}" rel="prev">&larr; {esc(parts[i - 1]["technique"])}</a>' if i else f'<a href="{cover_url}">&larr; The week</a>'
        nxt = f'<a href="{url(i + 1)}" rel="next">{esc(parts[i + 1]["technique"])} &rarr;</a>' if i + 1 < n else f'<a href="{cover_url}">The week &rarr;</a>'
        body = f"""<nav class="pn" aria-label="Previous and next lesson">{prev}{nxt}</nav>
<h1>{esc(p['technique'])}</h1>
<p class="aside">{esc(day_label(day))}</p>
<div class="hr"></div>
<div class="status">
<div class="row"><span class="lab">The tool</span><p>{prose(p['definition'])}</p></div>
<div class="row"><span class="lab">Try it, 15 min</span><p>{prose(p['exercise'])}</p></div>
</div>
{lead}
{fold('deeper', 'Go deeper', ''.join(f'<p>{prose(t)}</p>' for t in p['deeper']))}
{fold('examples', 'Further examples', ''.join(exs), f'{len(exs)} poem' + ('' if len(exs) == 1 else 's'))}
{fold('use', 'How to use it', steps, f'{len(p["steps"])} steps')}
{fold('check', 'Check your draft', f'<ul class="checks">{checks}</ul>')}
<p class="keep">{esc(p['keep'])}</p>"""
        # take 2: the whole poem with the lesson's lines in ink, the rest lighter, each note beside its line
        V, rows2, k = verse(lines), [], 0
        for t in (lines[V[0]:V[-1] + 1] if V else []):
            if not t.strip():
                rows2.append('<div class="b-ln gap"></div>')
                continue
            k += 1
            on = [m for m in marks if m['line'] == k]
            txt = marked(t, [(m['n'], m['words']) for m in on]) if on else esc(t)
            if len(on) == 1:
                txt = re.sub(r'<span class="dot">\d+</span>', '', txt)
            notes = ''.join(f'<span class="b-note">{str(m["n"]) + ". " if len(on) > 1 else ""}{prose(m["note"])}</span>' for m in on)
            rows2.append(f'<div class="b-ln{" in" if (a or 1) <= k <= (b or len(V)) else ""}"><span>{txt}</span>' + (f'<span class="b-notes">{notes}</span>' if notes else '') + '</div>')
        ex2 = []
        for e in p['examples']:
            q = poems.get(e['poem'])
            if q:
                ex2.append((f'{esc(q["poet"])}, <i>{esc(q["title"])}</i>', poem_block(q['lines'], e['lines'][0], e['lines'][1]), e['note']))
        if p['fresh']['lines']:
            ex2.append(('Written for this lesson', '<div class="poem">' + ''.join(f'<div class="ln"><span class="n"></span><span>{esc(t)}</span></div>' if t.strip() else '<div class="ln gap"></div>' for t in p['fresh']['lines']) + '</div>', p['fresh']['note']))
        ex2 = ''.join(f'<details class="b-ex"{" open" if j == 0 else ""}><summary><span>{h}</span><span class="pm"></span></summary><div class="in">{bl}<p class="note">{prose(nt)}</p></div></details>' for j, (h, bl, nt) in enumerate(ex2))

        def sec2(key, title, inner):
            return f'<section class="b-sec" id="b-{key}" data-sec><h2>{esc(title)}</h2><div>{inner}</div></section>' if filled[key] else ''
        strip = ''.join(f'<a href="{url(j)}"{" aria-current=page" if j == i else ""} aria-label="Lesson {j + 1}, {esc(x["technique"])}">{j + 1:02d}</a>' for j, x in enumerate(parts))
        jump = ''.join(f'<a href="#b-{key}">{t}</a>' for key, t in (('deeper', 'Deeper'), ('examples', 'Examples'), ('use', 'Use it'), ('check', 'Check')) if filled[key])
        ends = [(url(i - 1), 'Previous', parts[i - 1]['technique']) if i else (cover_url, 'Back to', 'The week'),
                (url(i + 1), 'Next', parts[i + 1]['technique']) if i + 1 < n else (cover_url, 'Back to', 'The week')]
        body2 = f"""<nav class="b-strip" aria-label="Lessons this week">{strip}</nav>
<header class="b-head"><h1>{esc(p['technique'])}</h1><div><p class="b-def">{prose(p['definition'])}</p>{play}</div></header>
<nav class="b-jump" aria-label="On this page">{jump}</nav>
<div class="b-two">
<div>{f'<div class="b-poem" id="b-lines" data-sec>{"".join(rows2)}</div>' if rows2 else ''}
{sec2('examples', 'Further examples', ex2)}
{sec2('use', 'How to use it', f'<div class="b-steps">{steps}</div>')}</div>
<div><section class="b-sec b-try"><h2>Try it, 15 minutes</h2><div><p>{prose(p['exercise'])}</p></div></section>
{sec2('deeper', 'Go deeper', ''.join(f'<p>{prose(t)}</p>' for t in p['deeper']))}
{sec2('check', 'Check your draft', f'<ul class="checks">{checks}</ul>')}</div>
</div>
<p class="b-keep">{esc(p['keep'])}</p>
<nav class="b-next" aria-label="Previous and next lesson">{''.join(f'<a href="{u}"><span class="lab">{l}</span>{esc(t)}</a>' for u, l, t in ends)}</nav>"""
        crumbs = f'<a class="wk" href="{cover_url}">{esc(week_name)}</a><span class="wk">&rsaquo;</span><span>{i + 1} of {n}</span>'
        pages[f'{end}-{i + 1}.html'] = shell(f"{p['technique']}, Poetry Workshop", p['definition'], crumbs, side, body, body2, 'Lesson contents', side)
    return pages


# ---------------------------------------------------------------- site, deploy, schedule

def load_anthology():
    try:
        with open(ANTHOLOGY, encoding='utf-8') as f:
            return json.load(f).get('poems', [])
    except (OSError, ValueError):
        return []


def saved():
    """[(end date string, data)] for every saved week, newest first."""
    out = []
    if os.path.isdir(DATA):
        for f in sorted(os.listdir(DATA), reverse=True):
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f):
                with open(os.path.join(DATA, f), encoding='utf-8') as fh:
                    out.append((f[:-5], json.load(fh)))
    return out


def render_all():
    anthology = load_anthology()
    weeks = saved()
    os.makedirs(os.path.join(SITE, 'weeks'), exist_ok=True)
    editions = []
    for end, data in weeks:
        a = datetime.date.fromisoformat(data['parts'][0]['morning'])
        b = datetime.date.fromisoformat(data['parts'][-1]['morning'])
        editions.append((end, week_label(a, b)))
    for k, (end, data) in enumerate(weeks):
        days = {d['date']: d for d in week(datetime.date.fromisoformat(end))}
        pages = render(data, days, anthology, editions, end)
        for name, page in pages.items():
            with open(os.path.join(SITE, 'weeks', name), 'w', encoding='utf-8') as f:
                f.write(page)
        if k == 0:
            with open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(pages[end + '.html'])
    return len(weeks)


def deploy():
    r = subprocess.run(['/bin/bash', DEPLOY], capture_output=True, text=True)
    sys.stdout.write(r.stdout[-2000:])
    if r.returncode:
        sys.stderr.write(r.stderr[-2000:])
        raise SystemExit(f'poem_roundup: deploy failed ({r.returncode})')


def build(end, no_deploy=False):
    days = week(end)
    if len(days) < 3:
        raise SystemExit(f'poem_roundup: only {len(days)} mornings found for the week ending {end}')
    anthology = load_anthology()
    last = next((d for e, d in saved() if e < end.isoformat()), None)
    user = build_prompt(days, anthology, last)
    for attempt in (1, 2):
        text, stop, usage = ask(SYSTEM, user)
        try:
            raw = parse(text)
            break
        except ValueError:
            if attempt == 2:
                raise SystemExit(f'poem_roundup: no JSON back (stop={stop})')
            user += '\n\nYour last reply was not one valid JSON object. Reply with the JSON object only.'
    data = check(raw, days, anthology)
    data.update(end=end.isoformat(), model=MODEL, built=datetime.datetime.now().isoformat(timespec='minutes'),
                usage=usage)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, end.isoformat() + '.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    render_all()
    print(f'poem_roundup: week ending {end}, {len(data["parts"])} parts, '
          f'{sum(len(p["examples"]) for p in data["parts"])} anthology examples, usage {usage}')
    if not no_deploy:
        deploy()


def due(today):
    """(end date) if a week is due: the Sunday-to-Saturday week before today, once nothing saved overlaps it."""
    back = (today.weekday() - 5) % 7 or 7          # the last Saturday before today
    end = today - datetime.timedelta(days=back)
    weeks = saved()
    if weeks and datetime.date.fromisoformat(weeks[0][0]) > end - datetime.timedelta(days=7):
        return None
    return end


def if_due():
    today = datetime.date.today()
    end = due(today)
    if not end:
        return
    st = ''
    try:
        with open(STATE) as f:
            st = f.read().split()
    except OSError:
        st = []
    n = int(st[2]) if len(st) >= 3 and st[0] == today.isoformat() and st[1] == 'fail' else 0
    if n >= 3:
        return
    try:
        os.mkdir(LOCK)
    except FileExistsError:
        if datetime.datetime.now().timestamp() - os.path.getmtime(LOCK) < 3600:
            return
    try:
        print(f'===== {datetime.datetime.now():%F %T} poem_roundup: week ending {end} =====', flush=True)
        build(end)
        with open(STATE, 'w') as f:
            f.write(f'{today} done {end}\n')
    except BaseException as e:  # noqa: BLE001  (record the failure, retry on a later tick)
        with open(STATE, 'w') as f:
            f.write(f'{today} fail {n + 1}\n')
        print(f'poem_roundup: failed ({e})', flush=True)
    finally:
        os.rmdir(LOCK)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--end')
    ap.add_argument('--if-due', action='store_true')
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--collect', action='store_true')
    ap.add_argument('--no-deploy', action='store_true')
    a = ap.parse_args()
    if a.if_due:
        return if_due()
    if a.render:
        print(f'poem_roundup: rendered {render_all()} weeks')
        if not a.no_deploy:
            deploy()
        return
    end = datetime.date.fromisoformat(a.end) if a.end else datetime.date.today()
    if a.collect:
        for d in week(end):
            print(d['date'], key_of(d['technique']), '|', d['poem'].split('\n')[0][:50], '|', d['lesson'][:90])
        return
    build(end, a.no_deploy)


def key_of(technique):
    t = technique.strip().lower()
    for i, full in enumerate(TECHNIQUES):
        if t == full.lower():
            return KEYS[i]
    return ''


if __name__ == '__main__':
    main()
