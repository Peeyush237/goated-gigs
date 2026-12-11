"""Unstop public search API (internships, open only)."""
import time
from urllib.parse import quote

from ..common import session, get, log


def fetch(cfg):
    s = session()
    out = []
    for q in cfg.get("unstop_queries", []):
        for pg in range(1, cfg.get("unstop_pages", 10) + 1):
            u = (f"https://unstop.com/api/public/opportunity/search-result?opportunity=internships"
                 f"&page={pg}&per_page=30&searchTerm={quote(q)}&oppstatus=open")
            r = get(s, u)
            time.sleep(1.2)
            try:
                d = r.json()["data"]
            except Exception:
                log("unstop", q, "error on page", pg)
                break
            for j in d.get("data", []):
                jd = j.get("jobDetail") or {}
                lo, hi = jd.get("min_salary"), jd.get("max_salary")
                unit = (jd.get("pay_in") or jd.get("salary_unit") or "").lower()
                locs = ", ".join(x.get("city") or "" for x in (jd.get("locations") or []) if isinstance(x, dict)) or j.get("region")
                out.append(dict(source="Unstop", company=(j.get("organisation") or {}).get("name"), title=j.get("title"),
                                location=locs, link="https://unstop.com/" + (j.get("public_url") or ""),
                                posted=(j.get("updated_at") or "")[:10],
                                stipend=f"{lo}-{hi} {jd.get('currency') or ''} {unit}".strip() if (lo or hi) else "",
                                salary_min=lo, salary_max=hi, is_intern=True,
                                salary_unit="year" if ("year" in unit or "annum" in unit) else ("month" if (lo or hi) else None)))
            if pg >= (d.get("last_page") or 1):
                break
    log("unstop", len(out), "internships")
    return out
