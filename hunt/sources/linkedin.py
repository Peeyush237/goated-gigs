"""LinkedIn public (logged-out) job search. No login, no cookies.

LinkedIn rate-limits this hard (HTTP 429), so we go slowly and give up on a keyword
after three tries. Stops early if three keywords in a row are blocked, or after
`linkedin_max_minutes` (default 20).
"""
import re
import time
from urllib.parse import quote

from ..common import session, get, text, log

URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"


def fetch(cfg):
    s = session()
    days = cfg.get("linkedin_days", 7)
    geo = cfg.get("linkedin_geo_id", "102713980")  # India
    loc = cfg.get("country", "India")
    out = []
    deadline = time.time() + 60 * cfg.get("linkedin_max_minutes", 20)
    blocked_in_a_row = 0
    for kw in cfg.get("linkedin_keywords", []):
        if blocked_in_a_row >= 3 or time.time() > deadline:
            log("linkedin", "stopping early:", "LinkedIn keeps blocking, try again in a few hours"
                if blocked_in_a_row >= 3 else "time limit reached")
            break
        for start in range(0, cfg.get("linkedin_depth", 50), 10):
            u = f"{URL}?keywords={quote(kw)}&location={quote(loc)}&geoId={geo}&f_TPR=r{days * 86400}&start={start}"
            r = None
            for _ in range(3):
                r = get(s, u, tries=1)
                time.sleep(4)
                if r is not None and r.status_code == 200:
                    break
                time.sleep(25)
            if r is None or r.status_code != 200:
                log("linkedin", kw, start, "blocked, skipping")
                blocked_in_a_row += 1
                break
            blocked_in_a_row = 0
            cards = r.text.split("<li>")[1:]
            for cd in cards:
                def m(p):
                    x = re.search(p, cd, re.S)
                    return x.group(1) if x else ""
                out.append(dict(source="LinkedIn", company=text(m(r'base-search-card__subtitle">(.*?)</h4>')),
                                title=text(m(r'base-search-card__title">(.*?)</h3>')),
                                location=text(m(r'job-search-card__location">(.*?)</span>')),
                                stipend=text(m(r'job-search-card__salary-info">(.*?)</span>')),
                                link=m(r'href="(https://[a-z]+\.linkedin\.com/jobs/view/[^"?]+)'),
                                posted=m(r'datetime="([^"]+)"'),
                                company_page=m(r'href="(https://[a-z]+\.linkedin\.com/company/[^"?]+)')))
            if len(cards) < 10:
                break
    log("linkedin", len(out), "jobs")
    return out
