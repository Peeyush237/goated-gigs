"""Shared helpers: one HTTP session with polite retries, HTML-to-text, config loading."""
import html
import json
import os
import re
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130 Safari/537.36")


def session(**headers):
    s = requests.Session()
    s.headers["User-Agent"] = UA
    s.headers.update(headers)
    return s


def get(s, url, tries=3, wait=3, **kw):
    """GET with retries. Backs off on 429. Returns a Response or None."""
    for attempt in range(tries):
        try:
            r = s.get(url, timeout=kw.pop("timeout", 30), **kw)
        except requests.RequestException:
            time.sleep(wait)
            continue
        if r.status_code == 429:
            time.sleep(wait * 5 * (attempt + 1))
            continue
        return r
    return None


def text(s):
    """Strip tags and squash whitespace."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def load_config(path=None):
    path = path or os.path.join(ROOT, "config.json")
    if not os.path.exists(path):
        path = os.path.join(ROOT, "config.example.json")
    with open(path) as f:
        return json.load(f)


def log(src, *a):
    print(f"[{src}]", *a, flush=True)
