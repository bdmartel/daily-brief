#!/usr/bin/env python3
"""Keep the morning poem from telling Ben he is a man.

Ben, 2026-12-08: "I want it to feel manly without saying man every poem. Every now and
then maybe add it. But it feels almost insecure. Think more how Hemingway says it."
18 of 38 poems (Nov 1 to Dec 8) said "a man" or "men"; the archive was the measure.

  plain_strength.py clause [--date D]   prompt text for the verse model
  plain_strength.py check  [--date D]   stdin = verse; exit 1 if it names a man when today may not
Rule: the word may appear in at most one poem in any ten mornings, and only once in it.
"""
import json, os, re, sys

HIST = os.path.expanduser('~/.claude/daily-brief-poem-history.jsonl')
WORDS = re.compile(r"\b(man|men|man's|men's|manly|manhood|fella|fellas|guy|guys|a fellow)\b", re.I)
WINDOW = 9  # the nine mornings before today

def recent_used(date):
    rows = []
    try:
        for l in open(HIST):
            try: d = json.loads(l)
            except Exception: continue
            if d.get('date') and d['date'] < date: rows.append(d)
    except OSError:
        return False
    rows.sort(key=lambda d: d['date'])
    return any(WORDS.search(d.get('verse', '') + ' ' + d.get('motivator', '')) for d in rows[-WINDOW:])

STYLE = ("Strength the way Hemingway puts it on the page, never by announcing it. Do not tell him he is a man, "
         "and do not explain what a man does or knows. Let it live in the plain nouns and verbs: what the hands do, "
         "the cold, the tool, the weight of the thing, the work done right. Short declarative sentences where they serve. "
         "Leave the feeling under the surface, unsaid, the way the bulk of an iceberg stays under water. "
         "Write about him as 'you' or not at all; no 'a man', 'men', 'a fellow' standing in for him.")

def clause(date):
    if recent_used(date):
        return STYLE + " Today the words man, men, man's and guy do not appear anywhere in the verse."
    return STYLE + (" The word 'man' may appear once at most, and only if the line is truly better for it; "
                    "most mornings it should not appear at all.")

def main():
    a = sys.argv[1:]
    date = a[a.index('--date') + 1] if '--date' in a else __import__('datetime').date.today().isoformat()
    if a and a[0] == 'clause':
        print(clause(date)); return
    if a and a[0] == 'check':
        text = sys.stdin.read()
        hits = WORDS.findall(text)
        if not hits: return
        if recent_used(date) or len(hits) > 1:
            sys.stderr.write('names a man: ' + ', '.join(hits) + '\n'); sys.exit(1)
        return
    print(__doc__); sys.exit(2)

if __name__ == '__main__':
    main()
