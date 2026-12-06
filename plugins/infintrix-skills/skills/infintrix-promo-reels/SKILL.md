---
name: infintrix-promo-reels
description: Make short vertical promo and marketing reels (LinkedIn, Instagram, YouTube Shorts, TikTok) for Infintrix Technologies or Alpine ERP with an AI voice-over. Use when asked for a promo reel, marketing video, faceless or animated explainer, service or offer promo, or ad video for Infintrix, Alpine ERP, ERPNext or their services. ElevenLabs makes the voice-over only. Claude builds every visual in HyperFrames (HTML to MP4) using the infintrix-brand skill. Works step by step and stops for the user's approval at each gate. Not for reels cut from client calls (see "Not for").
---

# Infintrix promo reels

Short vertical reels that sell an Infintrix service, offer or idea. The user's explicit instructions override this file.

**Who does what**
- **ElevenLabs: voice-over only.** No ElevenLabs images, video, music or brand kits.
- **Claude: all visuals.** Written as a HyperFrames composition (HTML, CSS, GSAP) and rendered to MP4.
- **`infintrix-brand` skill: all branding.** Logo, colors, type, the 50 degree slash device and voice. Load it before writing any script or frame.

**Not for:** reels cut from Fathom client-call recordings. Those use Awais's real voice only and have their own rules. Never put an AI voice on a real client call, and never mix call footage into these reels.

## Theme

Infintrix content is **light**, Alpine ERP content is **dark**, every time, unless the user explicitly asks otherwise for that request. See "Theme rule" in `infintrix-brand` / `alpine-erp-brand`.

## Brands: Infintrix or Alpine ERP

The same team makes content for **Infintrix Technologies** (default) and **Alpine ERP**. Ask which brand in the brief if it is not clear.

| | Infintrix | Alpine ERP |
|---|---|---|
| Brand skill | `infintrix-brand` | `alpine-erp-brand` |
| Site | infintrixtech.com | alpineerp.com (`fetch_site_assets.py --site https://alpineerp.com`; pages live under `/en/...` and `/ar/...`) |
| Visuals | `reference/reel-brand.css`, 50 degree slash device, product logos library | Build the tokens (Basalt, Snow, Summit Lime, Space Grotesk, Inter, JetBrains Mono) from `alpine-erp-brand`; no slash device, no `reel-brand.css`; logo only from the SVG in that skill |
| Contact details, offers, prices, proof | `infintrix-brand` and the live site | Only from the user or the live Alpine site. Never reuse Infintrix numbers, phone numbers, case studies or clients |

Everything else (gates, ElevenLabs for voice-over only, truth rules, language question) is identical for both brands. Where this file says `infintrix-brand`, read `alpine-erp-brand` for an Alpine reel.

## The golden rule: never finalize on your own

This skill works in gates. At every gate:
1. Show the work (text, frame image, audio take or preview video).
2. Give 2 or 3 concrete suggestions to make it better, with your honest pick. Point out weak spots. Do not only praise.
3. Stop and wait. Go on only after the user clearly says yes ("approved", "go", "next").

If the user asks for changes, make them and show the same gate again. Never skip a gate, even if the user seems in a hurry. Instead, offer to merge two gates into one message. Never post or publish a reel anywhere. The user does that.

Spending credits needs its own yes: before any ElevenLabs generation, state the voice, model, number of takes and estimated cost (use `estimate_only`).

## Website first: latest facts and real assets

infintrixtech.com is the source of truth. Old collateral, memory and this file can be out of date (for example, stats change). Every new reel starts here:

1. **Get the latest info.** Run `python3 scripts/fetch_site_assets.py reels/<slug>/assets/site --pages <relevant pages>`. Use `--sitemap` to list pages, then pass the service, offer, industry or case-study pages the reel is about. Read the `facts.md` it writes. If the script can't reach the site, use WebFetch on the same pages. Use only the stats, prices, offer names and results the site shows today. If the site and anything else disagree, the site wins; tell the user about the mismatch.
2. **Use the website's own visuals.** Prefer what the site already uses over anything new:
   - **Logo:** the site's `logo.svg` (same as `infintrix-brand/reference/logo-master.svg`). Never redraw or recolor.
   - **Client logos:** only the ones the site shows publicly (under `/images/clients-logos/`), for "trusted by" style beats. Show them as the site does, unchanged. No claims about a client beyond what the site says.
   - **Images:** page images, og images and case-study images from the site. A testimonial photo goes only with that person's testimonial, as on the site.
   - **Icons and SVGs:** the site's icons, favicon, inline SVGs and linked .svg files (saved under `svg/` and `icons/`). Reuse them for feature lists, steps and service beats so the reel matches the website.
**Product logos:** for ERPNext and other products, check `infintrix-brand/reference/logos/` first and use those files, even if the website has its own copy. The library is updated over time, so list the folder for each reel.

**SVG icons:** use SVG icons on screen for feature lists, steps, flow nodes, stats and the end card contact lines (website, phone), following "Icons" in `infintrix-brand`. List the chosen icons in the Gate 2 beat table and show them in the Gate 5 style frames.

3. **Only draw new graphics when the site has nothing that fits.** Then follow `infintrix-brand` (24 px grid icons, 2 px stroke, 50 degree diagonals).
4. **Check `manifest.json`** (page, alt text, local path) and pick assets per beat. List the chosen assets in the Gate 2 beat table ("On screen" column) so the user approves them too.

Never use assets from other websites, stock libraries or AI image tools unless the user asks.

## Gates

### Gate 1: Brief
Pin down, ask only what is missing:
- **Goal and CTA:** what the viewer should do (book a call at `/contact`, open an `/offers/...` page, follow).
- **Topic and hook angle:** one idea per reel.
- **Audience:** industry, region, role.
- **Platform and length:** 1080x1920. Default length 30 to 45 s. Look at the topic first: if it needs less (one quick tip, an offer price) or more (a process walk-through, a case study), suggest a length with a one-line reason and ask the user to confirm. Never change the length without a yes. Hard max 90 s.
- **Language:** always ask, every reel. Never assume. Offer the options in "Language" below.
- **Style direction:** pick one from `reference/styles.md` or suggest one.

Facts and numbers come only from the user or the live site (`facts.md` from the step above). `infintrix-blog-writer/reference/proof-points.md` is a backup only; check it against the site first. Never invent a figure, client name or result.

Show: a one-paragraph brief + 3 hook options. Wait.

### Gate 2: Script
Write the voice-over as a beat table:

| # | Time | Voice-over (spoken) | On screen (text + visual) |
|---|---|---|---|

- Hook in the first 2 seconds. One message. CTA in the last beat.
- About 2.5 spoken words per second. Count it and show the total time.
- On-screen text: max 6 to 8 words per beat. Not a copy of the voice-over.
- Voice rules from `infintrix-brand`: plain, specific, no "seamless", "revolutionary", "leverage", "cutting-edge", no exclamation marks, no emoji.

Show: the table, word count and time, and suggestions (cut lines, a stronger hook). Wait.

### Gate 3: Voice
1. Find 3 voices with `creative_list_voices` (pass `languages`; for promos try `use_cases: ["advertisement","social_media"]`). Show name, gender, accent and why each fits.
2. After the user picks (or says "your choice"), give a cost estimate with `creative_generate_speech` and `estimate_only: true`. Wait for a yes.
3. Generate with `generations_count: 2` and model `eleven_v4` (or `eleven_multilingual_v2` for Urdu if v4 sounds off). Pass the script text exactly as approved. Never generate twice to "retry": that charges again.
4. The user picks a take. Save it as `reels/<slug>/audio/vo.mp3`. If the MCP result gives no file you can download, use `scripts/elevenlabs_vo.py` (needs `ELEVENLABS_API_KEY`; see the script), or ask the user to download the chosen take and attach it.

Show: the takes and your pick with a reason (pace, clarity, tone). Wait.

### Gate 4: Timing and captions
Get word timings for the approved take so captions and cuts land on the words:
- Best: `scripts/elevenlabs_vo.py --timestamps` (ElevenLabs alignment).
- Else: `creative_transcribe_audio`, or HyperFrames' own `transcribe` command.

Save `reels/<slug>/audio/words.json`. Update the beat table times to the real audio. Show the new times only if a beat moved by more than 0.5 s. Otherwise just say timing is locked and continue.

### Gate 5: Style frames
Before building the full reel, make 3 still frames (hook, a middle beat, CTA) as HTML at 1080x1920 and screenshot them to PNG. Send the PNGs.

Show: the 3 frames + suggestions (contrast, text size, which motion you plan). Wait.

### Gate 6: Preview render
Build the full HyperFrames composition (see "Build"). Render a fast preview (lower quality or 540x960) and send it.

Show: the preview + a short list of what you would still tweak. Wait. Loop here until the user approves.

### Gate 7: Final render
Only after "approved" on the preview: render at 1080x1920, 30 fps, H.264 + AAC. Run the checks below, then send the MP4 plus a suggested post caption (max 3 lines + 3 to 5 hashtags) and a cover frame PNG. Still ask: "Anything to change before you post?"

## Build (HyperFrames)

HyperFrames turns an HTML page with timed elements into a deterministic MP4 through headless Chrome. Needs Node.js 22+ and FFmpeg.

1. **Load the HyperFrames skills first** and follow their composition contract (data attributes for timing, clips, tracks, media). Do not guess the attributes from memory:
   ```
   npx hyperframes init reels/<slug>   # also installs the HyperFrames agent skills
   ```
   Read the installed `hyperframes` / `hyperframes-core` skill files before writing HTML. If you already have them, `npx skills add heygen-com/hyperframes` refreshes them.
2. **Copy the brand tokens:** link `reference/reel-brand.css` into the composition. It holds the colors, fonts and slash device from `infintrix-brand`, sized for 1080x1920.
3. **Audio:** add `audio/vo.mp3` as the main audio track. The video length = voice-over length + about 0.8 s tail for the end card.
4. **Captions:** build word-by-word or phrase captions from `words.json`. Burned-in captions are on by default (most people watch muted).
5. **Loop:** `npx hyperframes lint`, then `npx hyperframes preview`, then `npx hyperframes render`. Fix every lint error before rendering.

### Brand rules for reels (from `infintrix-brand`, sized for vertical video)
- **Logo:** use `infintrix-brand/reference/logo-master.svg` or the mark SVG exactly. Never redraw, recolor, stretch or mirror. Reversed version on Deep Navy. Keep clear space. Show it small in the first 2 seconds (optional) and big on the end card.
- **Colors:** Deep Navy #0B1F3F backgrounds, Infintrix Blue #164A91 and Sky #3C80C2 accents, white text, blue-300 #8FBDEB for small text on navy. Gradient #1544A8 to #3D82C6 at most once per scene, never as a background.
- **Type:** Poppins 500/600 for headlines (never 700, never all caps), Inter for captions, JetBrains Mono for eyebrows as paths (`/erpnext-implementation`) and for numbers. Headlines 72 to 96 px, captions 48 to 56 px.
- **Graphic device:** one 50 degree slash per scene, leaning forward like "/". It can wipe in as the scene transition.
- **Safe area:** keep text and logo inside 90 px from the sides, 250 px from the top and 380 px from the bottom (platform buttons and captions sit there).
- **Motion:** clean and quick. Slide and wipe along the 50 degree angle, short fades, counters for real numbers. No bounce, no spins, no glitch effects, no emoji, no stock photos behind text.
- **End card:** full logo (reversed on dark), one-line CTA, the website www.infintrixtech.com and a phone number: **+1 (307) 400-9475 for English reels**, +92 332 6699016 for Urdu, Roman Urdu and all other reels (see "Contact details" in `infintrix-brand`). The voice-over language decides which one. Always show both, for at least 2 seconds. Add the exact page path only if the reel points to a specific page.

## Language
There is no default language. In Gate 1, ask which one to use and offer these:

| Option | Voice-over | Captions |
|---|---|---|
| English | English | English |
| Urdu + Roman Urdu captions | Urdu | Roman Urdu |
| Urdu + English captions | Urdu | English |
| Urdu + Urdu captions | Urdu | Urdu script |
| Roman Urdu mix (Hinglish-style) | Urdu with English tech words | Roman Urdu |
| Other | Any language ElevenLabs supports (e.g. Arabic, Spanish, German for Middle East / Europe audiences) | Same language or English |

How to write it:
- **Urdu voice-over:** ElevenLabs reads Urdu script far better than Roman Urdu. Always write the spoken text in Urdu script for the voice, even when the captions are Roman Urdu. Keep English tech words (ERPNext, invoice, inventory) in Latin letters.
- **Roman Urdu captions:** write them by hand from the approved script, not by sounding out the Urdu. Keep spelling simple and common (e.g. "hai", "kaise", "business").
- **Captions vs timing:** word timings come from the voice language. When captions are in a different script or language, time them per phrase (per beat), not word by word.
- **Voices:** pass the voice language to `creative_list_voices` (`languages: ["ur"]`, `["en"]`, `["ar"]`...). For Urdu, test `eleven_v3` / `eleven_multilingual_v2` if `eleven_v4` sounds off.
- **Fonts:** for Urdu script captions, add Noto Nastaliq Urdu (Google Fonts) next to the brand fonts. Brand fonts stay for everything in Latin letters.

## Checks before sending the final
- Every number and claim matches the live site (or the user's words), fetched for this reel.
- Logos, images, icons and SVGs come from the site where it has them; client logos only if the site shows them.
- Logo is the real SVG, not mirrored, reversed on dark, clear space kept.
- One slash device per scene at 50 degrees, gradient at most once per scene, Poppins only 500/600.
- All text inside the safe area and readable on a phone (watch the preview at phone size).
- Voice-over and captions match word for word. No cut-off words at start or end.
- Audio peaks below -1 dBFS, loudness around -14 LUFS for social.
- Length matches what the user confirmed in Gate 1. CTA visible for at least 2 seconds.
- File: MP4, H.264, AAC, 1080x1920, 30 fps.

## Files in this skill
- `reference/styles.md`: rotating style directions so reels do not all look the same.
- `reference/reel-brand.css`: brand tokens and helper classes for 1080x1920 compositions.
- `scripts/fetch_site_assets.py`: pulls the latest facts (`facts.md`) and the site's logos, images, icons and SVGs (`manifest.json`) from infintrixtech.com.
- `scripts/elevenlabs_vo.py`: makes the voice-over with ElevenLabs (with word timestamps) when the MCP tool is not available or does not give a downloadable file.

Work folder per reel: `reels/<slug>/` with `brief.md`, `script.md`, `audio/`, `frames/`, the HyperFrames project, and `out/`.
