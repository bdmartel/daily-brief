#!/usr/bin/env python3
"""Backup writer for the morning poem: the Claude subscription, through the claude CLI.

Dec 20 to 25, 2026 the Anthropic API account sat at its monthly usage limit, every call came back
400, and six mornings in a row played the two-line stand-in verse. When an API call fails,
daily-dashboard.sh (anthropic_gen) and poem_roundup.py now ask here instead.

The CLI runs bare: no tools, no MCP connectors, no settings or hooks, an empty folder, no saved
session, so the 5 AM run raises no macOS permission prompts. The API key is taken out of its
environment, otherwise it would bill the same limited account.

  ask(prompt, system=None, model=..., timeout=...) -> text ('' never; raises on failure)
  claude_sub.py [--model M]     prompt on stdin -> text on stdout
"""
import os, subprocess, sys, tempfile

BIN = os.path.expanduser('~/.local/bin/claude')
MODEL = 'claude-opus-4-8'
SYSTEM = 'You write exactly what is asked for and output nothing else.'


def ask(prompt, system=None, model=MODEL, timeout=240):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith('ANTHROPIC_') and k != 'CLAUDECODE'}
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(
            [BIN, '-p', '--model', model, '--tools', '', '--strict-mcp-config', '--setting-sources', '',
             '--no-session-persistence', '--system-prompt', system or SYSTEM],
            input=prompt, capture_output=True, text=True, timeout=timeout, cwd=d, env=env)
    out = r.stdout.strip()
    if r.returncode or not out:
        raise RuntimeError(f'claude CLI exit {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}')
    return out


if __name__ == '__main__':
    m = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else MODEL
    try:
        sys.stdout.write(ask(sys.stdin.read(), model=m))
    except Exception as e:
        sys.stderr.write(f'claude_sub: {e}\n')
        sys.exit(1)
