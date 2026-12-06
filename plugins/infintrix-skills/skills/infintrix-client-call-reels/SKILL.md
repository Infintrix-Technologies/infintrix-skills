---
name: infintrix-client-call-reels
description: Make short vertical social reels from Infintrix (or Alpine ERP) client-call recordings (Fathom/Google Meet), using only the speakers' real voices. Pick the moment, jump-cut pauses and stutters, anonymise the client, add on-brand captions and graphics, run QA, and write the LinkedIn post. Use when asked for a reel, short or clip from a client meeting.
---

# Infintrix client-call reels

Turn a Fathom-recorded Google Meet call into a 60–120 s vertical reel (1080x1920, 30 fps, H.264 + AAC) for LinkedIn and Instagram. The goal is ERPNext leads: Awais should come across as a confident senior solution provider who asks the right question and then builds the fix. The user's explicit instructions override this file, **except the hard rules**.

## Theme

Infintrix content is **light**, Alpine ERP content is **dark**, every time, unless the user explicitly asks otherwise for that request. See "Theme rule" in `infintrix-brand` / `alpine-erp-brand`.

## Brands

Default is Infintrix. For a call that belongs to **Alpine ERP**, the hard rules and workflow are the same; the person's title and company line come from the user (never reuse "Awais / Infintrix Technologies"), and `render.py` is themed for Infintrix, so tell the user Alpine captions and graphics need the `alpine-erp-brand` tokens (Basalt, Snow, Summit Lime, Space Grotesk, Inter) applied before rendering.

## Hard rules (never break)
1. **Real voices only.** No AI voice, voice cloning, synthetic speech or new dialogue. Never change what anyone meant.
2. **Allowed edits only:**
   - cut pauses, fillers ("uh", "um"), repeats and false starts;
   - cut a speaker's own slip if the meaning stays the same;
   - move whole sentences into a different order only if the meaning stays the same, and tell the user you did.
3. **Anonymise clients completely:**
   - client and company names are never shown, put in captions or readable anywhere (write captions without them; cut lines that need them);
   - client profile pictures and logos are pixelated and heavily blurred until unrecognisable;
   - meeting codes are blurred;
   - on screen, clients are labelled only "Client";
   - never use screen-share footage that shows client files, emails or names.
4. **Awais's title is exactly "Awais" / "Infintrix Technologies".** No "Co-Founder" and no other job title. No "ERPNext implementation partner" line anywhere, end card included.
5. **Remove faint or overlapping voice fragments**, echoes and cross-talk (`cuts` / `mute`) without removing real dialogue.
6. **Room tone is never looped real audio** (it can carry speech). `build_audio.py` makes random-phase noise shaped to the call's quiet frames and fills Meet's digital-silence gaps with it.
7. **Remind the user to get the client's consent before posting.** Every delivery ends with this reminder.

## Setup (once per machine)
- Python 3.10+ with `pip install numpy scipy pillow sherpa-onnx` and ffmpeg on PATH (or `pip install imageio-ffmpeg`, or set `FFMPEG`).
- Models: `python3 scripts/transcribe.py --download-model` (Parakeet, from the k2-fsa sherpa-onnx GitHub releases; Hugging Face is often blocked). Add `--lang ur` for Whisper turbo.
- Fonts and logo come from the `infintrix-brand` skill (`infintrix-brand/scripts/brand_assets.py fonts` downloads Poppins, Inter and JetBrains Mono once).
- Optional: `tesseract` for OCR in QA.

## Work folder
One folder per reel: `reel.json` (the whole edit, see `reference/reel-config.md`, start from `reference/reel.example.json`), `in/` (downloaded clips), `build/` (everything the scripts write). The final file is `Infintrix_<Topic>_Reel.mp4` in the folder.

## Pipeline
1. **Find the meeting** with the Fathom MCP: `list_meetings` / `search_meetings`, then `get_meeting_transcript` (or `get_recording_by_url` if the user pastes a link). Suggest 1–3 moments with a clear story: client problem → Awais's question or insight → solution → process or client reaction. For each, give the exact time range for the user to download from Fathom (add 20 s either side). Warn that Fathom timestamps can be 0–20 s off from the downloaded file and its speaker labels can be wrong. Put the clips in `in/` and list them under `sources`.
2. **Transcribe:** `scripts/transcribe.py WORK --all`. English uses Parakeet TDT 0.6B v2 int8 with word timestamps (24 s windows, 22 s step, overlaps de-duplicated). Urdu / Roman Urdu: set `"language": "ur"` (Whisper turbo int8, short chunks, 14 tokens/s cap; timestamps approximate).
3. **Check who is speaking from the video**, not the transcript: `scripts/qa.py sheet in/c1.mp4 --start 120 --end 135 --every 0.5` and read the frames. The Meet speaking ring / tile highlight shows the speaker. Note when Awais's camera is visible and when a screen share hides it (`camera.available`). Find the camera tile box and the avatar/name/meeting-code boxes to blur (`grid`).
4. **Write the edit list** in `reel.json` `pieces` (reel order): `src`, `start` (first word), `end` (start of the next word) or `end_after`, `speaker` (`A` = Awais, anything else = a client), `gap`, `text` (exactly what is said after the allowed edits) and optional `caption`, `cuts`, `mute`, `override`. Then `scripts/build_audio.py WORK`. It snaps every cut to the quietest point (never inside a word), keeps real audio in pauses under 0.40 s, keeps 0.11 s each side of longer pauses, uses 20 ms crossfades, decodes whole files, asserts every piece is inside its file, and maps reel ↔ source time by piece id. It warns when a word starts right before a cut. Audio chain: expander (−14 dB below −46 dB, 90 ms hold) → highpass 80 → afftdn → compressor → loudnorm I=−15.
5. **Verify (must pass before rendering):** `scripts/verify.py WORK`. It re-transcribes every piece with 3 s of context and every join across the join, and diffs against `text`. Investigate every missing or extra word: a clipped word, a stutter left in, or a fragment of the next speaker. Fix with `cuts`, `mute`, `override` or a different `end`, then rebuild. A difference you listened to and judged a harmless recogniser mis-hearing goes in `verify_ok` with a reason.
6. **Camera:** when Awais has a camera tile, his real face is used (`camera.tile`, cropped, Lanczos upscale + unsharp mask, shown medium-sized because Meet tiles are low-res). While a client speaks, a small "Awais · listening" card shows his live tile. Where the camera is hidden, the layout falls back to graphics. **Lip sync:** `scripts/qa.py lipsync WORK --piece N` makes a frame strip around a clean speech onset with voice markers. Shift `camera.av_offset` only for a clear lag, and tell the user it was checked by eye. Tip for the user: pin Awais's camera tile big in Meet for sharper footage next time.
7. **Design** the chapters, graphics, intro and outro in `reel.json` (see Design). Theme: a different one from the last row of `reference/theme-log.md` unless the user names one (`render.py --list-themes`).
8. **Render:** `scripts/render.py WORK --preview 2 10 25 ...` (a frame from the intro, each chapter and the outro), open `build/preview/sheet.jpg` and the frames, and fix anything off. Then one full render: `scripts/render.py WORK --log`. Use `--fast` only for drafts.
9. **Final QA:** `scripts/qa.py check WORK` must pass, and look at `build/qa/sheet.jpg`. Checklist in `reference/qa-checklist.md`.
10. **Deliver:** the MP4 (`Infintrix_<Topic>_Reel.mp4`), a LinkedIn post from `reference/linkedin-post.md`, the QA summary, any re-ordered sentences, and the consent reminder. After the user approves, commit the new `reference/theme-log.md` row to the infintrix-skills repo (the installed copy is replaced on update).

## Design: brand base + rotating themes
Follow `infintrix-brand/SKILL.md`; `render.py` gets the logo, fonts and colours from `infintrix-brand/scripts/brand_assets.py`, so they are never copied or redrawn here.
- The real logo (geometry read from `logo-master.svg`); reversed on dark, full colour on light.
- Headlines Poppins 500/600 (never 700), sentence case, no all caps. Body/UI Inter. Chapter eyebrows in JetBrains Mono as paths (`/01-the-problem`, `/02-the-question`).
- Brand colours only; status colours never used as decoration. One 50° slash device per layout.
- Voice: no hype words, no exclamation marks, no emoji. Graphic text is short and says only what was said.
- End card on Deep Navy in every theme: reversed logo, "Awais / Infintrix Technologies", DM "ERP", infintrixtech.com.

Themes (details in `reference/design-themes.md`): **navy-slash**, **mist-paper**, **bracket-frame**, **blueprint**.

Every theme has:
- word-by-word captions, 2 lines max, in y 1400–1600 (clear of the Instagram UI);
- a speaker pill ("Awais" / "Client");
- a progress bar and numbered chapters;
- drawn icons and graphics that appear on the spoken word;
- alternating 1.0 / 1.12 punch-in on face shots to hide jump cuts;
- a 3 s hook intro built from the client's real words;
- the anonymised Meet grid as proof that it's a real client call.

## Lessons learned (each was a real mistake)
- The room-tone loop contained speech → room tone is synthetic noise shaped to quiet frames, never looped audio.
- Decoding a partial audio range cut off the last words → decode whole files and assert pieces fit.
- Shortening pauses dropped quiet consonants → keep 0.11 s each side of long pauses, keep pauses under 0.40 s.
- Pocketsphinx alignment was unreliable on this accent → use Parakeet word timestamps.
- Captions drifted up to 0.58 s → caption words come from Parakeet times per piece, and QA fails over 0.35 s.
- Poppins has no arrow glyphs → arrows (`→`, `->`) are drawn, not typed.
- Punctuation wrapped onto a new line → stand-alone punctuation is glued to the previous word.
- Beat/chapter-boundary lookups crashed → every graphic's word is resolved before rendering, with a clear error.
- A story contradicted itself → drop lines that contradict each other, even if each is true on its own.
- A stray "yes" from another speaker sat at a piece end → listen to piece ends; `mute` or move `end`, and verify catches extra words.

## Working with the other Infintrix skills
- **infintrix-brand:** all visual rules and `brand_assets.py` (logo, fonts, colours).
- **infintrix-blog-writer:** if the post links anywhere, use only pages from its `reference/site-map.md`. Never quote numbers that weren't said in the call; for case-study numbers use its `proof-points.md`.
- **infintrix-case-studies:** if the call becomes a published case study, the reel can point to it once it is live. Don't use reel material in a case study without the same client consent.
