"""Company careers pages hosted on public job-board systems (ATS).

Greenhouse, Lever, Ashby, Workable and SmartRecruiters have open JSON APIs. Keka hides
the board id in the careers page HTML, so we read it from there first.

Boards come from seeds/ats_boards.json, plus config "extra_ats_boards", plus guesses
for every domain in config "watch_companies" (we try keka/greenhouse/lever/ashby with
the first part of the domain as the slug).
"""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

from ..common import ROOT, session, get, text, log


def _boards(cfg):
    boards = json.load(open(os.path.join(ROOT, "seeds", "ats_boards.json")))
    boards += cfg.get("extra_ats_boards", [])
    for d in cfg.get("watch_companies", []):
        slug = d.lower().replace("https://", "").replace("www.", "").split(".")[0]
        for t in ("keka", "greenhouse", "lever", "ashby"):
            boards.append({"ats": t, "slug": slug, "company": d})
    return list({(b["ats"], b["slug"].lower()): b for b in boards}.values())


def _one(s, b):
    t, slug, co = b["ats"], b["slug"], b.get("company") or b["slug"]
    out = []
    try:
        if t == "keka":
            r = get(s, f"https://{slug}.keka.com/careers/", tries=1)
            m = re.search(r"/ats/documents/([0-9a-f-]{36})/", r.text) if r and r.ok else None
            if m:
                r = get(s, f"https://{slug}.keka.com/careers/api/embedjobs/default/active/{m.group(1)}", tries=1)
                for j in (r.json() if r and r.ok else []):
                    loc = ", ".join((l.get("city") or "") for l in (j.get("jobLocations") or []) if isinstance(l, dict))
                    out.append(dict(company=co, title=j.get("title"), location=loc,
                                    link=f"https://{slug}.keka.com/careers/jobdetails/{j.get('id')}",
                                    posted=(j.get("publishedOn") or j.get("createdOn") or "")[:10],
                                    desc=text(j.get("description"))[:1500]))
        elif t == "greenhouse":
            r = get(s, f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", tries=1)
            for j in (r.json().get("jobs", []) if r and r.ok else []):
                out.append(dict(company=co, title=j["title"], location=(j.get("location") or {}).get("name"),
                                link=j["absolute_url"], posted=(j.get("updated_at") or "")[:10]))
        elif t == "lever":
            r = get(s, f"https://api.lever.co/v0/postings/{slug}?mode=json", tries=1)
            for j in (r.json() if r and r.ok and isinstance(r.json(), list) else []):
                out.append(dict(company=co, title=j["text"], location=(j.get("categories") or {}).get("location"),
                                link=j["hostedUrl"], posted=time.strftime("%Y-%m-%d", time.gmtime(j.get("createdAt", 0) / 1000))))
        elif t == "ashby":
            r = get(s, f"https://api.ashbyhq.com/posting-api/job-board/{slug}", tries=1)
            for j in (r.json().get("jobs", []) if r and r.ok else []):
                out.append(dict(company=co, title=j["title"], location=j.get("location"), link=j.get("jobUrl"),
                                posted=(j.get("publishedAt") or "")[:10]))
        elif t == "workable":
            r = get(s, f"https://apply.workable.com/api/v1/widget/accounts/{slug}", tries=1)
            for j in (r.json().get("jobs", []) if r and r.ok else []):
                out.append(dict(company=co, title=j["title"], location=j.get("city"), link=j.get("url"),
                                posted=(j.get("published_on") or "")[:10]))
        elif t == "smartrecruiters":
            r = get(s, f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100", tries=1)
            for j in (r.json().get("content", []) if r and r.ok else []):
                out.append(dict(company=co, title=j["name"], location=(j.get("location") or {}).get("city"),
                                link=f"https://jobs.smartrecruiters.com/{slug}/{j['id']}", posted=(j.get("releasedDate") or "")[:10]))
    except (ValueError, KeyError, TypeError):
        pass
    for o in out:
        o.update(source=f"Careers ({t})", stipend="")
    return out


def fetch(cfg):
    s = session()
    boards = _boards(cfg)
    out = []
    with ThreadPoolExecutor(6) as ex:
        for jobs in ex.map(lambda b: _one(s, b), boards):
            out += jobs
    log("ats", len(boards), "boards,", len(out), "jobs")
    return out
