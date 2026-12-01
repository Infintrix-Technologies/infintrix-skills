# Infintrix Skills

Shared Claude skills for the Infintrix Technologies team.

## Install (Claude Code)

```
/plugin marketplace add Infintrix-Technologies/infintrix-skills
/plugin install infintrix-skills@infintrix-skills
```

## Skills

| Skill | What it does |
|---|---|
| `infintrix-brand` | Brand guidelines (logo, color, type, voice, UI) applied whenever Claude designs or writes for Infintrix |
| `infintrix-blog-writer` | Writes promotional blog articles, LinkedIn posts and guest posts that link back to real infintrixtech.com pages, and publishes articles as Markdown drafts to the Blog Post doctype on erp.infintrixtech.com |

## Adding a skill

Create `plugins/infintrix-skills/skills/<name>/SKILL.md`, bump `version` in `plugin.json`, push, then teammates run `/plugin marketplace update infintrix-skills`.

## infintrix-blog-writer setup

Publishing needs an ERPNext API key and secret for erp.infintrixtech.com (User → Settings → API Access → Generate Keys). Save them once as environment variables:

```
python3 plugins/infintrix-skills/skills/infintrix-blog-writer/scripts/erp_blog.py setup
```

This writes `~/.config/infintrix/erp.env` (chmod 600) and sources it from your shell profile. Refresh the page map when the site changes:

```
python3 plugins/infintrix-skills/skills/infintrix-blog-writer/scripts/refresh_site_map.py
```
