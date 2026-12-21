# Assay

GitHub tools and AI skills, checked before they are recommended.

**[Open the site](https://cazzidy007.github.io/assay/)**

Most "top 50 skills" lists rank by stars, and stars can be bought. Assay starts from the other end: everything is rejected unless it passes. Gold bars passed, copper is on watch, and lead was turned away, each with the reason.

- **Business:** finance, accounting, strategy, negotiation, marketing, operations, plus a pharma shelf
- **General:** thinking, writing, career, documents, research
- **Content:** video, design, building software with AI

## What it takes to pass

1. **Someone real made it.** Who built it, for how long, and who else helps.
2. **It is alive and licensed.** No license, no update in six months, or under 60 days old means it cannot pass.
3. **It was tried, or read.** *Tested* means it was run on a real task. Everything else says *Read, not run*.
4. **It does a job you can name.** Interesting is not enough.

Each section holds at most 10 passes, and pharma at most 5, so a new one has to beat an old one. At most three pass in a week.

## How it stays current

- **Every morning** a GitHub Action refreshes when each project was last updated, flags any that went quiet, and collects new candidates in `data/candidates.json`. Candidates never appear on the site by themselves.
- **Every day** Claude takes a few candidates through the checks and writes the verdicts into `site/picks.json`.
- `tests/` holds the rules. A change that breaks one does not go live.

## Good to know

The checking and write-ups are done by Claude, an AI made by Anthropic, and some of the listed tools are Anthropic's own. Verdicts are opinions on the day they were written. A skill runs with your permissions, so read it before you add it.

Think a verdict is wrong? Open an issue with what you found.
