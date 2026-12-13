# Session State
**Updated:** 2026-12-13 12:05
**Chat:** brief-player-fix

## Currently Working On
Nothing in progress; session closed Dec 13 after two idle days. Last work: page renamed Morning Poem (Dec 9), ops told for the deck screenshot.

## Done This Session
- Dec 9: the page is now called Morning Poem (tab, heading, home screen icon), live and in the morning script. Dec 9's poem came out with no "a man".
- Dec 8: the poems stop saying "a man". Ben wants them to feel strong the Hemingway way, without naming it; the word is allowed in at most one poem in ten mornings. Today's poem was rewritten (lines 4 to 6) and re-recorded on the page and the Echo file.
- Dec 8: the brief page plays one sound at a time. Starting any player (poem button, wake-up player, All the poems, ask or memo) pauses whatever else is playing and resets its button. This is in the morning script too, so every new page has it.
- Dec 8: nothing played on the brief page. The recap reply hit its length limit mid-sentence and the cut-off text broke the page's players. The page is repaired and pushed. The morning script now drops any unfinished entry and has twice the room (8192 to 16000 tokens).
- Bedtime prompt: whatever Ben types in the Sleep Log app at night (or in the console whisper box) now shapes the next morning poem, lesson and brief page. The endpoint is live with its own token; the app side was handed to the sleep-app session.
- Ben is moving the wake-up to the phone. Sleep Log plays brief-sounds.bdmartel.workers.dev/latest/wakeup-echo.mp3.
- Dec 6: rebuilt the Alexa routine "Morning Bluetooth Connect" (bedroom Echo, 6:06 AM daily): Antenna and Reciever plugs on, connect to B06 Pro, wait 10 seconds, then play the Flash Briefing (Ben's Daily Brief is its only source). The old "open sunrise verse" step was removed; it never reached the skill under Alexa+.
- Nov 20 to 23: poem doors and currents, "how this poem was made" note, header names the morning, one-off poem page.

## Next Steps
### For Ben
- Nothing.
### Waiting on someone else
- Nothing.
### For Claude
- Nothing.

## Key Decisions / Context
- Flash Briefing instead of the zero-speech Daily Garden skill: routines can't launch a private dev skill (not in the Skills picker, and the custom "open sunrise verse" action silently fails under Alexa+). Cost: Alexa speaks a brief intro.
- Poem doors and currents: see CLAUDE.md. One-off poetry pages live under poetry/one-off/<date>/.
- Ben, Nov 15, 2026: keep all audio. Never purge or delete recordings.

## Notes from Ben (ops board)
- (Nov 15) on "Optional: purge old audio from GitHub history": "I want to keep all audio. If more space is needed lmk, what?" Handled Nov 15, 2026: step removed and the keep-all-audio rule recorded above.
