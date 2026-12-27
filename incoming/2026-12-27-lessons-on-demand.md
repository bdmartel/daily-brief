# Lessons made only on demand (Dec 27, 2026, from the stars session)

Ben's words: "let's make lessons generate only on demand with a button in the lessons page"

Just before, Ben asked whether the new OpenAI voice could save money. The answer given: the poem and lesson together cost about 65 cents a month now, about $1 after January 6, and the lesson is about half of the paid audio.

## What Ben wants
- The morning run still writes the lesson text, but no longer records it.
- On the lessons page, a lesson with no recording has a button that makes it. Once made it is kept and plays like the others, and is never bought twice.

## My reading, not Ben's words (check it against the page)
- "The lessons page" is most likely the "All the lessons" tab on the Morning Poem page, https://bdmartel.github.io/daily-brief/ . poetry.benmartel.com also plays lessons.
- Taking the recording out of the morning run also takes the lesson out of the wake-up, so the Echo would play the sound, then the poem. Tell Ben this plainly in the reply.
- Lessons already recorded stay (Ben, Nov 15: keep all audio).

## What I found (read only, nothing changed in this project)
- `~/.claude/scripts/daily-dashboard.sh`: line 141 `SPOKEN_SEGMENTS="poem-preface poem"`, line 2719 records the lesson, `lesson.json` is written separately just after and does not need the recording. `~/.claude/daily-brief-spoken.txt` overrides the set without a script edit; it does not affect the text.
- These use poem-preface.mp3 and need to cope without it: `all_poems.py` (lesson, "lesson, then poem", "with lessons"), `recent_mornings.py` (poem, lesson, poem), `poem_roundup.py` ("Hear it" on poetry.benmartel.com), `sounds.py` (a lesson made later must be uploaded and the pages pointed at it), and the wake-up player.
- That page is public on GitHub Pages, so the button must work for Ben only. `console/poem-notes.php` already signs in Ben's devices with a key; the same check could guard a "make this lesson" request.
- A tap-to-make queue already runs for The Reading and the charts: `~/projects/stars/site/say.php`, `~/projects/stars/lines.py`, and `read_page` in `~/projects/ops/rundown/relay.py`. The Mac has to be awake to make one. Rundown's code is being worked on in the ops (rundown) session, so check there before editing it.
- Voice: Ben said today "Keep the narrate for the daily and narrate this skill", so the lesson would be narrate's paid voice, one press at a time. The rule for paid voices is a button with its price on it; a 50 second lesson is about 1 to 2 cents. narrate changes to OpenAI's replacement voice by itself on January 6 (`~/.claude/voice.md`).

## Done (Dec 27, 2026)
Built and live: button in All the lessons, recorded by the Mac, kept for good. See CLAUDE.md, Lessons on Demand.
