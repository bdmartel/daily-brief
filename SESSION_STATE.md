# Session State
**Updated:** 2026-12-27 20:50
**Chat:** day-page
**In short:** A page about the day before is made every morning at days.benmartel.com, with a free reading ready when he taps.

## Currently Working On
The daily reflection page (days.benmartel.com): built, tested and live with Dec 26. The first one made on a normal morning is Dec 28, about Dec 27.

## Done This Session
- Built the daily reflection page Ben asked for (yesterday as a pressed plant, one leaf per ask), linked under the poem on the Morning Poem page. The scheduler built Dec 26 by itself.
- Fixed the one-sentence poems (Dec 25); the Dec 26 and 27 poems were written normally by the backup writer.
- Lessons are recorded on demand from a button in All the lessons on the Morning Poem page.

## Next Steps
### For Ben
- Nothing.
### Waiting on someone else
- Nothing.
### For Claude
- **Check the first normal morning of the daily reflection page.** On Dec 28 days.benmartel.com should open on Dec 27, made shortly after the brief; its reading should already be made; the log is ~/.claude/logs/day-page.log.
- **Check the Dec 28 morning.** The brief should have a written lesson, no lesson recording, a wake-up of sound then poem, and the "make the recording" button on the Dec 28 lesson.
- **The poetry workshop for Dec 20 to 26 will be skipped,** since five of those mornings had only the stand-in poem. If Ben asks for those poems redone, redo them and then build that week.
- **Read Ben's poem comments** and turn any that state a standing rule into a rule in the prompt. One so far, on the Dec 13 ending: the "something you built yesterday is still warm" motif has gone dry.

## Key Decisions / Context
- The reflection page sits behind the sign-in and is only linked from the Morning Poem page, because that page and this repo are public.
- The page is public on GitHub Pages, so comments are gated: the first save on a device goes through the shared benmartel.com sign-in once and the device keeps a key. A cookie cannot do it, iPhone Safari drops cookies between sites.
- Only the newest 6,000 characters of comments reach the prompt; lasting rules belong in the prompt itself.
- Flash Briefing instead of the zero-speech Daily Garden skill: routines can't launch a private dev skill (not in the Skills picker, and the custom "open sunrise verse" action silently fails under Alexa+). Cost: Alexa speaks a brief intro.
- Poem doors and currents: see CLAUDE.md. One-off poetry pages live under poetry/one-off/<date>/.
- Ben, Nov 15, 2026: keep all audio. Never purge or delete recordings.

## Notes from Ben (ops board)
- (Nov 15) on "Optional: purge old audio from GitHub history": "I want to keep all audio. If more space is needed lmk, what?" Handled Nov 15, 2026: step removed and the keep-all-audio rule recorded above.
