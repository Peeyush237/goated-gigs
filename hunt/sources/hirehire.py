"""HireHire (hirehire.in) publishes all its jobs as one JSON file."""
from ..common import session, get, log


def fetch(cfg):
    r = get(session(), "https://hirehire.in/jobs.json", timeout=60)
    if not r or r.status_code != 200:
        log("hirehire", "down:", r.status_code if r else "no response")
        return []
    data = r.json()
    jobs = data.get("jobs", []) if isinstance(data, dict) else data
    out = [dict(source="HireHire", company=j.get("company"), title=j.get("title"), location=j.get("location"),
                link=j.get("apply_url") or j.get("url"), posted=j.get("posted_at") or "", stipend=j.get("salary") or "")
           for j in jobs]
    log("hirehire", len(out), "jobs")
    return out
