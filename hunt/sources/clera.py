"""Clera (getclera.com) job search API, filtered to India."""
import time

from ..common import session, log


def fetch(cfg):
    s = session(**{"Content-Type": "application/json", "Origin": "https://www.getclera.com",
                   "Referer": "https://www.getclera.com/search"})
    found = {}
    for q in cfg.get("clera_queries", []):
        cur, n = None, 0
        while True:
            body = {"filters": {"query": q, "countries": [cfg.get("country", "India")]}, "sort": "relevance",
                    "limit": 50, "cursor": cur, "scopeToTalentRoles": False, "fitsTalent": False}
            try:
                r = s.post("https://www.getclera.com/api/jobs/external", json=body, timeout=40)
            except Exception as e:
                log("clera", q, "error", e)
                break
            if r.status_code != 200:
                log("clera", q, "status", r.status_code)
                break
            d = r.json()
            data = d.get("data", [])
            for j in data:
                found[j.get("nanoId") or j.get("applyUrl")] = j
            n += len(data)
            cur = d.get("next_cursor") if d.get("has_more") else None
            time.sleep(1.5)
            if not data or not cur or n >= cfg.get("clera_max_per_query", 300):
                break
        log("clera", q, n)
    out = []
    for j in found.values():
        lo, hi = j.get("salaryLowerBound"), j.get("salaryUpperBound")
        unit = (j.get("salaryUnitText") or "").lower()
        stip = f"{lo}-{hi} {j.get('salaryUnitText') or ''} {j.get('currencyType') or ''}".strip() if hi else ""
        out.append(dict(source="Clera", company=j.get("companyName"), title=(j.get("position") or "").strip(),
                        location=j.get("locationLabel"), link=j.get("applyUrl"), posted=(j.get("datePosted") or "")[:10],
                        stipend=stip, is_intern="INTERN" in (j.get("employmentTypes") or []) or None,
                        salary_min=lo, salary_max=hi, salary_unit="year" if "year" in unit else ("month" if "month" in unit else None),
                        currency=j.get("currencyType")))
    log("clera", len(out), "jobs")
    return out
