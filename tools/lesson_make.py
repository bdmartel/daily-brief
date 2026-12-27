#!/usr/bin/env python3
"""lesson_make.py: record a poetry lesson when Ben asks for it (2026-12-27).

Ben: "let's make lessons generate only on demand with a button in the lessons page". The morning run
writes each lesson as text only. On the page's lessons list, a lesson with no recording has a button;
the tap lands on the droplet (console/lesson-make.php) and the brief's guard runs this every 2 minutes.
For each lesson waiting: narrate it once, upload it, point the pages at it, push, and tell the page.

A lesson already recorded is never bought again: if an upload fails, the next try reuses the recording.

  lesson_make.py              make whatever is waiting (quiet when nothing is)
  lesson_make.py 2026-12-28   make that morning's, as if the button had been pressed
"""
import datetime, fcntl, json, os, re, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import all_poems, sounds   # noqa: E402

API = 'https://tasks.benmartel.com/morning/lesson-make.php'
NARRATE = os.path.expanduser('~/projects/narrate/narrate')
TRIES = os.path.expanduser('~/.claude/lesson-make-tries.json')
LOCK = os.path.expanduser('~/.claude/lesson-make.lock')
FILE = 'poem-preface.mp3'


def token():
    with open(os.path.expanduser('~/.claude/.env'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*(?:export\s+)?BRIEF_CONSOLE_TOKEN\s*=\s*["\']?([^"\'\s]+)', line)
            if m:
                return m.group(1)
    raise SystemExit('lesson_make: no console token')


def call(body=None):
    req = urllib.request.Request(API, data=json.dumps(body).encode() if body else None,
                                 headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json',
                                          'User-Agent': 'daily-brief'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def run(cmd, timeout=600):
    r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f'{os.path.basename(str(cmd[0]))} {cmd[1] if len(cmd) > 1 else ""}: {(r.stderr or r.stdout)[-300:]}')
    return r.stdout


def record(text, out):
    """The same steps as narrate_safe in the morning script: a closing beat, then a tail of silence."""
    with tempfile.TemporaryDirectory() as d:
        src, raw, done = (os.path.join(d, n) for n in ('in.txt', 'raw.mp3', 'done.mp3'))
        with open(src, 'w', encoding='utf-8') as f:
            f.write(text + '\n\n.\n')
        run([NARRATE, '--play', 'false', '-o', raw, '-f', src], timeout=300)
        run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'apad=pad_dur=1.5', '-c:a', 'libmp3lame', '-b:a', '128k', done])
        part = out + '.part'
        with open(done, 'rb') as a, open(part, 'wb') as b:
            b.write(a.read())
        os.replace(part, out)


def wait_online(url, path):
    """The upload can take a minute to show; the page must not be sent to a missing file."""
    size = os.path.getsize(path)
    for _ in range(24):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'daily-brief', 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=20) as r:
                if len(r.read()) == size:
                    return
        except OSError:
            pass
        time.sleep(5)
    raise RuntimeError('uploaded, but not online after two minutes')


def make(day):
    """Record (once), upload, re-point the pages, push. Returns the recording's address."""
    poems = all_poems.gather(REPO)
    rec = poems.get(datetime.date.fromisoformat(day))
    if not rec or not rec['lesson_text'] or not rec['folder']:
        raise LookupError('there is no written lesson for that morning')
    today = max(poems).isoformat()                       # the morning index.html is showing
    folder = rec['folder']
    mp3 = os.path.join(folder, FILE)
    if not os.path.exists(mp3):
        record(rec['lesson_text'], mp3)
        print(f'lesson_make: recorded {day}', flush=True)
    rel = f'm/{today}' if os.path.basename(folder) == 'audio' else sounds.rel_for(folder)
    sounds.sync(today)
    sounds.deploy(sounds.choose(today, 0))
    url = f'{sounds.URL}/{rel}/{FILE}'
    wait_online(url, os.path.join(sounds.PUBLIC, rel, FILE))
    py = sys.executable
    run([py, os.path.join(HERE, 'recent_mornings.py'), '--repo', REPO, '--today', today])
    run([py, os.path.join(HERE, 'all_poems.py'), '--repo', REPO])
    sounds.rewrite(today)
    if subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--', 'index.html'], cwd=REPO).returncode:
        run(['git', 'commit', '-q', '-m', f'Lesson recorded on demand, {day}', '--', 'index.html'])
        run(['git', 'push', '-q'])
    return url


def workshop(day):
    """If that morning is in a saved week of the poetry workshop, its play button gains the lesson."""
    data = os.path.join(REPO, 'poetry', 'data')
    for name in os.listdir(data):
        if name.endswith('.json'):
            with open(os.path.join(data, name), encoding='utf-8') as f:
                if any(p.get('morning') == day for p in json.load(f).get('parts', [])):
                    run([sys.executable, os.path.join(HERE, 'poem_roundup.py'), '--render'])
                    print('lesson_make: workshop rebuilt', flush=True)
                    return


def tries(day, n=None):
    try:
        with open(TRIES) as f:
            t = json.load(f)
    except (OSError, ValueError):
        t = {}
    if n is None:
        return t.get(day, 0)
    t[day] = n
    with open(TRIES, 'w') as f:
        json.dump({k: v for k, v in t.items() if v}, f)
    return n


def main():
    lock = open(LOCK, 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    if len(sys.argv) > 1:
        days = sys.argv[1:]
    else:
        try:
            asked = call().get('lessons') or {}
        except OSError:                                  # offline: try again on the next tick
            return
        days = [d for d, r in sorted(asked.items()) if r.get('state') in ('waiting', 'making')]
    for day in days:
        print(f'{datetime.datetime.now():%F %T} lesson_make: {day}', flush=True)
        try:
            call({'day': day, 'state': 'making'})
            url = make(day)
            call({'day': day, 'state': 'ready', 'src': url})
            tries(day, 0)
            print(f'lesson_make: {day} is up: {url}', flush=True)
        except Exception as e:  # noqa: BLE001  (say so on the page; one bad lesson must not stop the rest)
            n = 3 if isinstance(e, LookupError) else tries(day) + 1
            print(f'lesson_make: {day} failed ({n}/3): {e}', flush=True)
            why = str(e) if isinstance(e, LookupError) else 'the recording or its upload failed'
            tries(day, 0 if n >= 3 else n)
            try:
                call({'day': day, 'state': 'failed' if n >= 3 else 'waiting', 'why': why})
            except OSError:
                pass
            continue
        try:
            workshop(day)
        except Exception as e:  # noqa: BLE001
            print(f'lesson_make: workshop not rebuilt: {e}', flush=True)


if __name__ == '__main__':
    main()
