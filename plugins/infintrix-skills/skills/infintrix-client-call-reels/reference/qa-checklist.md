# QA checklist

`scripts/qa.py check WORK` covers the automated checks. Then look at `build/qa/sheet.jpg` and the key preview frames yourself. Deliver only when all of this holds.

## Before rendering
- [ ] Speakers confirmed from the Meet video (speaking ring / tile highlight), not from the transcript labels.
- [ ] `build_audio.py` reports no cut inside a word; every piece is inside its file.
- [ ] `verify.py` passes. Every difference was listened to: no clipped word, no stutter left in, no fragment of the next speaker. Harmless mis-hearings are recorded in `verify_ok` with a reason.
- [ ] Story holds together: client problem → Awais's question or insight → solution → process or client reaction, with no lines that contradict each other.
- [ ] Any re-ordered sentences keep their meaning, and you will tell the user about them.
- [ ] Lip sync checked by eye with `qa.py lipsync` (shift `av_offset` only for a clear lag).

## Automated (`qa.py check`)
- [ ] 1080x1920, 30 fps, H.264 + AAC, duration over 60 s (ideally up to 120 s).
- [ ] Final mix re-transcribed matches the script.
- [ ] Caption sync: median word offset under 0.10 s, none over 0.35 s.
- [ ] No speech in the intro or outro.
- [ ] No digital-silence dropouts in the dialogue.
- [ ] No client name, "Co-Founder", job title or partner tagline in any drawn text (and OCR'd frames, if tesseract is installed).
- [ ] Intro hook lines are verbatim phrases from the call.
- [ ] Natural ending: the last word is complete and the audio is quiet at the cut.

## By eye (contact sheet + previews)
- [ ] No client face, logo, name, email, file or meeting code readable anywhere, including the Meet grid and any screen share.
- [ ] Clients labelled only "Client". Awais only as "Awais" / "Infintrix Technologies".
- [ ] Logo is the brand logo (reversed on dark), with clear space. Captions don't collide with graphics or the slash device.
- [ ] Headlines sentence case, Poppins 500/600. No emoji, exclamation marks or hype words.
- [ ] End card: Deep Navy, "Awais" / "Infintrix Technologies", DM "ERP", infintrixtech.com.

## Delivery
- [ ] File named `Infintrix_<Topic>_Reel.mp4`.
- [ ] LinkedIn post written (`linkedin-post.md`).
- [ ] Consent reminder given: the client must agree before the reel is posted.
- [ ] Theme logged (`render.py --log`), and the `theme-log.md` row committed to the infintrix-skills repo.
