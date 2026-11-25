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

## Adding a skill

Create `plugins/infintrix-skills/skills/<name>/SKILL.md`, bump `version` in `plugin.json`, push, then teammates run `/plugin marketplace update infintrix-skills`.
