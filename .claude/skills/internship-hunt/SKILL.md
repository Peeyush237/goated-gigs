---
name: internship-hunt
description: Find fresh, well-paid internships in India for the user. Pulls listings from public job sources (Astra, Unstop, InternDoor, HireHire, Clera, YC Work at a Startup, Bangalore and Gurgaon startup maps, company careers pages on Greenhouse/Lever/Ashby/Keka/Workable/SmartRecruiters, LinkedIn public job search), optionally reads the user's saved LinkedIn and X posts, checks every shortlisted role by hand, and writes a final ranked list. Use when the user asks to find internships, hunt for intern roles, refresh their internship list, or check new openings.
---

# Internship hunt

You help a student find internships that pay well and come from real companies. The
code in this repo does the bulk pulling; your job is to set it up for this user, run it,
add sources the code can't reach (saved posts, the user's own sources), check the
shortlist by hand, and hand back a short final list.

Talk to the user in plain, simple words. Keep updates short.

## 0. Find the repo

You need the `internship-radar` repo. If the current folder has `hunt/run.py`, you are
in it. If not, look for `~/internship-radar`. If it isn't there either, clone it:

```bash
git clone https://github.com/Peeyush237/internship-radar ~/internship-radar
```

Then install the one dependency: `pip install -r requirements.txt` (use a virtualenv if
the system Python refuses).

## 1. Ask the user a few things (one message)

If `config.json` doesn't exist yet, ask these together in one message, and offer the
defaults so they can just say "defaults are fine":

1. **What roles?** Default: AI/ML and software internships.
2. **Minimum stipend per month?** Default: ₹25,000. The top of a range counts, so
   "₹20K–30K" passes a ₹25K bar.
3. **Where?** Default: anywhere in India, plus remote.
4. **Companies you've already applied to?** These get marked so they aren't suggested
   again as new.
5. **Any other sources you use?** Ask this every time. Examples: a job site, a
   careers page, a Telegram or WhatsApp group export, a newsletter, a Notion or Google
   Sheet list, X or LinkedIn accounts that post openings. Write each one down in
   `extra_sources` in `config.json`.
6. **Can I look at your saved LinkedIn posts and X bookmarks?** Only if a browser tool
   is available (for example Claude in Chrome). They log in themselves.

Then copy `config.example.json` to `config.json` and edit it:

- `min_monthly_stipend`: their bar.
- `role_fit`: one regex per kind of role they want. Order matters: the first kind is
  shown first. For non-tech students, replace both patterns (for example
  `"Product": "product|PM\\b"`), and trim `role_exclude` so it doesn't drop their field.
- `linkedin_keywords`, `unstop_queries`, `clera_queries`: search words for their roles.
- `exclude_locations`: places to drop. To restrict to some cities, still drop the
  foreign ones here, then filter cities while checking (step 5).
- `applied_companies`: names from question 4.
- `watch_companies`: domains of companies they especially want (for example
  `"acme.ai"`). The code guesses their careers-board address.
- `extra_ats_boards`: careers boards you already know, as
  `{"ats": "lever", "slug": "acme", "company": "Acme"}`. Supported `ats` values:
  greenhouse, lever, ashby, keka, workable, smartrecruiters.

`config.json` is git-ignored, so their details stay on their machine.

## 2. Run the pull

```bash
python -m hunt.run
```

Run it in the background. It takes 15–30 minutes, mostly because LinkedIn is slow on
purpose: it rate-limits hard, so the code waits between pages. For a quick pass,
add `--skip linkedin,startup_maps`. To redo only the filter after changing config:
`python -m hunt.run --analyze-only`.

When it finishes it writes:

- `out/<date>/shortlist.md`, three tables: pays above the bar; only the site's
  *estimate* is above the bar; new roles with no stipend listed.
- `out/<date>/all.csv`, every matching internship.
- `out/<date>/shortlist.json`, the same as the tables, for you to read.

A source failing (site down, layout changed) prints `FAILED` or `down` and the rest
carry on. Tell the user which source failed; don't silently skip it.

While it runs, do steps 3 and 4.

## 3. Saved posts (only with a browser tool and the user's OK)

Many of the best roles (founders hiring on X or LinkedIn, Google Forms) are never on a
job board. Ask the user to log in themselves; never type a password or a code.

- **LinkedIn:** `https://www.linkedin.com/my-items/saved-posts/`. Read the newest
  saved posts (20–30 is plenty; scroll for more only if they ask).
- **X:** `https://x.com/i/bookmarks`.

For each post that is a hiring post, write down: company, role, stipend, location,
deadline, and how to apply (form, email, link, "DM me", "comment"). Open short links
(lnkd.in, t.co, bit.ly) to find where they go. If a post has no way to apply, put it
in the cold-email section of the final list with the poster's name.

Only read. Never like, repost, comment, follow or message anyone. Load pages slowly;
LinkedIn blocks fast scrolling.

## 4. The user's own sources

Open each entry in `extra_sources`. If it's a job board or careers page, read the
openings. If it's on a known careers system (URL has greenhouse.io, lever.co,
ashbyhq.com, keka.com, workable.com or smartrecruiters.com), add it to
`extra_ats_boards` so future runs pull it automatically. Tell the user what you found
from each source, even "nothing new".

## 5. Check every role before it goes on the final list

The code's list is raw. Check every role in table 1 and every role from steps 3–4. For
the best-looking roles in tables 2 and 3, check those too.

1. **Is it still open?** Open the link. Drop it if it 404s, says expired or closed, or
   its deadline has passed. A Google Form that is closed says "no longer accepting
   responses". A form that asks you to sign in is not closed.
2. **Is the pay real?** Use the stipend the posting itself states. A site's estimate
   isn't enough for section 1. Monthly, top of range. If it's yearly, divide by 12.
3. **Is the company real and solid?** Look at its LinkedIn company page: followers,
   employees, posts, and a working website. There's no fixed follower number. A
   2,000-follower startup with a real product is fine. A page with 60 followers and
   no product isn't. Note the follower count in the final list.
4. **Drop the traps:** paid "internships" where the student pays a fee, courses or
   "training programs" dressed up as jobs, "certificate" internships, unpaid roles,
   roles outside India (unless remote and the user wants that), and duplicates.
5. **Already applied?** If the company is in `applied_companies`, only include it if
   this is a genuinely new role, and say so.

## 6. Write the final list

Save it as `my/final_internships_<date>.md` (the `my/` folder is git-ignored) and show
it to the user. Keep it short and scannable. Use this shape:

```markdown
# Internships, <date>

## 1. Pays ₹<bar>+ a month. Apply now
1. **Company**: Role. ₹X/month. City or remote. Closes <date>.
   How to apply: <link or exact steps, e.g. "email a@b.com with subject …">.
   (LinkedIn: 12K followers)

## 2. Reply or cold email (posted on X/LinkedIn, no form)
- **Company**: Role, ₹X. Posted by <name> on <X/LinkedIn>: <post link>. What to send.

## 3. Good companies, stipend not listed
- **Company**: Role, City. <link>

## 4. Worth a cold email (hiring signals, no open listing)
- **Company**: why (post, funding, team growing). Who to write to, if known.

## Closed or dropped
- Company: reason (form closed / deadline passed / below the bar / not in India / no real LinkedIn page / training program).
```

Sort section 1 by pay, highest first. Put the deadline in bold if it's within 3 days.
Every role needs a working link or exact steps to apply.

## 7. Next time

Just rerun step 2. `data/seen.json` remembers every link already seen, so the
shortlist marks truly new roles as **NEW**, and table 3 shows only new ones. Ask again
about new sources and new saved posts.

## Rules

- Never type passwords, OTPs, or payment details. The user logs in themselves.
- Never apply, send an email, or message anyone without the user's clear OK on that
  exact message.
- Be gentle with websites. Don't raise thread counts or remove the waits in the code.
  If a site starts blocking (HTTP 429), stop that source and say so.
- Don't put the user's personal details anywhere outside their machine.
