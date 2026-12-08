#!/usr/bin/env python3
"""Read the brief's sections JS array on stdin, print a parseable one.

2026-12-08: the model reply hit its token limit mid-string, leaving the array open.
That one syntax error killed every audio player on the page. Keep only the complete
entries; if nothing parses, print [].
"""
import json, re, sys

def ok(t):
    j = re.sub(r'(?m)^\s*(\w+)\s*:', r'"\1":', t)
    j = re.sub(r',(\s*[}\]])', r'\1', j)
    try:
        return isinstance(json.loads(j), list)
    except Exception:
        return False

s = sys.stdin.read().strip()
if ok(s):
    print(s); sys.exit()
for m in reversed(list(re.finditer(r'\n\s*\},?', s))):
    t = s[:m.end()].rstrip().rstrip(',') + '\n]'
    if ok(t):
        sys.stderr.write('sections repaired: kept complete entries only\n'); print(t); sys.exit()
sys.stderr.write('sections unparseable: using []\n'); print('[]')
