# Field Guide (Ben also calls it Field Notes)

**The working kit is `field-notes/`** (css, script, 12 drawn plates, example page). Change the look there, run `python3 field-notes/fieldnotes.py release "what changed"`, then any project gets it with "pull the field notes updates" (skill: `field-notes`). The poetry site, poetry.benmartel.com, is the living example.

A quiet look for pages made to be read: one thing per page, with facts that fold open. Saved Dec 19, 2026 at Ben's yes; Claude suggested the name. It is used when he asks for it by name. **Utility stays the default.**

Live example: the plant pages at haring-smith.benmartel.com. Working code: `~/projects/grow-together/clients/tori/haring-smith-site/plantpages.py` (the CSS block). Tokens: `directions/field-guide.css`.

Where it came from: Ben pointed to the layout of a page on conjectures.claude.com ("by design i mean ux ui"). Our own free fonts only, never that site's font files, logo or name.

## Look
- Warm off-white paper, near-black ink, 1px tan rules, a slightly darker paper for panels. Square corners, no shadows.
- Serif at normal weight, never bold, for names, headings and reading text (18px). Big centered title with slight negative tracking, a short ink rule under it.
- Labels are 12px monospace capitals, spaced out, often muted. Section and status labels are spaced serif capitals.
- Asides and second names in italic muted serif. Dashed rules inside a panel, solid ones around it.
- Color only for a status word and its small mark: green, ochre, rust, red.

## Layout
- Top: breadcrumb bar. Above the title: previous and next.
- Under the title: a status panel, what is known and the one thing that would settle it.
- Then sections that fold open with a plus that turns. Leave out a section with nothing in it.
- Computer: numbered section list on the left marking the current one, reading column up to 680px, a picture and links on the right. Related items in a row at the end.
- The left section list stays on a computer, and text does not get bigger because the screen is bigger: reading text 18px, title 48px at most (Ben, Dec 19, 2026).
- A wider screen shows more content, in columns, using the full width beside the section list. Title hard left, its short definition and main button on the right (Ben, Dec 19, 2026, on the poetry pages).
- Keep the structure when filling a wide screen: thin ruled columns top to bottom, rules between sections that meet them, section numbers that match the list on the left, a panel for the key facts. An open layout without these read as lost structure (Ben, Dec 19, 2026).
- Phone: one column, and the side details in a bar at the bottom that opens a sheet.

## The kit (Ben, Dec 19, 2026: "use more of the toolkit", "a more complex diversity to sooth the reader")
Vary the pieces down a page so no two sections in a row look alike, and keep the rules and numbers holding them together.
- **Frame:** `.top` bar, `.b-frame` with `.rail` (numbered list, marks where you are) and `.b`, then `.b-two`: main column and a ruled right column from 1300px. One column below that, in reading order.
- **Header:** `.b-head.has`: title left, date in italic, `.b-tags`, a drawn `.b-plate` on the right.
- **Panel:** `.status` with `.row` and a `.lab`: the key fact and the one thing to do. The main button sits under it.
- **Numbered section:** `.b-sec` with `<h2><span class="n">01</span>Title</h2>`.
- **Main text with notes beside its lines:** `.b-poem`, `.b-ln`, `.b-notes`, `.b-note`. The lines that matter are dark, the rest lighter, key words underlined in moss.
- **Reading text:** `.b-prose`: opening capital (`.b-open`), a Watch For panel (`.b-warn`), an aside behind a dashed rule (`.b-aside`).
- **Quiet band:** `.b-keep`, one line to remember, centered.
- **Folding examples** `.b-ex`, **timeline steps** `.b-steps`, **checks** `.checks`, **outline drawing** `.b-shape`, **related cards** `.b-cards`.
- **Pointing back** (Ben: "hovering over pick a near thing highlights the near things in the poem"): give any step, question or note `data-hl='[[line, "exact words"]]'`. Those words light up in the main text and the other lines fade. If the text is off screen its lines come up in a small card. On a phone it is a tap. Use this wherever one part of a page talks about another.
- **Plates:** antique field guide engraving, soft moss, ochre and grey-brown wash, one calm subject, white background that melts into the paper. Prompt: "Antique natural history field guide plate: fine hand-engraved ink line work with very soft, faded watercolor washes in moss green, ochre and grey-brown. One calm subject, centered, generous empty space all around. Plain pure white background, no border, no text."
- Color stays small: moss for what is pointed at, ochre for steps, rust for a warning.

## Good for
Plants, recipes, people, places, songs, guides. Not for labels, print sheets, checklists or tools used with gloves on; those stay Utility.
