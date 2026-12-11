"""Pull every source in parallel, save raw results, then build the shortlist.

    python -m hunt.run                      # everything
    python -m hunt.run --skip linkedin      # skip the slow one
    python -m hunt.run --only astra,unstop  # just these
    python -m hunt.run --analyze-only       # re-filter the last pull
"""
import argparse
import datetime
import importlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from .common import ROOT, load_config, log
from .sources import ALL
from . import analyze


def pull(name, cfg, outdir):
    t0 = time.time()
    try:
        jobs = importlib.import_module(f"hunt.sources.{name}").fetch(cfg)
    except Exception as e:  # one broken site must not stop the rest
        log(name, "FAILED:", repr(e))
        jobs = []
    json.dump(jobs, open(os.path.join(outdir, f"{name}.json"), "w"), indent=0)
    return name, len(jobs), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--config", default=None)
    ap.add_argument("--analyze-only", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    day = datetime.date.today().isoformat()
    outdir = os.path.join(ROOT, "data", "raw", day)
    os.makedirs(outdir, exist_ok=True)
    if not a.analyze_only:
        names = [n for n in (a.only.split(",") if a.only else ALL) if n and n not in a.skip.split(",")]
        bad = [n for n in names if n not in ALL]
        if bad:
            raise SystemExit(f"unknown source(s): {bad}. Pick from {ALL}")
        log("run", "sources:", ", ".join(names))
        # LinkedIn is slow and rate-limited: run it after the rest so its pauses don't overlap.
        fast = [n for n in names if n != "linkedin"]
        with ThreadPoolExecutor(len(fast) or 1) as ex:
            for name, n, secs in ex.map(lambda n: pull(n, cfg, outdir), fast):
                log("run", f"{name}: {n} jobs in {secs:.0f}s")
        if "linkedin" in names:
            name, n, secs = pull("linkedin", cfg, outdir)
            log("run", f"{name}: {n} jobs in {secs:.0f}s")
    analyze.main(outdir, cfg)


if __name__ == "__main__":
    main()
