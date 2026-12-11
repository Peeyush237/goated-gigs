"""Astra (useastra.in). Its list pages only show 12 jobs, so we read job pages by number.

Each page at useastra.in/internships/<id> carries the job as JSON inside the Next.js
flight data. We find the newest id by probing upward, then read the last N ids.
"""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

from ..common import ROOT, session, get, log

STATE = os.path.join(ROOT, "data", "state.json")


def _one(s, i):
    r = get(s, f"https://useastra.in/internships/{i}")
    time.sleep(0.4)
    if not r or r.status_code != 200:
        return None
    t = "".join(json.loads('"' + c + '"') for c in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', r.text, re.S))
    k = t.find('"opportunity":{')
    if k < 0:
        return None
    try:
        o, _ = json.JSONDecoder().raw_decode(t[k + len('"opportunity":'):])
        o["_id"] = i
        return o
    except ValueError:
        return None


def _newest(s, start):
    """Walk up in steps of 5 from a known id until 8 probes in a row miss."""
    top, i, miss = start, start, 0
    while miss < 8:
        i += 5
        if _one(s, i):
            top, miss = i, 0
        else:
            miss += 1
    for j in range(top + 1, top + 5):  # fill the last step
        if _one(s, j):
            top = j
    return top


def fetch(cfg):
    s = session()
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    start = max(state.get("astra_last_id", 0), cfg.get("astra_start_id", 3900))
    while start > 100 and not _one(s, start):  # hint too high: step back
        start -= 50
    top = _newest(s, start)
    lo = max(1, top - cfg.get("astra_scan_back", 300))
    log("astra", f"newest id {top}, reading {lo}..{top}")
    res = []
    with ThreadPoolExecutor(4) as ex:
        for o in ex.map(lambda i: _one(s, i), range(lo, top + 1)):
            if o:
                res.append(o)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    state["astra_last_id"] = top
    json.dump(state, open(STATE, "w"))
    out = []
    for r in res:
        if r.get("is_international") or r.get("is_expired"):
            continue
        st = r.get("stipend")
        out.append(dict(source="Astra", company=r.get("company_name"), title=r.get("role_name") or "",
                        location=r.get("location"), link="https://useastra.in/internships/" + str(r.get("publicSlug") or r["_id"]),
                        posted=(r.get("posted_at") or "")[:10], stipend=f"{st} /month" if st else "",
                        salary_max=st or r.get("stipend_estimate_max"), salary_unit="month" if (st or r.get("stipend_estimate_max")) else None,
                        estimate=not st and bool(r.get("stipend_estimate_max")), is_intern=True))
    log("astra", len(out), "open internships")
    return out
