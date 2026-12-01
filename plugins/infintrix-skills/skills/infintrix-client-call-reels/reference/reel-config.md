# reel.json

One file holds the whole edit. Times are **seconds in the downloaded source file** (not Fathom's timestamps) unless noted. Copy `reel.example.json` to start.

| Key | What it is |
|---|---|
| `topic` | Short topic; the output is `Infintrix_<Topic>_Reel.mp4` |
| `theme` | `auto` (different from the last reel in `theme-log.md`) or `navy-slash`, `mist-paper`, `bracket-frame`, `blueprint` |
| `language` | `en` (Parakeet) or `ur` (Whisper turbo) |
| `sources` | `{"c1": "in/c1.mp4", ...}` downloaded clips |
| `client_names` | Every client person and company name heard or seen. Never shown; QA fails if any appears in drawn text or OCR |
| `pieces` | The edit list in **reel order** (see below) |
| `chapters` | `[{title, slug?, pieces: [ids], layout}]`, layout `client` / `face` / `board` / `steps`. Eyebrow becomes `/01-<slug>` |
| `graphics` | Word-timed graphics (see below) |
| `intro` | `{seconds: 3.2, lines: [client's real words, 2-3 short lines], question}` (last line gets the highlight) |
| `outro` | `{seconds: 4.4, lines: [2 lines], face_piece: id}` (end card on Deep Navy) |
| `camera` | `{tile: [x,y,w,h], available: {"c1": [[t0,t1], ...]}, av_offset: 0.0}`: Awais's camera tile and when it is visible (not during screen share) |
| `grid` | `{frame: {src, t}} or {image}`, plus `blur: [[x0,y0,x1,y1]]` (names, meeting code, logos), `client_avatars: [[cx,cy,r]]` (pixelated + blurred), `awais_avatar: [cx,cy,r]` |
| `audio` | Optional overrides: `expander_threshold_db` -46, `expander_depth_db` 14, `expander_hold_s` 0.09, `short_gap_s` 0.40, `pause_pad_s` 0.11, `crossfade_s` 0.02, `loudnorm_i` -15, `music_duck` 0.1 |
| `music` | `{bpm: 120, seed: 7}` |
| `roomtone_source` | Source key to take the room-tone spectrum from (default: first piece's) |
| `verify_ok` | Recogniser mis-hearings checked by ear: `[{piece, want, got, why}]` |
| `allow_cut_in_word` | Only after listening: lets a cut sit within 0.12 s of a word start |

## Pieces
```json
{"src": "c1", "start": 141.20, "end": 149.68, "speaker": "A", "gap": 0.35,
 "text": "I have one quick question here. There are always a unique serial number on each item.",
 "caption": "I have one quick question here. There is a unique serial number on each item.",
 "cuts": [[188.95, 190.36]], "mute": [[192.40, 192.62]], "override": [141.0, 149.5]}
```
- `start`: start time of the piece's first word (from `build/<src>_words.json`). `end`: start of the first word **after** the piece. Use `end_after` (end of the last word) only when nothing follows.
- `speaker`: `A` = Awais. Any other letter = a client (shown as "Client").
- `gap`: room tone before the piece (default 0.25 s; 0 for the first).
- `text`: exactly what is heard after the edits (verify diffs against it). `caption`: what is shown, if it should read cleaner (same words and meaning; drop repeats, fix the recogniser's punctuation). Never put a client name in either.
- `cuts`: remove a slip, repeat or false start inside the piece (snapped to energy dips). `mute`: replace a stray fragment (cross-talk, echo, another speaker's "yes") with room tone without moving time.
- `override`: exact `[a, b]` bounds when the automatic snap is wrong.
- Re-ordering sentences is allowed only when the meaning stays the same; tell the user.

## Graphics
Each graphic appears on a spoken word: `piece` + `word` (prefix match, `n` = which occurrence).
| kind | fields | looks like |
|---|---|---|
| `pill` | `text` | rounded label |
| `check` / `cross` | `text` | drawn tick / cross + text row (lists build up in `board` layouts) |
| `stat` | `text`, `label` | big Poppins figure + mono label. Only numbers that were said |
| `icon` | `icon` (`barcode`, `chip`, `doc`, `box`, `check`, `cross`, `arrow`, `person`), `text`, `size` | line icon + mono caption |
| `quote` | `text` | client's words, verbatim |
| `steps` | `items: [{text, piece, word}]` | numbered timeline for a `steps` chapter |
Arrows in any text (`→` or `->`) are drawn. Keep graphic text short and only what was said.
