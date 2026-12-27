# Session State
**Updated:** 2026-12-27 16:10
**Chat:** lessons-on-demand
**In short:** Poetry lessons are written every morning but recorded only when Ben presses a button; the wake-up is now sound, then poem.

## Currently Working On
Lessons on demand: built, tested and live. The first morning without a recorded lesson is Dec 28.

## Done This Session
- Fixed the one-sentence poems (Dec 25); the Dec 26 and 27 poems were written normally by the backup writer.
- Lessons are recorded on demand from a button in All the lessons on the Morning Poem page.

## Next Steps
### For Ben
- Nothing.
### Waiting on someone else
- Nothing.
### For Claude
- **Check the Dec 28 morning.** The brief should have a written lesson, no lesson recording, a wake-up of sound then poem, and the "make the recording" button on the Dec 28 lesson.
- **The poetry workshop for Dec 20 to 26 will be skipped,** since five of those mornings had only the stand-in poem. If Ben asks for those poems redone, redo them and then build that week.
- **Read Ben's poem comments** and turn any that state a standing rule into a rule in the prompt. One so far, on the Dec 13 ending: the "something you built yesterday is still warm" motif has gone dry.

## Key Decisions / Context
- The page is public on GitHub Pages, so comments are gated: the first save on a device goes through the shared benmartel.com sign-in once and the device keeps a key. A cookie cannot do it, iPhone Safari drops cookies between sites.
- Only the newest 6,000 characters of comments reach the prompt; lasting rules belong in the prompt itself.
- Flash Briefing instead of the zero-speech Daily Garden skill: routines can't launch a private dev skill (not in the Skills picker, and the custom "open sunrise verse" action silently fails under Alexa+). Cost: Alexa speaks a brief intro.
- Poem doors and currents: see CLAUDE.md. One-off poetry pages live under poetry/one-off/<date>/.
- Ben, Nov 15, 2026: keep all audio. Never purge or delete recordings.

## Notes from Ben (ops board)
- (Nov 15) on "Optional: purge old audio from GitHub history": "I want to keep all audio. If more space is needed lmk, what?" Handled Nov 15, 2026: step removed and the keep-all-audio rule recorded above.
