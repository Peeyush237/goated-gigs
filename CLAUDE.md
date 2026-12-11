# CLAUDE.md

This repo finds internships. When the user asks you to find internships, refresh
their list, or anything like that, follow the skill at
[.claude/skills/internship-hunt/SKILL.md](.claude/skills/internship-hunt/SKILL.md).
It has the full workflow: ask the user a few questions, run the pull, read their saved
posts, check every role, and write the final list.

## First thing every time

Ask the user if they have **any other sources** you should check: job sites, careers
pages, Telegram or WhatsApp groups, newsletters, sheets, or X/LinkedIn accounts that
post openings. Add them to `extra_sources` in `config.json`, and check them by hand
while the pull runs.

## Layout

- `hunt/run.py`: runs every source in parallel, then the filter. `python -m hunt.run --help`.
- `hunt/sources/*.py`: one file per source. Each has `fetch(cfg) -> list[dict]`.
- `hunt/analyze.py`: filters by role, location and stipend, and marks new roles.
- `seeds/ats_boards.json`: company careers boards we already know.
- `config.example.json`: copy to `config.json` (git-ignored) for the user's settings.
- `data/` (raw pulls, `seen.json`), `out/` (shortlists) and `my/` (final lists) are
  git-ignored. They hold the user's own results.

## Adding a source

1. Create `hunt/sources/<name>.py` with `fetch(cfg)` returning dicts with `source,
   company, title, location, link, posted, stipend`. Optional keys: `salary_min`,
   `salary_max`, `salary_unit` ("month"/"year"), `currency`, `is_intern`,
   `estimate`, `desc`.
2. Add `<name>` to `ALL` in `hunt/sources/__init__.py`.
3. Prefer a site's public JSON (API, feed, or the data embedded in the page) over
   scraping HTML. Use `common.get()`, which retries and backs off on 429s. Add a pause
   between requests. Don't use logins or cookies.
4. Run `python -m hunt.run --only <name>` and check the output.

## Rules

- Never enter passwords or codes. The user logs in to any site themselves.
- Never apply or send messages for the user without their OK on the exact text.
- Keep requests polite (low thread counts, pauses). Stop a source that returns 429s.
- Talk in plain language.
