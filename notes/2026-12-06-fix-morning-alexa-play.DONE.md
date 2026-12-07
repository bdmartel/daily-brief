# Make the morning poem actually play (routed from ops, Dec 6, 2026, about 10:30 pm)

Ben's words (verbatim): "okay i'm trying to get this daily poem working still. go to alexa skills and see the newest one i madde with alexa and reflect back top me hejre" then "okay i just went somewhere else but ignore that and fix it so it works. so it turns on the reciever and connects to bluetooth and plays what we waqnt it to play. you can move this to the dailr brief if you like"

What ops saw on his phone (Alexa app, Your Skills, Dev tab, through iPhone Mirroring on the Mac):
- Dev skills: Daily Brief (flash briefing) and Daily Garden (enabled, Grow Together, "Plays the daily wake-up audio cold, with no spoken response").
- The Daily Garden page still shows the old phrase "Alexa, open daily garden"; CLAUDE.md says the invocation was renamed to "sunrise verse" on Nov 16.

What to do:
1. Find out why the morning chain is not working end to end: routine "Morning Bluetooth Connect" on the bedroom Echo ("Bedroom Ben"): turn on the receiver (find out how it is powered, likely a Kasa smart plug, TP-LINK Kasa is an enabled skill; add that step to the routine if missing), connect to B06 Pro (or whatever the receiver's Bluetooth name is), then open sunrise verse. Check the skill's invocation name and that the endpoint answers (simulate with ask-cli), check today's feed URL plays.
2. Fix what is broken. The Alexa app routine can be edited on Ben's phone through iPhone Mirroring on the Mac (the window "iPhone Mirroring"; taps need foreground mode; phone must be locked and near the Mac), or through the Alexa web app if that works.
3. Test it for real with Ben if he is around (run the routine now from the app), and tell him plainly what plays.

## Done Dec 6, 10:41 pm
Routine rebuilt: plugs on (Antenna, Reciever) → connect to B06 Pro → wait 10 s → Flash Briefing, Bedroom Ben, 6:06 daily. Not run live at night.
