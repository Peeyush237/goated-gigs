"""Filter raw jobs into a shortlist.

Keeps internships whose title matches one of config "role_fit" patterns and none of
"role_exclude", drops locations in "exclude_locations", converts the stipend to rupees
per month, and marks jobs as NEW if their link was not seen in an earlier run.

Writes out/<date>/shortlist.md, out/<date>/all.csv and out/<date>/shortlist.json.
"""
import csv
import glob
import json
import os
import re
import sys

from .common import ROOT, load_config

INTERN = re.compile(r"intern|trainee|apprentice|student|co-?op", re.I)


def norm(co):
    co = (co or "").lower()
    co = re.sub(r"\b(pvt|private|ltd|limited|inc|llp|technologies|technology|labs|solutions|india|ai)\b", "", co)
    return re.sub(r"[^a-z0-9]", "", co)


def nums(s):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s or "")]


def monthly_inr(j, usd):
    """Best guess of the TOP of the stipend range, in INR per month. None = not listed."""
    hi = j.get("salary_max") or j.get("salary_min")
    unit = (j.get("salary_unit") or "").lower()
    cur = (j.get("currency") or "").upper()
    s = j.get("stipend") or ""
    if hi:
        try:
            hi = float(hi)
        except (TypeError, ValueError):
            hi = None
    if hi:
        if unit == "year" or hi > 300000:
            hi /= 12
        if cur == "USD" or re.search(r"\$|usd", s, re.I):
            hi *= usd
        return round(hi)
    if not re.search(r"\d", s):
        return 0 if re.search(r"unpaid", s, re.I) else None
    v = nums(s)
    hi = max(v)
    if re.search(r"lpa|lakh|lac\b|/\s*y(ea)?r|per annum|annual|\byr\b", s, re.I):
        hi = hi * (100000 if hi < 100 else 1) / 12
    elif re.search(r"\bk\b|\dk", s, re.I) and hi < 1000:
        hi *= 1000
    elif re.search(r"week", s, re.I):
        hi *= 4
    elif re.search(r"hour|/hr", s, re.I):
        hi *= 160
    if re.search(r"\$|usd", s, re.I):
        hi *= usd
    return round(hi)


def main(rawdir=None, cfg=None):
    cfg = cfg or load_config()
    if rawdir is None:
        days = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*")))
        if not days:
            raise SystemExit("nothing pulled yet: run python -m hunt.run first")
        rawdir = days[-1]
    day = os.path.basename(rawdir.rstrip("/"))
    fit = {k: re.compile(v, re.I) for k, v in cfg["role_fit"].items()}
    excl = re.compile(cfg["role_exclude"], re.I)
    badloc = re.compile(cfg["exclude_locations"], re.I) if cfg.get("exclude_locations") else None
    applied = {norm(c) for c in cfg.get("applied_companies", []) if norm(c)}
    seen_path = os.path.join(ROOT, "data", "seen.json")
    seen = json.load(open(seen_path)) if os.path.exists(seen_path) else {}  # link -> day first seen
    min_pay = cfg.get("min_monthly_stipend", 25000)

    rows, keys = [], set()
    for f in sorted(glob.glob(os.path.join(rawdir, "*.json"))):
        for j in json.load(open(f)):
            title, co = (j.get("title") or "").strip(), (j.get("company") or "").strip()
            if not title or not co:
                continue
            if not (j.get("is_intern") or INTERN.search(title)):
                continue
            if excl.search(title):
                continue
            kind = next((k for k, rx in fit.items() if rx.search(title)), None)
            if not kind:
                continue
            if badloc and badloc.search(j.get("location") or ""):
                continue
            key = (norm(co), title.lower()[:45])
            if key in keys:
                continue
            keys.add(key)
            link = (j.get("link") or "").split("?")[0].rstrip("/")
            pay = monthly_inr(j, cfg.get("usd_to_inr", 85))
            rows.append(dict(company=co, role=title, kind=kind, location=j.get("location") or "",
                             pay_month=pay, pay_is_estimate=bool(j.get("estimate")), stipend_text=j.get("stipend") or "",
                             source=j.get("source"), posted=(j.get("posted") or "")[:10], link=link,
                             new=seen.get(link, day) == day, applied=norm(co) in applied,
                             company_page=j.get("company_page", ""), desc=(j.get("desc") or "")[:600]))

    above = sorted([r for r in rows if r["pay_month"] and r["pay_month"] >= min_pay and not r["pay_is_estimate"]],
                   key=lambda r: -r["pay_month"])
    est = sorted([r for r in rows if r["pay_is_estimate"] and r["pay_month"] and r["pay_month"] >= min_pay],
                 key=lambda r: -r["pay_month"])
    order = list(fit)
    unlisted = sorted([r for r in rows if r["pay_month"] is None and r["new"]], key=lambda r: r["posted"], reverse=True)
    unlisted.sort(key=lambda r: order.index(r["kind"]))  # stable: best-fit kind first, newest first inside it
    below = [r for r in rows if r["pay_month"] is not None and r["pay_month"] < min_pay and not r["pay_is_estimate"]]

    out = os.path.join(ROOT, "out", day)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "all.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[k for k in rows[0] if k != "desc"] if rows else ["company"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    json.dump(dict(above=above, estimate=est, unlisted=unlisted), open(os.path.join(out, "shortlist.json"), "w"), indent=1)

    def line(r):
        tags = " ".join(t for t, on in (("**NEW**", r["new"]), ("(already applied)", r["applied"])) if on)
        pay = f"₹{r['pay_month']:,}/mo" if r["pay_month"] else ""
        return f"| {r['company']} | {r['role']} | {pay} | {r['location'][:30]} | {r['source']} | {r['posted']} | [link]({r['link']}) {tags} |"

    head = "| Company | Role | Pay (top of range) | Location | Source | Posted | Link |\n|---|---|---|---|---|---|---|"
    cap = cfg.get("unlisted_cap", 150)
    md = [f"# Internship shortlist, {day}", "",
          f"{len(rows)} matching internships found. {len(above)} pay at least ₹{min_pay:,}/month, "
          f"{len(est)} more have only a site estimate above that, {len(unlisted)} new ones list no stipend, "
          f"{len(below)} pay less.", "",
          "This list is raw. Before applying, open each link: some close early, and some companies are not real. "
          "CLAUDE.md explains how Claude checks them.", "",
          f"## 1. Pay at least ₹{min_pay:,}/month", "", head] + [line(r) for r in above] + [
          "", "## 2. Only the site's estimate is above the bar (check the real stipend)", "", head] + [line(r) for r in est] + [
          "", f"## 3. New, stipend not listed (first {cap})", "", head] + [line(r) for r in unlisted[:cap]]
    open(os.path.join(out, "shortlist.md"), "w").write("\n".join(md) + "\n")
    for r in rows:
        if r["link"]:
            seen.setdefault(r["link"], day)
    json.dump(seen, open(seen_path, "w"))
    print(f"\n{len(rows)} matches | {len(above)} above ₹{min_pay:,} | {len(est)} estimate-only | "
          f"{len(unlisted)} new unlisted | {len(below)} below bar")
    print("wrote", os.path.relpath(os.path.join(out, "shortlist.md"), ROOT))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
