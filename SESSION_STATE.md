# Session State
**Updated:** 2026-12-14 00:57
**Chat:** poem-comments

## Currently Working On
Nothing in progress; session closed by Ben on Dec 14. Comments on the poems were built, put live and tested on Dec 13; the first real comments will come from Ben. To resume: read what he has marked and check a morning's run log shows his reactions reached the poem prompt.

## Done This Session
- Dec 13: Ben can comment on the poems on the Morning Poem page. Under this morning's poem and under every poem in All the poems: I like this one, Not this one, a comment box, and a tap on any line marks it good (once), not working (twice) or clears it (third). Saved on the server, so it shows on every device after one sign-in per device.
- Dec 13: what he marks goes into the prompt for the next morning's poem and its last lines (his comments, the lines marked good and not working, and the whole text of the newest liked and disliked poems). With nothing marked the poem is written as before.
- Tested on the live page in Chrome's and Safari's engines: sign-in handoff, saving, marks, removing a comment, reload from the server. Test notes and test keys were removed.

## Next Steps
### For Ben
- Nothing.
### Waiting on someone else
- Nothing.
### For Claude
- **Read Ben's first poem comments once there are some.** After he has marked a few poems on the Morning Poem page, read what he said and check the next morning's run log shows his reactions went into the poem prompt; turn any comment that states a standing rule into a rule in the prompt.

## Key Decisions / Context
- The page is public on GitHub Pages, so comments are gated: the first save on a device goes through the shared benmartel.com sign-in once and the device keeps a key. A cookie cannot do it, iPhone Safari drops cookies between sites.
- Only the newest 6,000 characters of comments reach the prompt; lasting rules belong in the prompt itself.
- Flash Briefing instead of the zero-speech Daily Garden skill: routines can't launch a private dev skill (not in the Skills picker, and the custom "open sunrise verse" action silently fails under Alexa+). Cost: Alexa speaks a brief intro.
- Poem doors and currents: see CLAUDE.md. One-off poetry pages live under poetry/one-off/<date>/.
- Ben, Nov 15, 2026: keep all audio. Never purge or delete recordings.

## Notes from Ben (ops board)
- (Nov 15) on "Optional: purge old audio from GitHub history": "I want to keep all audio. If more space is needed lmk, what?" Handled Nov 15, 2026: step removed and the keep-all-audio rule recorded above.
