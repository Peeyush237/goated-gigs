"""InternDoor (interndoor.com) publishes its listings as one JSON file."""
import datetime

from ..common import session, get, log


def fetch(cfg):
    r = get(session(), "https://interndoor.com/data/jobs.json", timeout=60)
    if not r or r.status_code != 200:
        log("interndoor", "down")
        return []
    data = r.json()
    jobs = data.get("jobs", []) if isinstance(data, dict) else data
    out = []
    for j in jobs:
        if j.get("employmentType") not in (None, "intern"):
            continue
        pa = j.get("postedAt")
        try:
            pa = datetime.datetime.fromtimestamp(int(pa) / 1000).date().isoformat() if pa else ""
        except (TypeError, ValueError):
            pa = str(pa or "")
        out.append(dict(source="InternDoor", company=j.get("company"), title=j.get("title"), location=j.get("location"),
                        link=j.get("applyUrl") or j.get("url"), posted=pa, stipend=str(j.get("stipend") or ""), is_intern=True))
    log("interndoor", len(out), "internships")
    return out
