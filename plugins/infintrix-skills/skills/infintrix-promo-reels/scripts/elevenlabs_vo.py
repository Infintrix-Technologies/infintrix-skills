#!/usr/bin/env python3
"""Make a reel voice-over with ElevenLabs (voice only) and optional word timings.

Use this when the ElevenLabs MCP tool is not available, or when its result has
no file you can download. Run it only after the user approved the script,
the voice and the cost (Gate 3 in SKILL.md). Every run spends credits.

Needs: ELEVENLABS_API_KEY in the environment (never paste it into chat or a repo file).

Examples:
  python3 elevenlabs_vo.py voices --search "confident narrator"
  python3 elevenlabs_vo.py speak --voice VOICE_ID --text-file reels/x/vo.txt \
      --out reels/x/audio/vo.mp3 --timestamps
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.elevenlabs.io"


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        sys.exit("MISSING_KEY: set ELEVENLABS_API_KEY (ElevenLabs > Profile > API keys).")
    return k


def call(method, path, body=None, query=None):
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "xi-api-key": key(),
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:500]}")


def cmd_voices(a):
    q = {"page_size": a.limit}
    if a.search:
        q["search"] = a.search
    res = call("GET", "/v2/voices", query=q)
    for v in res.get("voices", []):
        labels = v.get("labels") or {}
        print(f"{v['voice_id']}\t{v.get('name')}\t"
              f"{labels.get('gender', '')} {labels.get('accent', '')} {labels.get('age', '')}\t"
              f"{(labels.get('description') or labels.get('use_case') or '')}")


def words_from_alignment(al):
    """Turn character timings into word timings: [{word, start, end}]."""
    chars = al.get("characters", [])
    starts = al.get("character_start_times_seconds", [])
    ends = al.get("character_end_times_seconds", [])
    words, cur, s, e = [], "", None, None
    for ch, cs, ce in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"word": cur, "start": round(s, 3), "end": round(e, 3)})
            cur, s, e = "", None, None
            continue
        if not cur:
            s = cs
        cur += ch
        e = ce
    if cur:
        words.append({"word": cur, "start": round(s, 3), "end": round(e, 3)})
    return words


def cmd_speak(a):
    text = open(a.text_file, encoding="utf-8").read().strip() if a.text_file else a.text
    if not text:
        sys.exit("No text. Use --text or --text-file.")
    body = {
        "text": text,
        "model_id": a.model,
        "voice_settings": {"stability": a.stability, "similarity_boost": 0.75,
                           "style": a.style, "use_speaker_boost": True},
    }
    q = {"output_format": "mp3_44100_192"}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.timestamps:
        res = call("POST", f"/v1/text-to-speech/{a.voice}/with-timestamps", body, q)
        with open(a.out, "wb") as f:
            f.write(base64.b64decode(res["audio_base64"]))
        al = res.get("normalized_alignment") or res.get("alignment") or {}
        words = words_from_alignment(al)
        wpath = os.path.join(os.path.dirname(os.path.abspath(a.out)), "words.json")
        with open(wpath, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False, indent=1)
        dur = words[-1]["end"] if words else 0
        print(f"OK audio={a.out} words={wpath} count={len(words)} duration~{dur:.2f}s")
    else:
        url = f"{API}/v1/text-to-speech/{a.voice}?" + urllib.parse.urlencode(q)
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"xi-api-key": key(), "Content-Type": "application/json",
                                              "Accept": "audio/mpeg"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r, open(a.out, "wb") as f:
                f.write(r.read())
        except urllib.error.HTTPError as e:
            sys.exit(f"HTTP {e.code}: {e.read().decode()[:500]}")
        print(f"OK audio={a.out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("voices", help="list voices in the account")
    v.add_argument("--search")
    v.add_argument("--limit", type=int, default=25)
    v.set_defaults(func=cmd_voices)

    s = sub.add_parser("speak", help="generate the voice-over (spends credits)")
    s.add_argument("--voice", required=True, help="voice_id")
    s.add_argument("--text")
    s.add_argument("--text-file")
    s.add_argument("--out", required=True)
    s.add_argument("--model", default="eleven_multilingual_v2",
                   help="e.g. eleven_multilingual_v2, eleven_v3, eleven_turbo_v2_5")
    s.add_argument("--stability", type=float, default=0.45)
    s.add_argument("--style", type=float, default=0.25)
    s.add_argument("--timestamps", action="store_true", help="also write words.json next to the audio")
    s.set_defaults(func=cmd_speak)

    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
