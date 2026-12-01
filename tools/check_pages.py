#!/usr/bin/env python3
"""Render every report page at desktop and phone width and check for problems.

Usage:  python3 tools/check_pages.py [slug ...]      (default: all pages, including zh/)
Writes screenshots to tools/_shots/ (git-ignored) and prints, per page:
  horizontal overflow, JavaScript errors, null values in the newest month, stale month stamps.
Look at the screenshots for anything the checks can't see (chart labels colliding, axis cut off).
"""
import glob, json, os, re, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "_shots")
os.makedirs(OUT, exist_ok=True)
EN_MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

pages = sorted(glob.glob(os.path.join(ROOT, "*", "index.html"))) + sorted(glob.glob(os.path.join(ROOT, "zh", "*", "index.html")))
pages = [p for p in pages if os.path.basename(os.path.dirname(p)) != "zh"]
if len(sys.argv) > 1:
    pages = [p for p in pages if os.path.basename(os.path.dirname(p)) in sys.argv[1:]]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for f in pages:
        rel = os.path.relpath(os.path.dirname(f), ROOT).replace(os.sep, "_")
        t = open(f, encoding="utf-8").read()
        problems = []
        m = re.search(r"const D = (\{.*?\});\n", t)
        if m:
            D = json.loads(m.group(1))
            cur = D["months"][-1]
            nulls = [k for k in D if k not in ("months", "last_m") and D[k][-1] is None]
            if nulls:
                problems.append(f"null in {cur}: {','.join(nulls)}")
            y, mo = int(cur[:4]), int(cur[5:])
            prev = f"{EN_MON[(mo - 2) % 12]} {y if mo > 1 else y - 1}"
            body = t[t.find("<main"):t.find("<script>", t.find("</footer>"))]
            for pat in [f"through {prev}", f"to {prev}"]:
                if pat in body:
                    problems.append(f"stale '{pat}' x{body.count(pat)}")
        for name, w in (("desk", 1200), ("phone", 390)):
            pg = b.new_page(viewport={"width": w, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("file://" + f)
            pg.wait_for_timeout(900)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            if sw > w:
                problems.append(f"{name} overflow {sw}px")
            if errs:
                problems.append(f"{name} JS error: {errs[0][:120]}")
            pg.screenshot(path=os.path.join(OUT, f"{rel}_{name}.png"), full_page=True)
            pg.close()
        print(f"{rel:16} {'OK' if not problems else ' | '.join(problems)}")
    b.close()
