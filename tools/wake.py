#!/usr/bin/env python3
"""wake.py: what the sleep app plays at Ben's next wake-up, set by any session (Ben, Dec 30, 2026:
"Set up the ability to communicate with the sleep app ... I can tell you what to wake me up to").

The app asks for /latest/wakeup-echo.mp3 at its wake time. The Worker (sounds-worker.js) answers with the
sound listed for that morning in wakes.json, until noon; every other morning it is the brief. So this needs
no new version of the app and works right up to the wake time. The Echo has its own address and keeps the brief.

  wake.py set --say "words"            spoken by the free voice over a quiet field recording, three times through
  wake.py set --say-file words.txt     the same, from a file
  wake.py set --sound hallsands        a field recording by itself (ids: wake.py sounds)
  wake.py set --file song.mp3          any audio file; a short one repeats until it has run 3 minutes
      --say and --sound together: those words over that recording
      --date YYYY-MM-DD                default: the next morning (today if it is before noon)
      --title "a few plain words"      how `show` names it
  wake.py show                         what each coming morning plays, asked of the live server
  wake.py clear [--date ...]           back to the brief
  wake.py sounds                       the field recordings on hand

The file sits at an unlisted but public address until the day after, so nothing private goes in the words.
Every sound made is kept on the Mac in sounds/public/w/.
"""
import argparse, contextlib, datetime, json, os, secrets, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sounds  # noqa: E402

WAKES = os.path.join(HERE, 'wakes.json')
LOCK = os.path.expanduser('~/.claude/daily-brief-guard.lock')   # the morning run's own lock: one upload at a time
VOICE_PY = os.path.expanduser('~/.local/share/readaloud/venv/bin/python')
SPEAK = os.path.expanduser('~/projects/ops/rundown/speak.py')
RATE = 44100


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f'{os.path.basename(cmd[0])} failed: {(r.stderr or r.stdout)[-500:]}')
    return r


def ff(*args):
    return run(['ffmpeg', '-v', 'error', '-y', *args])


def seconds(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).stdout)


def load():
    with open(WAKES) as f:
        return json.load(f)


def save(w):
    tmp = WAKES + '.part'
    with open(tmp, 'w') as f:
        json.dump(dict(sorted(w.items())), f, indent=1)
        f.write('\n')
    os.replace(tmp, WAKES)


def next_morning():
    now = datetime.datetime.now()
    return str(now.date() if now.hour < 12 else now.date() + datetime.timedelta(days=1))


def bed(sound, secs, lufs, fade_in, out, voice=None):
    cmd = [sys.executable, os.path.join(HERE, 'fieldbed.py'), '--render', sound or 'random', '--seconds', str(secs),
           '--lufs', str(lufs), '--fade-in', str(fade_in), '--fade-out', '15', '--out', out]
    return run(cmd + (['--voice', voice] if voice else [])).stdout.strip().split('|')[1]


def speak(text, out):
    r = run([VOICE_PY, SPEAK], input=json.dumps({'text': text, 'voice': 'af_heart', 'out': out}) + '\n')
    if 'ok' not in r.stdout.split() or not os.path.exists(out):
        sys.exit(f'the voice failed: {r.stdout[-300:]}')


def make(a, out, tmp):
    """Writes the finished mp3; returns a plain description."""
    if a.file:
        n = seconds(a.file)
        loops = max(0, -(-180 // max(1, int(n))) - 1)
        ff('-stream_loop', str(loops), '-i', a.file, '-map', '0:a:0', '-t', '1800', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
           '-ar', str(RATE), '-ac', '2', '-b:a', '96k', '-f', 'mp3', out)
        return a.title or os.path.splitext(os.path.basename(a.file))[0]
    wav = os.path.join(tmp, 'bed.wav')
    if not a.say:
        caption = bed(a.sound, 480, -20, 5, wav)
        ff('-i', wav, '-b:a', '96k', '-f', 'mp3', out)
        return a.title or caption
    voice = os.path.join(tmp, 'voice.mp3')
    speak(a.say, voice)
    n, lead, gap = seconds(voice), 25, 20
    times = 3 if n < 240 else 1
    end = lead + times * n + (times - 1) * gap
    total = max(240, end + 40)          # short words still leave a sound going for four minutes
    caption = bed(a.sound, total, -29, 10, wav, f'{lead}:{end}')
    starts = [int((lead + k * (n + gap)) * 1000) for k in range(times)]
    split = f'[1:a]loudnorm=I=-19:TP=-2,aresample={RATE},aformat=channel_layouts=stereo,asplit={times}' + ''.join(f'[s{k}]' for k in range(times))
    delays = ';'.join(f'[s{k}]adelay={ms}:all=1[v{k}]' for k, ms in enumerate(starts))
    mix = '[0:a]' + ''.join(f'[v{k}]' for k in range(times)) + f'amix=inputs={times + 1}:normalize=0:duration=first,alimiter=limit=0.9:level=false[m]'
    ff('-i', wav, '-i', voice, '-filter_complex', f'{split};{delays};{mix}', '-map', '[m]', '-ar', str(RATE), '-b:a', '96k', '-f', 'mp3', out)
    return a.title or f'your words over {caption}'       # wakes.json is in a public repo, so never the words themselves


@contextlib.contextmanager
def uploads_to_ourselves():
    for _ in range(90):
        busy = subprocess.run(['pgrep', '-f', 'tools/lesson_make.py|tools/sounds.py'], capture_output=True).returncode == 0
        if not busy:
            try:
                os.mkdir(LOCK)
                break
            except FileExistsError:
                pass
        time.sleep(10)
    else:
        sys.exit('the morning run is still uploading after 15 minutes; try again')
    try:
        yield
    finally:
        os.rmdir(LOCK)


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def live(date):
    """Where the server sends the app that morning."""
    req = urllib.request.Request(f'{sounds.URL}/latest/wakeup-echo.mp3?on={date}&n={secrets.token_hex(3)}', headers={'User-Agent': 'SleepLog-check'})
    try:
        return urllib.request.build_opener(Stay).open(req, timeout=20).geturl()
    except urllib.error.HTTPError as e:
        return e.headers.get('Location') or f'error {e.code}'


def fetch(path):
    req = urllib.request.Request(sounds.URL + path, headers={'User-Agent': 'SleepLog-check'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def put(w, old):
    """Upload with the new list; on any failure the old list comes back."""
    save(w)
    try:
        sounds.deploy(sounds.online())
    except BaseException:
        save(old)
        raise


def wait_live(date, want):
    for _ in range(24):
        got = live(date)
        if (got == want) if want else got.startswith('/m/'):
            return
        time.sleep(5)
    sys.exit(f'uploaded, but the server still answers {got} for {date}; check with: wake.py show')


def commit(msg):
    subprocess.run(['git', 'commit', '-q', '-m', msg, '--', 'tools/wakes.json'], cwd=sounds.REPO, capture_output=True)


def cmd_set(a):
    if a.say_file:
        with open(a.say_file) as f:
            a.say = f.read()
    a.say = (a.say or '').strip()
    if a.file and (a.say or a.sound):
        sys.exit('--file goes by itself')
    if not (a.file or a.say or a.sound):
        sys.exit('say what to play: --say, --sound or --file')
    if a.date < str(datetime.date.today()):
        sys.exit('that morning has passed')
    path = f'/w/{a.date}-{secrets.token_hex(5)}.mp3'
    out = sounds.PUBLIC + path
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        title = make(a, out, tmp)
    if os.path.getsize(out) > 24 * 2 ** 20:
        sys.exit('too big for the sound server (25 MB)')
    if a.say:
        with open(out[:-3] + 'txt', 'w') as f:            # the words, on this Mac only
            f.write(a.say + '\n')
    with uploads_to_ourselves():
        old = load()
        put({**old, a.date: {'path': path, 'title': title}}, old)
    wait_live(a.date, path)
    with open(out, 'rb') as f:
        mine = f.read()
    good = 0
    for _ in range(40):                 # a new file can be missing for some seconds after an upload: three good answers in a row
        try:
            good = good + 1 if fetch(path) == mine else 0
        except OSError:
            good = 0
        if good == 3:
            break
        time.sleep(3)
    else:
        sys.exit('uploaded, but the sound does not come back whole from the server; run it again')
    commit(f'Wake-up sound for {a.date}')
    print(f'SET {a.date}: {title} ({seconds(out) / 60:.1f} min)\nFILE={out}\nChecked: the server gives this to the sleep app that morning, until noon.')


def cmd_clear(a):
    old = load()
    if a.date not in old:
        print(f'{a.date}: nothing was set; the brief plays')
        return
    with uploads_to_ourselves():
        old = load()
        put({d: v for d, v in old.items() if d != a.date}, old)
    wait_live(a.date, None)
    commit(f'Wake-up on {a.date} back to the brief')
    print(f'{a.date}: back to the brief')


def cmd_show(_):
    w, first = load(), next_morning()
    for d in sorted({first, *(d for d in w if d >= first)}):
        got = live(d)
        hit = d in w and got == w[d]['path']
        name = w[d]['title'] if hit else 'the daily brief' if got.startswith('/m/') and d not in w else f'MISMATCH, server says {got}'
        print(f'{d}: {name}')
        words = sounds.PUBLIC + got[:-3] + 'txt'
        if hit and os.path.exists(words):
            print('   "' + open(words).read().strip() + '"')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('set')
    for o in ('--say', '--say-file', '--sound', '--file', '--title'):
        s.add_argument(o)
    c = sub.add_parser('clear')
    for p in (s, c):
        p.add_argument('--date', default=next_morning(), type=lambda v: str(datetime.date.fromisoformat(v)))
    sub.add_parser('show')
    sub.add_parser('sounds')
    a = ap.parse_args()
    if a.cmd == 'sounds':
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, 'fieldbed.py'), '--list']).returncode)
    {'set': cmd_set, 'clear': cmd_clear, 'show': cmd_show}[a.cmd](a)


if __name__ == '__main__':
    main()
