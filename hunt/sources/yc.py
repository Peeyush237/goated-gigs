"""Y Combinator 'Work at a Startup' job pages (ycombinator.com/jobs/...)."""
import html
import json
import re
import time

from ..common import session, get, log


def fetch(cfg):
    s = session()
    found = {}
    for page in cfg.get("yc_pages", []):
        r = get(s, "https://www.ycombinator.com/jobs/" + page)
        time.sleep(1.5)
        m = re.search(r'data-page="([^"]+)"', r.text if r else "")
        if not m:
            log("yc", page, "no data")
            continue
        props = json.loads(html.unescape(m.group(1))).get("props", {})
        for j in props.get("jobPostings") or props.get("jobs") or []:
            found[j.get("id") or j.get("url")] = j
    out = [dict(source="YC", company=j.get("companyName"), title=j.get("title"), location=j.get("location"),
                link="https://www.ycombinator.com" + j["url"] if (j.get("url") or "").startswith("/") else j.get("url"),
                posted="", stipend=j.get("salaryRange") or "", is_intern=(j.get("type") == "Internship") or None)
           for j in found.values()]
    log("yc", len(out), "jobs")
    return out
