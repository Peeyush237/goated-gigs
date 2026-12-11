"""City startup maps.

- Bangalore Startup Map: the home page lists ~1,000 companies; each company page lists
  its open roles (pulled from the company's own careers page).
- Gurgaon Startup Map: publishes a JSON feed of the newest 100 roles.
"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from ..common import session, get, log

BLR = "https://www.bangalorestartupmap.com"


def _roles(text):
    out = []
    for m in re.finditer(r'"roles":\[', text):
        i, depth = m.end() - 1, 0
        for j in range(i, len(text)):
            if text[j] == "[":
                depth += 1
            elif text[j] == "]":
                depth -= 1
                if depth == 0:
                    break
        try:
            out += json.loads(text[i:j + 1])
        except ValueError:
            pass
    return [r for r in out if isinstance(r, dict)]


def _blr():
    s = session(RSC="1")
    home = get(s, BLR + "/", timeout=60)
    slugs = sorted(set(re.findall(r'"slug":"([a-z0-9-]+)"', home.text if home else "")))
    log("maps", "bangalore companies:", len(slugs))

    def one(slug):
        r = get(s, f"{BLR}/company/{slug}", timeout=25)
        time.sleep(0.3)
        return slug, (_roles(r.text) if r and r.ok else [])

    out, seen = [], set()
    with ThreadPoolExecutor(3) as ex:
        for slug, roles in ex.map(one, slugs):
            for r in roles:
                if r.get("id") in seen:
                    continue
                seen.add(r.get("id"))
                out.append(dict(source="Bangalore map", company=r.get("company") or slug, title=r.get("title") or "",
                                location=r.get("location") or "Bengaluru",
                                link=r.get("url") or r.get("applyUrl") or f"{BLR}/company/{slug}",
                                posted=(r.get("postedAt") or "")[:10], stipend=r.get("salary") or ""))
    return out


def _ggn():
    r = get(session(), "https://gurgaonstartupmap.com/feed/roles.json")
    if not r or r.status_code != 200:
        return []
    out = []
    for it in r.json().get("items", []):
        co = (it.get("authors") or [{}])[0].get("name") or ""
        title = re.sub(r"\s+—\s+" + re.escape(co) + r"$", "", it.get("title") or "") if co else it.get("title")
        out.append(dict(source="Gurgaon map", company=co, title=title, location="Gurugram", link=it.get("url"),
                        posted=(it.get("date_published") or "")[:10], stipend=""))
    return out


def fetch(cfg):
    out = _ggn()
    if cfg.get("crawl_bangalore_map", True):
        out += _blr()
    log("maps", len(out), "roles")
    return out
