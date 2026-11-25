---
name: infintrix-brand
description: Infintrix Technologies brand guidelines. Use whenever asked to design, mock up or write anything for Infintrix Technologies (infintrixtech.com), including Claude Design work, slides, landing pages, UI screens, social posts, proposals and marketing copy. Gives the logo geometry, colors, typography, voice and UI rules to follow.
---

# Infintrix Technologies brand

Apply these rules to every Infintrix design. The user's explicit instructions override this file. Visual reference: `reference/brand-kit.html`. Master logo with embedded wordmark: `reference/logo-master.svg` (also at http://infintrixtech.com/logo.svg).

## Logo
Two code brackets joined by a bold diagonal slash, which also reads as an infinity ribbon. Never redraw freehand; use this SVG (viewBox 0 0 100 48):

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 48"><polygon points="61,0 80,0 100,24 80,48 61,48 81,24" fill="#3C80C2"/><polygon points="61,0 80,0 39,48 20,48" fill="#164A91"/><polygon points="20,0 39,0 19,24 39,48 20,48 0,24" fill="#3C80C2"/></svg>
```

- Full logo = mark left, wordmark right. "infintrix" is lowercase Poppins Medium with a left-to-right gradient #1544A8 to #3D82C6; "Technologies" sits below it in Poppins Medium, #0B0F14, at about 42% of the size. Easiest is to embed `reference/logo-master.svg`.
- Reversed (on Deep Navy or photos): side brackets #5C9AD6, diagonal white, "infintrix" white to #8FBDEB gradient, "Technologies" white.
- On blue use single-color white; one-color print uses Ink #0B0F14.
- Clear space x = 1/4 of mark height on every side. Minimum: mark 32 px / 10 mm, full logo 120 px wide.
- Never stretch, rotate, recolor, add effects, or put the full-color mark on blue.

## Color
| Token | Hex | Use |
|---|---|---|
| Infintrix Blue | #164A91 | Primary: headlines, primary buttons, links |
| Sky Blue | #3C80C2 | Secondary: illustration, charts, large type, icons. Not small text (4.2:1 on white) |
| Ink | #0B0F14 | Body text, one-color print |
| Deep Navy | #0B1F3F | Dark sections, dark mode background |
| Light Sky | #6FA6DB | Accent and text on Deep Navy |
| Mist | #EAF2FA | Cards, table headers, light surfaces |
| Status | success #34C77B, warning #FFB84D, critical #FF6B66, info #6FA6DB | System feedback only, pair with icon or label |

Mostly white and Mist, with Navy bands and Blue for the primary action. Approved text pairs: Blue/white 8.8:1, Ink/white, white/Blue, Light Sky/Navy 6.6:1.

## Typography
- Headlines: Poppins 500/600/700, letter-spacing about -0.02em.
- Body/UI: Inter 400/500/600.
- Code, IDs, figures, labels: JetBrains Mono.
- Scale: Display 64/68, H1 40/46, H2 28/34, H3 20/26, Body 16/26, Small 14/20, Label 12 mono uppercase.

## Voice (draft, refine with the team)
Plain, accountable, practical. Say what we build and what it does, give dates and numbers, lead with the client outcome. No buzzwords, no "Oops", no emoji.
- Tagline (draft): "Code that connects everything."
- Boilerplate (draft): "Infintrix Technologies designs, builds and supports business software, from custom applications to integrations, so teams can work from one connected system."

## Interface
Default to light: white, Ink text, Infintrix Blue primary button. Dark variant on Deep Navy with a lighter blue button (#4B8FD6 with dark text). Radius 8 px controls, 12 px panels. Mono for IDs and numbers.

## Checks before delivering
Logo from the SVG above, clear space respected, correct reversed version on dark, Sky Blue not used for small text, fonts as listed, copy plain and specific.
