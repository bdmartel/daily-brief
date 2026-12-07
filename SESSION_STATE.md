# Session State
**Updated:** 2026-12-06 (saved before a Mac restart)
**Chat:** daily-brief-all-poems

## Currently Working On
Nothing in progress. Last work (Nov 23): a one-off poem and voiced lesson ("Dormant Seed", two speeds in one poem) at poetry.benmartel.com/one-off/2026-11-23/, and a Remote Control session opened in ~/projects/poetry. Nothing runs in the background from this session; the morning brief runs on its own schedule.

## Done This Session
- Nov 20: poem doors and currents page at lists.benmartel.com/poem (42 doors, 23 currents) wired into the morning build with 20-poem memory; Nov 21 and 22 builds confirmed using it.
- Nov 20: "How this poem was made" note under the poem, spoken after the lesson, Nov 21 to 27 only (stops by itself).
- Nov 22: brief header now names the morning it plays ("Sunday, November 22, 2026 · from Saturday's notes"); the page title keeps the notes date for the archive tools.
- Nov 23: one-off poem + lesson page (source in poetry/one-off/2026-11-23/, copied into poetry/site/one-off/ and deployed with poetry/deploy.sh), linked in the claude.benmartel.com directory.

## Next Steps
### For Ben
- **Fix the Echo wake-up routine.** In the Alexa app, the "Morning Bluetooth Connect" routine's "open sunrise verse" step never reaches the skill (failed Nov 17 and 18). Replace it with the News action (your Daily Brief flash briefing), then press play on the routine to test.
### Waiting on someone else
- Nothing.
### For Claude
- Nothing.

## Key Decisions / Context
- Poem doors and currents: see CLAUDE.md "Poem Doors and Currents". Ben excluded "where the sound recording came from" as a current.
- One-off poetry pages live under poetry/one-off/<date>/ in git; poetry/site/ is gitignored, so copy them into poetry/site/one-off/ before deploying (deploy.sh rsyncs with --delete).
- Older sound folders are at a/<folder name>; new mornings at m/<date> on Cloudflare.
- Ben, Nov 15, 2026: keep all audio. Never purge or delete recordings. If space ever runs short, tell him instead of deleting.

## Notes from Ben (ops board)
- (Nov 15) on "Optional: purge old audio from GitHub history": "I want to keep all audio. If more space is needed lmk, what?" Handled Nov 15, 2026: step removed and the keep-all-audio rule recorded above.
