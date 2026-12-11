# goated-gigs

Find fresh, well-paid internships in India without opening 20 tabs.

It pulls listings from public job sources at once, keeps the ones that fit your roles,
converts every stipend to ₹/month, and ranks them. Use it with
[Claude Code](https://claude.com/claude-code) and Claude also reads your saved
LinkedIn/X hiring posts, checks every role by hand (closed form? fake company? fee to
"intern"?), and hands you a short final list.

## Sources

| Source | What it pulls |
|---|---|
| [Astra](https://useastra.in) | Internship listings, read one by one (its list pages only show 12) |
| [Unstop](https://unstop.com) | Open internships, by search term |
| [InternDoor](https://interndoor.com) | Its full internship feed |
| [HireHire](https://hirehire.in) | Its full job feed |
| [Clera](https://www.getclera.com) | Jobs in India, by search term |
| [YC Work at a Startup](https://www.ycombinator.com/jobs) | YC startups hiring in India, plus internships |
| [Bangalore Startup Map](https://www.bangalorestartupmap.com) | Open roles at ~1,000 Bangalore companies |
| [Gurgaon Startup Map](https://gurgaonstartupmap.com) | Newest 100 roles in Gurugram |
| Company careers pages | Greenhouse, Lever, Ashby, Keka, Workable and SmartRecruiters boards (seed list in `seeds/ats_boards.json`, plus your own) |
| LinkedIn job search | Public, logged-out search for the last 7 days |
| Your saved posts (with Claude) | Hiring posts you saved on LinkedIn and X |
| Your own sources (with Claude) | Any site, group or list you tell Claude about |

No login is used for any of the automatic sources.

## Use it with Claude Code (recommended)

```bash
git clone https://github.com/Peeyush237/goated-gigs
cd goated-gigs
claude
```

Then say: **"find me internships"**. Claude asks a few questions (roles, minimum
stipend, cities, companies you've applied to, other sources you use), runs everything,
and writes `my/final_internships_<date>.md`.

To read your saved LinkedIn/X posts, Claude needs a browser tool such as
[Claude in Chrome](https://claude.com/chrome). You log in yourself; Claude only reads.

### Use the skill from any folder

The workflow is a Claude Code skill in `.claude/skills/internship-hunt/`. To use it
outside this repo, copy it to your personal skills folder:

```bash
mkdir -p ~/.claude/skills && cp -r .claude/skills/internship-hunt ~/.claude/skills/
```

Now "find me internships" works in any Claude Code session. If the repo isn't on your
machine, the skill clones it to `~/goated-gigs` first.

Other AI agents (Codex, Cursor, Gemini CLI…): point them at `AGENTS.md`.

## Use it without AI

Needs Python 3.9+.

```bash
pip install -r requirements.txt
cp config.example.json config.json   # then edit it
python -m hunt.run                   # 15-30 min; add --skip linkedin for ~5 min
```

Open `out/<date>/shortlist.md`. It has three tables: pays above your bar; only the
site's estimate is above your bar; new roles with no stipend listed. Everything that
matched is in `out/<date>/all.csv`. Run it again another day and new roles are marked
**NEW**.

Other options:

```bash
python -m hunt.run --only astra,unstop      # just these sources
python -m hunt.run --skip linkedin          # all but these
python -m hunt.run --analyze-only           # re-filter the last pull after editing config
```

## Config (`config.json`)

| Key | What it does |
|---|---|
| `min_monthly_stipend` | Your bar in ₹/month (default 25000). The top of a range counts. |
| `role_fit` | Kinds of roles you want, each a regex on the job title. First one is shown first. |
| `role_exclude` | Titles to always drop (sales, HR, tutor…). Trim it if it blocks your field. |
| `exclude_locations` | Locations to drop (regex). |
| `applied_companies` | Companies you've applied to; marked "(already applied)". |
| `watch_companies` | Domains you care about, e.g. `"acme.ai"`; their careers board is guessed. |
| `extra_ats_boards` | Careers boards to add, e.g. `{"ats": "lever", "slug": "acme", "company": "Acme"}`. |
| `extra_sources` | Your own sources, for Claude to check by hand. |
| `linkedin_keywords`, `linkedin_days` | LinkedIn search words, and how many days back. |
| `linkedin_max_minutes` | Time limit for LinkedIn (default 20). It also stops if it gets blocked 3 times in a row. |
| `unstop_queries`, `clera_queries`, `yc_pages` | Search words / pages for those sites. |
| `astra_scan_back` | How many recent Astra listings to read (default 300). |
| `crawl_bangalore_map` | Set `false` to skip the ~1,000-page Bangalore crawl. |

## Things to know

- **Check before you apply.** The list is raw. Some forms close early, some
  "internships" charge a fee, some companies barely exist. Claude checks these for
  you; without Claude, open each link yourself.
- **LinkedIn is slow on purpose.** It blocks fast requests, so the code waits between
  pages. If it gets blocked, it skips and moves on.
- **Sites change.** If a source prints `FAILED` or `down`, the others still run.
  Fixes welcome: one file per source in `hunt/sources/`.
- Your config, results and final lists (`config.json`, `data/`, `out/`, `my/`) are
  git-ignored, so they never get committed.

## Add a source

See "Adding a source" in [CLAUDE.md](CLAUDE.md). It's one Python file with a
`fetch(cfg)` function. PRs welcome.

## License

MIT
