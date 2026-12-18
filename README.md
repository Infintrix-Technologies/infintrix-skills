# Infintrix Skills

Shared Claude skills for the Infintrix Technologies team.

## Install (Claude Code)

```
/plugin marketplace add Infintrix-Technologies/infintrix-skills
/plugin install infintrix-skills@infintrix-skills
```

## Skills

Both brands are served by this one plugin. Brand skills: `infintrix-brand`, `alpine-erp-brand`. Reels, founder reels and posts work for either brand (they ask which one). Only the items marked Infintrix-only are tied to the headless site and the ERPNext CMS at erp.infintrixtech.com.

| Skill | What it does |
|---|---|
| `infintrix-brand` | Brand guidelines (logo, color, type, voice, UI, plus a growing library of product logos) applied whenever Claude designs or writes for Infintrix |
| `infintrix-blog-writer` | Both brands: LinkedIn, social and guest posts. Infintrix-only: blog articles published to erp.infintrixtech.com. Writes promotional blog articles, LinkedIn posts and guest posts that link back to real infintrixtech.com pages, renders an on-brand cover image, and publishes articles as Markdown drafts to the Blog Post doctype on erp.infintrixtech.com with meta title/description, keywords and the `custom_meta` tag table filled |
| `infintrix-client-call-reels` | Turns a Fathom-recorded client call into a 60–120 s vertical reel for LinkedIn and Instagram: real voices only, jump-cut pauses, anonymised client, on-brand captions and graphics in four rotating themes, automated QA, and the LinkedIn post |
| `infintrix-case-studies` | Infintrix only. Writes and manages case studies in the Case Study doctype on erp.infintrixtech.com (metrics table, hero image, publish/unpublish), which the Next.js site reads over the API |
| `alpine-erp-brand` | Alpine ERP brand guidelines (logo, color, type, voice, UI) applied whenever Claude designs or writes for Alpine ERP. Moved here from the deprecated `alpineerp/alpine-skills` repo |
| `infintrix-promo-reels` | Both brands. Makes short vertical promo reels: ElevenLabs for the voice-over only, all visuals built by Claude in HyperFrames with `infintrix-brand`. Stops for approval at every step (brief, script, voice, style frames, preview, final) |
| `infintrix-proposal-writer` | Infintrix only. Writes client proposals (ERPNext implementation, support and maintenance, development) as a markdown draft for approval first, then builds the branded PDF and an editable Word file from the approved markdown with `infintrix-brand` |

`infintrix-founder-reels` writes Muqeet's talking-head scripts with shot list and recording guide, calculates years from the start dates, and edits the raw footage into a 9:16 reel.

## Moving from alpine-skills

`alpineerp/alpine-skills` is deprecated. Uninstall it and use this repo:

```
/plugin uninstall alpine-skills@alpine-skills
/plugin marketplace remove alpine-skills
/plugin marketplace add Infintrix-Technologies/infintrix-skills
/plugin install infintrix-skills@infintrix-skills
```

## Adding a skill

Create `plugins/infintrix-skills/skills/<name>/SKILL.md`, bump `version` in `plugin.json`, push, then teammates run `/plugin marketplace update infintrix-skills`.

## infintrix-blog-writer setup

Publishing needs an ERPNext API key and secret for erp.infintrixtech.com (User → Settings → API Access → Generate Keys). Save them once as environment variables:

```
python3 plugins/infintrix-skills/skills/infintrix-blog-writer/scripts/erp_blog.py setup
```

Reels need Python 3.10+ with `pip install -r plugins/infintrix-skills/skills/infintrix-client-call-reels/scripts/requirements.txt` and ffmpeg; the speech model downloads on first use (`transcribe.py --download-model`).

Cover images need Google Chrome or Chromium (headless) and network access for Google Fonts. Case studies use the same credentials; the API user also needs read/write/create on the Case Study doctype (e.g. Website Manager role).

This writes `~/.config/infintrix/erp.env` (chmod 600) and sources it from your shell profile. Refresh the page map when the site changes:

```
python3 plugins/infintrix-skills/skills/infintrix-blog-writer/scripts/refresh_site_map.py
```

## infintrix-proposal-writer setup

Needs pandoc, Google Chrome or Chromium, and `pip install python-docx beautifulsoup4 pillow`. Branding (logo, Geist fonts) comes from the sibling `infintrix-brand` skill. Build an approved draft with:

```bash
python3 plugins/infintrix-skills/skills/infintrix-proposal-writer/scripts/build_proposal.py "ERPNext Support Proposal - Client.md"
```

## infintrix-promo-reels setup

Needs Node.js 22+ and FFmpeg for HyperFrames (`npx hyperframes init` installs its agent skills). Voice-over uses the ElevenLabs connector; the fallback script needs `ELEVENLABS_API_KEY` set as an environment variable. Not for client-call reels, which use Awais's real voice only.
