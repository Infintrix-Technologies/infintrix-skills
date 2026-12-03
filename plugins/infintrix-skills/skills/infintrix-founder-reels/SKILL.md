---
name: infintrix-founder-reels
description: Write and edit talking-head reels for Muqeet Mughal, Founder & CEO of Infintrix Technologies, that build the personal brand and bring leads from business owners. Use for founder reel scripts, Roman Urdu talking-head scripts, shot lists, recording guides, or editing Muqeet's raw footage into a 9:16 reel.
---

# Infintrix founder reels

Muqeet speaks to camera with a mic in hand. The goal is leads from **business owners**, not likes from freelancers or other ERP consultants. The user's explicit instructions override this file. Load `infintrix-brand` before designing anything.

## Hard rules
1. **Never invent** a number, client, result, story, certificate or award. Unknown facts stay in [brackets] and you ask.
2. **Real voice only.** No AI voice and no new dialogue in Muqeet's footage.
3. **Ask, get approval, then proceed.** Gates: facts and topic, script, shot list and recording guide, edit preview, final. Never post anything.
4. A case study is quoted only as far as it goes. If the project is not live, do not say the client runs on it.
5. Client names, logos, screens and figures appear only if already public or the client agreed.

## Facts
1. Read `reference/facts.json`.
2. Run `python3 scripts/years.py` for the years on today's date. Never copy years from an old script.
3. Fetch infintrixtech.com (`/about`, the relevant case study) for company figures. The website wins for company numbers; tell the user about any mismatch with other skills.
4. Ask for anything missing, then add confirmed answers to `facts.json` with the date.

Cover both brands in the trust beat: Muqeet (years in software, confirmed certification, title) and Infintrix (years, projects).

## Script
- Roman Urdu with common English business words. Short spoken sentences.
- 75 to 90 seconds, about 150 words a minute. Count the words and state the estimate.
- One idea per reel. Structure in `reference/structure.md`.
- Give 3 hook options and say which you would pick and why.
- If there is no real result for a proof, word it as the goal ("humara goal yeh hota hai") or ask for a story.
- `reference/example-script.md` is an approved-facts example. Do not repeat it as a new reel.

## Shot list
One row per line: timestamp, line, camera note (MID, CLOSE, LEAN), words to highlight, cutaway. A cutaway or punch-in every 4 to 6 s. Use demo ERPNext screens with made-up data, the website, own or licensed footage. No movie clips or borrowed memes (copyright claims).

## Recording
Send `reference/recording-guide.md` with every script.

## Editing (after raw footage is in `footage/`)
1. Check every file with ffprobe. Transcribe locally with word timings (`infintrix-client-call-reels/scripts/transcribe.py`, language `ur`); ask before installing packages or downloading models. Correct the Roman Urdu captions by hand against the approved script and what was actually said.
2. Pick the best take per section, cut silences and false starts, never cut inside a word or change meaning.
3. Build in HyperFrames, 1080x1920, 30 fps. Captions one word at a time, inside the safe area (90 px sides, 250 top, 380 bottom). Poppins 600, white; keywords larger on an Infintrix Blue #164A91 box. Brand colors only.
4. Cutaways sit on a white card; SVG icons per `infintrix-brand`; product logos from `infintrix-brand/reference/logos/`.
5. End card: logo, www.infintrixtech.com and the founder phone from `facts.json`.
6. Show a low-resolution preview. After approval render H.264 + AAC at about -14 LUFS, send the MP4, a cover frame and a post caption with the comment CTA.
