# Design themes

All four sit on the brand base in `infintrix-brand/SKILL.md`, drawn by `scripts/render.py`:
- the real logo from `brand_assets.py`;
- Poppins 500/600 headlines in sentence case, Inter UI text, JetBrains Mono eyebrows (`/01-the-problem`);
- brand colours only;
- one 50° slash device per layout;
- the end card on Deep Navy.

Rotate so the feed never repeats: `render.py --theme auto` picks the next theme after the last row of `theme-log.md`.

| Theme | Background | Captions | Cards / graphics | Device | Logo |
|---|---|---|---|---|---|
| `navy-slash` | Deep Navy #0B1F3F | white, inactive blue-300, active word on a Mist #EEF4FB box with Ink text | blue-800 cards, blue-600 lines, white icons | Blue + Sky slash band, bottom-right below the captions | reversed |
| `mist-paper` | Mist #EEF4FB | Ink, inactive neutral-500, active word white on Infintrix Blue #164A91 | white cards with thin blue-200 borders, Blue icons | slash rule beside the chapter title | full colour |
| `bracket-frame` | white | white on a Deep Navy caption bar, active word white on Sky #3C80C2 (large text only) | Mist cards, blue-200 borders | Sky bracket shapes (from the mark) framing Awais's face | full colour |
| `blueprint` | Deep Navy with a faint blue-800 grid | white, active word white on Sky | no fills: Sky line-drawn icons and outlines, mono labels | slash rule beside the chapter title | reversed |

Shared parts (every theme):
- **Header:** logo top-left, `/client-call` in mono top-right, progress bar under it.
- **Chapter eyebrow:** `/NN-slug` in mono, with the title in Poppins 600 below it.
- **Captions:** word by word, 2 lines max, in y 1400–1600, clear of the Instagram UI. A speaker pill ("Awais" / "Client") sits above them.
- **Layouts:**
  - `face`: Awais's real camera, 620x840, alternating 1.0 / 1.12 punch-in with a slow drift, "Awais / Infintrix Technologies" tag.
  - `client`: an anonymised client card with voice bars, a word-timed graphics stack, and "Awais · listening" from his live tile.
  - `board`: a graphics stack, plus a small Awais card.
  - `steps`: a numbered timeline.
  - A `face` chapter falls back to `board` wherever the camera is hidden.
- **Intro (3 s):** a "Real client call" pill, 2–3 hook lines in the client's real words (the last one highlighted), the anonymised Meet grid, and the question pill.
- **Outro (end card):** Deep Navy, 2 lines, Awais's face, "Awais" / "Infintrix Technologies", DM "ERP", infintrixtech.com, reversed logo, slash band.

Never in any theme:
- status colours used as decoration;
- gradient backgrounds;
- Poppins 700, or all caps;
- emoji, exclamation marks, hype words;
- "Co-Founder" or any job title;
- a partner tagline;
- a client name, logo or face.
