#!/usr/bin/env python3
"""day_page.py: yesterday, pressed (days.benmartel.com, 2026-12-27).

Ben, about the one-off page made for one afternoon: "This was useful in reflection. Let's include an
experience like this every day as part of the daily brief. But with the audio option should only be on
demand and the free one". Each morning, once the brief is done, this gathers what he asked for the day
before (his own words from the session transcripts, plus the day's log), has the Claude subscription
write it up, draws it as a pressed plant with one leaf per ask, and puts it behind his sign-in.

  day_page.py --if-due            what the guard runs: any of the last 3 finished days without a page
  day_page.py 2026-12-26 [--again]  write and deploy that day (--again rewrites one that exists)
  day_page.py --render            rebuild every page from the saved data, no writing, then deploy

The deploy has the free voice on the Mac make each reading ahead (Ben, Dec 27: "Make the free version
ahead"); it plays only when he taps Listen. Never the paid voice (/var/www/readaloud/lib/say.php, the same one The Reading uses).
A day runs 4 am to 4 am, so late nights stay with their own day.
THE REPO IS PUBLIC: everything with his words stays in days/private/ (gitignored) and on the droplet.
"""
import collections, datetime as dt, difflib, fcntl, glob, html, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DAYS = os.path.join(REPO, 'days')
PRIV = os.path.join(DAYS, 'private')
DATA = os.path.join(PRIV, 'data')
OUT = os.path.join(PRIV, 'site')
KIT = os.path.join(REPO, 'poetry', 'field-notes')
SPEAK = os.path.expanduser('~/projects/stars/site/speak.js')
STATE = os.path.expanduser('~/.claude/day-page-state.json')
LOCK = os.path.expanduser('~/.claude/day-page.lock')
FIRST = dt.date(2026, 12, 26)
MODEL = 'claude-opus-5-6'
sys.path.insert(0, HERE)
import claude_sub   # noqa: E402

LAT, LON = 42.88, -71.95


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


# ---------- what he asked ----------
MACHINE = re.compile(r'^(Rundown site, refresh|\[Voice memo inbox|This session has sat idle|TEST\b|This is a test from|Tool loaded|<|/|A sync note|Caveat:)')
HANDOFF = re.compile(r'^(Read incoming/|Ben sent a request|Ben replied from a page)|Read incoming/')


def clean(t):
    t = re.sub(r'</?pasted_content[^>]*>', '', t)
    t = re.sub(r'<system-reminder>.*?</system-reminder>', '', t, flags=re.S)
    t = re.sub(r'\n?\[(From \+ New|File Ben attached|Said out loud|Ben\'s reply (on|from))[^\]]*\]', '', t)
    return re.sub(r'\s+', ' ', t).strip()


def asks(day):
    """Everything he typed or said to any session that day, with what that session last answered."""
    a = dt.datetime.combine(day, dt.time(4)).astimezone()
    z = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(4)).astimezone()
    got, seen = [], set()
    for f in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')):
        if os.path.getmtime(f) < a.timestamp():
            continue
        cur, where = None, ''
        with open(f, encoding='utf-8', errors='ignore') as fh:
            for line in fh:
                if '"type":"user"' not in line and '"type":"assistant"' not in line:
                    continue
                try:
                    j = json.loads(line)
                    at = dt.datetime.fromisoformat(j['timestamp'].replace('Z', '+00:00')).astimezone()
                    c = j['message']['content']
                except (ValueError, KeyError, TypeError):
                    continue
                if j.get('isSidechain') or j.get('isMeta') or j.get('isCompactSummary'):
                    continue
                text = c if isinstance(c, str) else '\n'.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
                if j.get('type') == 'assistant':
                    if cur and text.strip():
                        cur['answer'] = text
                    continue
                if (j.get('origin') or {}).get('kind') != 'human' or not text.strip():
                    continue
                cur = None
                if not a <= at < z:
                    continue
                where = os.path.basename(j.get('cwd') or '') or where
                t = clean(text)
                if not t or MACHINE.match(t) or 'not from Ben' in t or 'Not Ben.' in t or (at.isoformat(), t[:80]) in seen:
                    continue
                seen.add((at.isoformat(), t[:80]))
                cur = dict(at=at, text=t[:1500], where=where, answer='', hand=bool(HANDOFF.search(t[:200])),
                           aloud='Said with the record button' in text or 'Said out loud' in text)
                got.append(cur)
    got.sort(key=lambda x: x['at'])
    for i, x in enumerate(got):
        x['id'] = f'a{i + 1}'
        x['answer'] = re.sub(r'\s+', ' ', re.sub(r'```.*?```', ' ', x['answer'], flags=re.S)).strip()[:700]
    return got


def log_of(day):
    p = os.path.expanduser(f'~/.claude/daily-summaries/{day}.md')
    return read(p)[:32000] if os.path.exists(p) else ''


# ---------- the sky that day ----------
def sun(day):
    """Sunrise and sundown in Peterborough, minutes after midnight, within a couple of minutes."""
    n = day.timetuple().tm_yday
    b = 2 * math.pi * (n - 81) / 364
    eot = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    dec = math.radians(-23.44) * math.cos(2 * math.pi * (n + 10) / 365.25)
    la = math.radians(LAT)
    h = math.degrees(math.acos((math.sin(math.radians(-0.833)) - math.sin(la) * math.sin(dec)) / (math.cos(la) * math.cos(dec))))
    off = dt.datetime.combine(day, dt.time(12)).astimezone().utcoffset().total_seconds() / 60
    noon = 720 - 4 * LON - eot + off
    return round(noon - 4 * h), round(noon + 4 * h)


def weather(day):
    try:
        import poem_currents
        d, i = poem_currents.fetch_weather(day.isoformat())
        o = f"High {d['temperature_2m_max'][i]:.0f}, low {d['temperature_2m_min'][i]:.0f} Fahrenheit"
        if d['snowfall_sum'][i]:
            o += f", {d['snowfall_sum'][i]:.1f} inches of snow"
        elif d['precipitation_sum'][i]:
            o += f", {d['precipitation_sum'][i]:.2f} inches of rain"
        return o
    except Exception as e:   # the page does without it
        print('day_page: no weather:', repr(e)[:120])
        return ''


def clock(m, ap=True):
    m = int(m) % 1440
    return f'{(m // 60 - 1) % 12 + 1}:{m % 60:02d}' + ((' am' if m < 720 else ' pm') if ap else '')


# ---------- the writing ----------
RULES = '''Write in plain words, to Ben, as "you". Contractions are fine. Sentences of different lengths. Say true things warmly and never invent anything: no feelings, motives, weather, places or results that the material does not state.
Never use an em dash or en dash. No "not just X, it's Y". No rule of three for rhythm. No flattery, no advice, no lessons drawn at length, no questions to him. No words like journey, tapestry, unlock, seamless, testament. Do not name file names, commands, models, tokens or session names. Say what a thing is for, not how it is built. Spell people's names the way the answers and the log do; what he says out loud is written down by a machine and gets them wrong.
This page is his alone, behind his sign-in. Money, amounts, his health and insurance belong in it like anything else he asked about; say them plainly, without comment or advice. Leave out only passwords, door and sign-in codes, and account, card and ID numbers.'''


def ask_json(prompt, check, tries=3):
    note = ''
    for n in range(tries):
        raw = claude_sub.ask(prompt + note, system='You write exactly what is asked for and output only JSON.', model=MODEL, timeout=600)
        try:
            j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
            bad = check(j)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            j, bad = None, [f'not usable JSON of the shape asked for: {e!r}']
        if not bad:
            return j
        print('day_page: asking again:', '; '.join(bad)[:400], flush=True)
        note = '\n\nYour last answer had these problems. Fix them and send the whole JSON again:\n- ' + '\n- '.join(bad[:12])
    raise RuntimeError('the writer never gave a usable answer: ' + '; '.join(bad)[:300])


words = lambda t: re.findall(r"[a-z0-9']+", t.lower().replace('’', "'"))
DASH = re.compile('[\u2013\u2014]')


def his(q, src):
    """Is the quote really his, allowing for tidied spelling and trimming?"""
    a, b = words(q), words(src)
    if not a:
        return False
    hit = 0
    pool = collections.Counter(b)
    for w in a:
        if pool[w]:
            pool[w] -= 1; hit += 1
        elif len(w) > 3 and difflib.get_close_matches(w, b, 1, .72):
            hit += 1
    return hit / len(a) >= .8


def write_leaves(day, A, log):
    by = {x['id']: x for x in A}
    stuff = '\n\n'.join(f"{x['id']} | {x['at']:%-I:%M %p} | {x['where']}{' | HAND-OFF, for matching results only' if x['hand'] else ''}\nBEN: {x['text']}\nANSWER: {x['answer'] or '(none yet)'}" for x in A)
    prompt = f'''Below is everything Ben asked his Claude sessions for on {day:%A, %B %-d, %Y}, with the last thing each session answered, and the log of that day. He gets a page each morning about the day before: a pressed plant where every leaf is one thing he asked for. Pick the leaves.

Return JSON: {{"title": "...", "leaves": [{{"src": "a12", "q": "...", "out": "...", "state": "open", "ch": 1}}], "chapters": ["name of chapter 1", "name of chapter 2"], "links": [["plain name", "https://..."]]}}

- One leaf per real ask, in time order, at most 60. Leave out hand-offs (use them and the log only to learn how an ask came out), tests, a program's own messages, bare yes or no or "sounds good" taps, and small follow ups to an ask that already has a leaf. Something he decided or finished himself can be a leaf.
- q: his own words, copied, at most 14 words. You may fix spelling and cut to the part that says it, never reword. When his line would make no sense alone, pick the part that does.
- out: how it came out by the end of the day, in one plain sentence of at most 16 words, from the answers, hand-offs and log only. When it was still being worked on or waits on him, say so.
- state: open = finished or answered, bud = still being made or waiting, fell = he dropped it or said no.
- chapters: 2 to 7, by subject or by time, whichever tells the day best, fewer on a small day. Names of one to four words, concrete, drawn from the day. ch is the chapter's number, from 1. Every chapter needs at least one leaf. Chapters go in the order they are told.
- title: 2 to 5 words for the whole day, concrete, like a label in a plant press book. Not "A day", no date in it.
- links: up to 7 pages this work lives at, only addresses that appear below, each a page he would open.

{RULES}

THE ASKS

{stuff}

THE LOG OF THE DAY

{log}'''
    hay = stuff + log

    def check(j):
        bad, used = [], set()
        n = len(j['chapters'])
        if not 1 <= n <= 7 or not all(isinstance(c, str) and c for c in j['chapters']):
            bad.append('chapters must be 2 to 7 names')
        if not j['leaves']:
            bad.append('no leaves')
        for x in j['leaves']:
            s = by.get(x['src'])
            if not s or s['hand'] or x['src'] in used:
                bad.append(f"{x['src']} is not an ask you can use, or is used twice"); continue
            used.add(x['src'])
            if not his(x['q'], s['text']):
                bad.append(f"{x['src']}: \"{x['q']}\" is not in his words")
            if x['state'] not in ('open', 'bud', 'fell') or not isinstance(x['ch'], int) or not 1 <= x['ch'] <= n:
                bad.append(f"{x['src']}: bad state or chapter")
            if DASH.search(x['q'] + x['out']):
                bad.append(f"{x['src']}: has a long dash in it")
        for c in range(1, n + 1):
            if not any(x.get('ch') == c for x in j['leaves']):
                bad.append(f'chapter {c} has no leaf')
        return bad
    j = ask_json(prompt, check)
    j['links'] = [l for l in j.get('links') or [] if isinstance(l, list) and len(l) == 2 and re.fullmatch(r'https://[\w.-]+(/[\w./-]*)?', str(l[1])) and re.search(re.escape(l[1].split('//')[1].rstrip('/')) + r'(?![\w-])', hay)][:7]
    L = []
    for x in sorted(j['leaves'], key=lambda x: by[x['src']]['at']):
        at = by[x['src']]['at']
        m = at.hour * 60 + at.minute + (1440 if at.date() > day else 0)
        L.append(dict(m=m, ch=x['ch'], state=x['state'], q=x['q'].strip(' "“”'), out=x['out'].strip(), aloud=by[x['src']]['aloud']))
    return dict(title=j['title'].strip().rstrip('.'), chapters=j['chapters'], leaves=L, links=j['links'])


def facts(d, day):
    L = d['leaves']
    n = collections.Counter(x['state'] for x in L)
    up, down = sun(day)
    dark = sum(x['m'] >= down for x in L)
    o = [f'{day:%A}, {day:%B} {day.day}', f'{len(L)} leaves (things he asked for)', f"{n['open']} opened (finished or answered)", f"{n['bud']} still in bud (being made or waiting)",
         f"{n['fell']} fell (dropped)", f"{sum(x['aloud'] for x in L)} said out loud, the rest typed", f"first at {clock(L[0]['m'])}, last at {clock(L[-1]['m'])}",
         f'sunrise {clock(up)}, sundown {clock(down)}, {dark} asked after sundown']
    w = weather(day)
    return o + ([w + ' in Peterborough, New Hampshire'] if w else [])


def recent(day, n=10):
    out = []
    for f in sorted(glob.glob(os.path.join(DATA, '*.json')), reverse=True):
        if os.path.basename(f)[:10] < day.isoformat() and len(out) < n:
            j = json.loads(read(f))
            out.append(f"{j['title']} | opens: {j['say'][0]['paras'][0][:160]} | ends: {j['say'][-1]['paras'][-1][-160:]} | kept: {' / '.join(s['keep'] for s in j['say'])}")
    return out


def write_words(d, day):
    F = facts(d, day)
    leaves = '\n'.join(f"{clock(x['m'])} | chapter {x['ch']} | {dict(open='opened', bud='in bud', fell='dropped')[x['state']]}{' | said out loud' if x['aloud'] else ''} | \"{x['q']}\" | {x['out']}" for x in d['leaves'])
    old = recent(day)
    ex = os.path.join(PRIV, 'example.txt')
    n = len(d['chapters'])
    size = min(520, 130 + 14 * len(d['leaves']))
    shape = f'''Return JSON: {{"say": [{{"paras": ["...", "..."], "keep": "..."}}], "found": "...", "habit": "...", "still": "..."}}
- say has exactly {n + 1} entries: first the opening (the whole plant: when it was found, the counts), then one for each chapter in order. Each has 2 to 4 short paragraphs of 1 to 4 sentences, plain text, no quote marks around his words. About {size} words in all. The last one closes the day in a line or two.
- keep: one line of at most 12 words worth keeping from that chapter, said plainly, not a proverb about life in general.
- found, habit, still: the notes on the specimen label. found: where and when, one or two short sentences. habit: how this day grew (its pace, its busy hours). still: what waits on him, from the leaves in bud; if nothing does, say so.'''
    prompt = f'''Write the narration for a page Ben reads, or has read to him, the morning after. The page shows yesterday as a pressed plant: the stem is the time, every leaf is one thing he asked his Claude sessions for. The narrator is looking at the specimen with him. It should help him see what the day was, what he was really after, and what is still open. Notice things that are true across several leaves.

THE COUNTS (the only numbers you may use besides times and what is in the leaves)
{chr(10).join('- ' + x for x in F)}

THE TITLE: {d['title']}
THE CHAPTERS: {'; '.join(f'{i + 1}. {c}' for i, c in enumerate(d['chapters']))}

THE LEAVES
{leaves}

{shape}

{RULES}
Write numbers as words where they are spoken. It will be read aloud. Say times the easy way (almost noon, a little after five, half past eight), never an odd minute count like eight to noon. The stem lies flat on a wide screen and stands up on a phone, so say first and last, early and late, never lowest, highest, left or right.

{'THE FIRST ONE, WHICH HE LIKED. Match how it sounds, not what it says, and reuse none of its lines or images:' + chr(10) + read(ex) if os.path.exists(ex) else ''}

{'EARLIER DAYS. He hears these every day and hates repeats: do not open, close or turn a phrase the way these did:' + chr(10) + chr(10).join('- ' + x for x in old) if old else ''}'''

    def check(j):
        bad = []
        if len(j['say']) != n + 1:
            bad.append(f'say must have exactly {n + 1} entries')
        for i, s in enumerate(j['say']):
            if not s['paras'] or not all(isinstance(p, str) and p.strip() for p in s['paras']) or not s['keep'].strip():
                bad.append(f'entry {i} is missing its paragraphs or keep line')
        t = json.dumps(j, ensure_ascii=False)
        if DASH.search(t):
            bad.append('there is an em dash or en dash')
        if '$' in json.dumps(j['say']):
            bad.append('say is read aloud: write amounts as words, forty dollars, not with a dollar sign')
        for k in ('found', 'habit', 'still'):
            if not isinstance(j[k], str) or not j[k].strip():
                bad.append(k + ' is missing')
        return bad
    j = ask_json(prompt, check)
    return ask_json(f'''Check this narration against the facts, line by line, and return it corrected in the same JSON shape. Change any sentence that says something the facts and leaves do not support: a wrong count, a wrong time or order, a result that was not reached, a feeling or motive nobody stated, something still in bud told as finished, a "first" or "last" that is not so. Fix it by saying what is true, in the same voice. Also fix any sentence that breaks the rules. Leave every good sentence exactly as it is.

THE COUNTS
{chr(10).join('- ' + x for x in F)}

THE CHAPTERS: {'; '.join(f'{i + 1}. {c}' for i, c in enumerate(d['chapters']))}

THE LEAVES
{leaves}

RULES
{RULES}

THE NARRATION
{json.dumps(j, ensure_ascii=False)}''', check)


def write(day):
    A = asks(day)
    real = [x for x in A if not x['hand']]
    print(f'day_page: {day}: {len(real)} messages from him', flush=True)
    if not real:
        return False
    d = write_leaves(day, A, log_of(day))
    d.update(write_words(d, day))
    d['day'] = day.isoformat()
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, f'{day}.json')
    with open(p + '.part', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + '.part', p)
    print(f"day_page: {day}: \"{d['title']}\", {len(d['leaves'])} leaves, {len(d['chapters'])} chapters", flush=True)
    return True


# ---------- the page ----------
e = lambda t: html.escape(t, quote=True)
ABBR = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|a\.m|p\.m|vs|etc)\.$")


def sentences(p):
    out = []
    for s in re.split(r'(?<=[.?!])["”’\')]*\s+', re.sub(r'\s+', ' ', p).strip()):
        if out and ABBR.search(out[-1]):
            out[-1] += ' ' + s
        elif s:
            out.append(s)
    return out


def scale(L, up, down):
    """Where each minute sits on the stem, 0 to 1: half true time, half room for busy stretches."""
    a, z = L[0]['m'] - 20, L[-1]['m'] + 20
    if z - a < 120:
        a, z = a - 40, z + 40
    pts = [(a, 0.)]
    for i, x in enumerate(L):
        u = .45 * (x['m'] - a) / (z - a) + .55 * (i + 1) / (len(L) + 1)
        if x['m'] > pts[-1][0]:
            pts.append((x['m'], u))
        else:
            pts[-1] = (x['m'], u)
    pts.append((z, 1.))

    def at(m):
        if m <= a:
            return 0.
        for (m0, u0), (m1, u1) in zip(pts, pts[1:]):
            if m <= m1:
                return u0 + (u1 - u0) * (m - m0) / (m1 - m0)
        return 1.
    pos = [round(.45 * (x['m'] - a) / (z - a) + .55 * (i + 1) / (len(L) + 1), 4) for i, x in enumerate(L)]
    ticks, last = [], -1.
    for h in range(a // 60 + 1, z // 60 + 1):
        u = at(h * 60)
        if u - last >= .055 and .01 < u < .985:
            ticks.append([round(u, 4), f'{(h % 24 - 1) % 12 + 1} {"AM" if h % 24 < 12 else "PM"}']); last = u
    night = [[0 if s <= a else round(at(s), 4), round(at(t), 4), lab] for s, t, lab in ((-600, up, ''), (down, 1440 + up, 'SUNDOWN')) if s < z and t > a]
    return pos, ticks, night


def page(d):
    day = dt.date.fromisoformat(d['day'])
    L, C = d['leaves'], d['chapters']
    up, down = sun(day)
    pos, ticks, night = scale(L, up, down)
    N = collections.Counter(x['state'] for x in L)
    q = lambda x: '&ldquo;' + e(x['q']) + '&rdquo;'
    cl = lambda x: clock(x['m'], False)

    def say(c):
        o = ''.join('<p>' + ' '.join(f'<span data-c="{c}">{e(s)}</span>' for s in sentences(p)) + '</p>' for p in d['say'][c]['paras'])
        return o
    poem = lambda I: '<div class="b-poem">' + ''.join(f'<div class="b-ln in {x["state"]}" data-k="{i}"><span class="n">{cl(x)}</span><span class="t">{q(x)}</span><span class="b-notes"><span class="b-note">{e(x["out"])}</span></span></div>' for i, x in I) + '</div>'
    steps = lambda I: '<div class="b-steps">' + ''.join(f'<div class="num {x["state"]}" data-k="{i}"><span class="n"></span><div><span class="lab">{cl(x)}</span><h3>{q(x)}</h3><p>{e(x["out"])}</p></div></div>' for i, x in I) + '</div>'
    ink = dict(open='var(--moss)', bud='var(--ochre)', fell='var(--rust)')

    def finds(I):
        return '<div class="a-finds">' + ''.join(f'<div data-k="{i}"><svg viewBox="0 0 40 40" aria-hidden="true"><g transform="rotate({(i * 47) % 360} 20 20)" fill="none" stroke="{ink[x["state"]]}"><path fill="{ink[x["state"]]}" fill-opacity=".2" d="M4 20C12 {8 - i % 4} 28 {9 + i % 3} 37 20C28 {31 - i % 3} 12 {32 + i % 4} 4 20Z"/><path d="M0 20L33 20M14 20l6-6M14 20l6 6M23 20l5-4M23 20l5 4" stroke-width=".8"/></g></svg><span class="lab">{cl(x)}</span><i>{q(x)}</i><p>{e(x["out"])}</p></div>' for i, x in I) + '</div>'
    sec = []
    for c, name in enumerate(C, 1):
        I = [(i, x) for i, x in enumerate(L) if x['ch'] == c]
        kind = steps if len(I) > 7 else (poem, finds)[(c + day.toordinal()) % 2] if len(I) > 2 else poem
        lead = say(c) if kind is steps or len(d['say'][c]['paras'][0]) < 120 else say(c).replace('<p>', '<p class="b-open">', 1)
        keep = f'<p class="b-keep"><span>To keep</span><q>{e(d["say"][c]["keep"])}</q></p>' if c % 2 or c == len(C) else ''
        sec.append(f'<section class="b-sec a-ch" id="b-{c}" data-sec><h2><span class="n">{c:02d}</span>{e(name)}</h2><div class="b-prose a-say" data-c="{c}">{lead}</div>{kind(I)}{keep}</section>')
    names = ['The specimen'] + C
    nav = ''.join(f'<li><a href="#{c}" data-nav="{c}"><span class="n">{c:02d}</span>{e(x)}</a></li>' for c, x in enumerate(names))
    H = collections.Counter(x['m'] // 60 for x in L)
    lo, hi, mx = min(H), max(H), max(H.values())
    many = hi - lo > 9
    hours = '<div class="a-hours">' + ''.join(
        f'<div class="{"dk" if h * 60 + 30 >= down or h * 60 + 30 < up else ""}"><span class="lab">{H[h] or ""}</span><b style="height:{H[h] / mx * 72:.0f}%"></b><span class="lab">{(h % 24 - 1) % 12 + 1 if not many or (h - lo) % 3 == 0 else "&nbsp;"}</span></div>' for h in range(lo, hi + 1)) + '</div>'
    chars = sum(len(p) for s in d['say'] for p in s['paras'])
    mins = max(1, round(chars / 14.5 / 60))
    tags = [f'{len(L)} ask{"s" * (len(L) != 1)}'] + [f'{k} {t}' for k, t in ((sum(x['aloud'] for x in L), 'said out loud'), (N['open'], 'opened'), (N['bud'], 'in bud'), (N['fell'], 'dropped')) if k]
    long = f'{day:%A, %B} {day.day}'
    blob = json.dumps(dict(day=d['day'], title=d['title'], when=long, names=names, sundown=down,
                           asks=[[clock(x['m']), x['ch'], x['state'], x['q'], x['out'], pos[i]] for i, x in enumerate(L)], ticks=ticks, night=night), ensure_ascii=False).replace('</', '<\\/')
    P = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16l13-8z"/></svg>'
    links = ''.join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in d['links'])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex">
<title>{e(d["title"])}</title><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="icon" type="image/png" href="/icon-512.png"><meta name="apple-mobile-web-app-title" content="Days"><meta name="apple-mobile-web-app-capable" content="yes">
<script>try {{ var t = localStorage.getItem('pw-theme'); if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t); }} catch (e) {{}}</script>
<style>{read(KIT, "field-notes.css")}</style><style>{read(DAYS, "page.css")}</style></head><body>
<header class="top"><a class="brand" href="/">Days</a><div class="crumbs"><span>{day:%a %b} {day.day}, {day.year}</span></div><button type="button" class="btn theme-btn" aria-label="Switch between light and dark">Theme: light</button></header>
<div class="b-frame"><aside class="rail" aria-label="On this page"><h2 class="railhead">{day:%A}</h2><ol class="secnav">{nav}</ol></aside>
<main class="b">
<header class="b-head"><h1>{e(d["title"])}</h1><p class="b-date">{long}, from {clock(L[0]["m"])} to {clock(L[-1]["m"])}</p><div class="b-tags">{"".join(f"<span>{t}</span>" for t in tags)}</div></header>
<figure class="a-sheet"><div id="stem"></div><figcaption class="a-card" aria-live="polite"><span class="lab">Plate {(day - FIRST).days + 1}</span><p style="margin:.3rem 0 .7rem">Every leaf is something you asked for. The stem is the day, with more room where it was busy. Touch a leaf to read it.</p><div class="a-key lab"><span style="--c:var(--moss)">Opened</span><span style="--c:var(--ochre)">In bud</span><span style="--c:var(--rust)">Dropped</span></div></figcaption></figure>
<div class="b-two"><div>
<section class="b-sec" id="b-0" data-sec style="order:1"><h2><span class="n">00</span>The specimen</h2><div class="b-prose a-say" data-c="0">{say(0)}</div><div class="a-hear"><button type="button" class="btn primary" id="play2">{P}<span>Hear it, about {mins} minute{"s" * (mins != 1)}</span></button><label class="lab">Voice <select id="voice"></select></label></div></section>
{"".join(sec)}
</div><div>
<div class="b-side" style="order:2"><div class="status"><div class="row"><span class="lab">Found</span><p>{e(d["found"])}</p></div><div class="row"><span class="lab">Habit</span><p>{e(d["habit"])}</p></div><div class="row"><span class="lab">Still to open</span><p>{e(d["still"])}</p></div></div></div>
<section class="b-sec a-end"><h2>Leaves by the hour</h2>{hours}<p class="note">Dark bars are hours without the sun. Sundown was at {clock(down)}.</p></section>
{f'<section class="b-sec a-end a-links"><h2>Where they grow</h2>{links}</section>' if links else ''}
<!--EARLIER-->
<section class="b-sec a-end"><p class="b-aside">Your words, with the spelling tidied and some of them trimmed. Small follow ups are left out.</p></section>
</div></div></main></div>
<div class="a-bar" role="region" aria-label="Narrator"><button type="button" class="btn primary" id="play">{P}<span>Listen</span></button><button type="button" class="btn" id="back" aria-label="Back 15 seconds">-15</button><div class="a-mid"><div class="lab"><span id="now"></span><span id="left"></span></div><input type="range" id="seek" min="0" step="0.1" value="0" aria-label="Place in the narration"></div><button type="button" class="btn" id="fwd" aria-label="Ahead 15 seconds">+15</button><button type="button" class="btn" id="rate" data-r="1" aria-label="Speed">1x</button></div>
<audio id="au" preload="none"></audio>
<script type="application/json" id="d">{blob}</script>
<script>{read(KIT, "field-notes.js")}</script><script>{read(SPEAK)}</script><script>{read(DAYS, "page.js")}</script></body></html>'''


def render():
    """Every saved day to a page, plus the words the voice is allowed to say (say.php checks them)."""
    os.makedirs(OUT, exist_ok=True)
    lines, index, whole = {}, [], {}
    for f in sorted(glob.glob(os.path.join(DATA, '*.json'))):
        d = json.loads(read(f))
        with open(os.path.join(OUT, d['day'] + '.html'), 'w', encoding='utf-8') as o:
            o.write(page(d))
        index.append(dict(day=d['day'], title=d['title'], n=len(d['leaves'])))
        whole[d['day']] = [sentences(p) for s in d['say'] for p in s['paras']]   # the same lists the player asks for (V.all)
        for s in d['say']:
            for p in s['paras']:
                lines.update(dict.fromkeys(sentences(p)))
    for name, v in (('index.json', index), ('lines-days.json', list(lines)), ('whole-days.json', whole)):
        with open(os.path.join(OUT, name), 'w', encoding='utf-8') as o:
            json.dump(v, o, ensure_ascii=False)
    print(f'day_page: {len(index)} pages, {len(lines)} sentences', flush=True)


def deploy():
    r = subprocess.run(['/bin/bash', os.path.join(DAYS, 'deploy.sh')], capture_output=True, text=True, timeout=300)
    print(r.stdout[-1500:], flush=True)
    if r.returncode:
        raise RuntimeError('deploy failed: ' + (r.stderr or r.stdout)[-400:])


def due():
    """The guard's run: finished days of the last three with no page, three tries a day each."""
    now = dt.datetime.now()
    today = (now - dt.timedelta(hours=4)).date()
    try:
        st = json.loads(read(STATE))
    except (OSError, ValueError):
        st = {}
    todo = [today - dt.timedelta(days=n) for n in (3, 2, 1)]
    for day in todo:
        k = day.isoformat()
        s = st.get(k, {})
        if day < FIRST or s.get('done'):
            continue
        n = s.get('n', 0) if s.get('on') == today.isoformat() else 0
        if n >= 3:
            continue
        st = {a: b for a, b in st.items() if a >= (today - dt.timedelta(days=10)).isoformat()}
        st[k] = dict(on=today.isoformat(), n=n + 1)
        save(st)
        print(f'===== {now:%F %T} day_page: {k}, try {n + 1} =====', flush=True)
        if not os.path.exists(os.path.join(DATA, k + '.json')) and not write(day):
            print('day_page: nothing asked that day, no page')
        else:
            render(); deploy()
        st[k]['done'] = True
        save(st)


def save(st):
    with open(STATE, 'w') as f:
        json.dump(st, f)


def main():
    os.environ['PATH'] = '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:' + os.environ.get('PATH', '')
    lock = open(LOCK, 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    arg = sys.argv[1] if len(sys.argv) > 1 else ''
    if arg == '--if-due':
        due()
    elif arg == '--render':
        render()
        if '--no-deploy' not in sys.argv:
            deploy()
    elif re.fullmatch(r'\d{4}-\d\d-\d\d', arg):
        if '--again' not in sys.argv and os.path.exists(os.path.join(DATA, arg + '.json')):
            sys.exit('That day has a page. Add --again to write it over.')
        if write(dt.date.fromisoformat(arg)):
            render()
            if '--no-deploy' not in sys.argv:
                deploy()
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
