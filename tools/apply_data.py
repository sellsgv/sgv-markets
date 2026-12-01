#!/usr/bin/env python3
"""Update the embedded data (const D = {...}) in every report page from a month's pulled InfoSparks data.

Usage:  python3 tools/apply_data.py tools/data/2026-11.json [--pulled "December 3, 2026"]

Input JSON format (one file per refresh, committed to the repo for the record):
{
  "through": "2026-11",                      # latest month of data
  "pulled":  "2026-12-03",                   # date the CSVs were pulled
  "mls":  {"from": "2023-01", "series": {"price": "...", "dom": "...", "mos": "...", "ppsf": "...", "pct": "...", "last": "..."}},
  "arcadia": {"from": "2023-01", "series": {"new": "12 13 ...", "active": "...", "pending": "...", "closed": "...",
                                              "dom": "...", "mos": "...", "ppsf": "...", "last": "...", "pct": "...", "price": "..."}},
  ...one entry per city slug...
}
Series are space-separated values exactly as written in the InfoSparks CSV, oldest first, starting at "from".
pct/last are fractions (0.985); they are stored on the page as percents (98.5).
A value of "null" (or "-") means not available yet; the page keeps its old value for that month if it had one.
Cities or metrics left out are untouched (their new month stays null).

What it changes, per page (English pages and any zh/<slug>/ page):
  * D.months extended through "through"; every series overwritten from "from" onward (picks up revisions)
  * CRMLS *_m series from "mls"
  * Month stamps that follow a fixed pattern: "Data through", "Pulled", footer data dates,
    "The CRMLS line runs through", "January 2023 to <month>", the seasonality table closings window.
It does NOT touch the narrative copy. That is rewritten by hand each month (see REFRESH.md).
"""
import json, re, sys, glob, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITY_KEYS = {"new": "new", "active": "active", "pending": "pending", "closed": "closed", "dom": "dom_a",
             "mos": "mos", "ppsf": "ppsf_a", "last": "last_a", "pct": "pct_a", "price": "price_a"}
MLS_KEYS = {"price": "price_m", "dom": "dom_m", "mos": "mos_m", "ppsf": "ppsf_m", "pct": "pct_m", "last": "last_m"}
PCT = {"pct", "last"}
EN_MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def months_between(a, b):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def parse(s, metric):
    vals = []
    for tok in s.replace(",", " ").split():
        if tok.lower() in ("null", "-", "none", "na"):
            vals.append(None)
            continue
        v = float(tok)
        if metric in PCT:
            v = round(v * 100, 1) if v < 5 else round(v, 1)
        vals.append(v)
    return vals


def en_month(ym):
    return f"{EN_MON[int(ym[5:]) - 1]} {ym[:4]}"


def zh_month(ym):
    return f"{int(ym[:4])}年{int(ym[5:])}月"


def en_date(d):
    return f"{EN_MON[d.month - 1]} {d.day}, {d.year}"


def zh_date(d):
    return f"{d.year}年{d.month}月{d.day}日"


def update_series(D, key, start, vals):
    idx = {m: i for i, m in enumerate(D["months"])}
    ms =months_between(start, D["months"][-1])
    if len(vals) > len(ms):
        raise SystemExit(f"{key}: {len(vals)} values but only {len(ms)} months from {start} to {D['months'][-1]}")
    changed = 0
    for m, v in zip(ms, vals):
        if v is None:
            continue
        i = idx[m]
        if D[key][i] != v:
            changed += 1
        D[key][i] = v
    return changed, len(vals), ms[len(vals) - 1] if vals else None


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    data = json.load(open(sys.argv[1]))
    through = data["through"]
    pulled = datetime.date.fromisoformat(data["pulled"])
    pages = sorted(glob.glob(os.path.join(ROOT, "*", "index.html"))) + sorted(glob.glob(os.path.join(ROOT, "zh", "*", "index.html")))
    report = []
    for f in pages:
        rel = os.path.relpath(f, ROOT)
        slug = rel.split(os.sep)[-2]
        if slug == "zh":
            continue
        t = open(f, encoding="utf-8").read()
        m = re.search(r"const D = (\{.*?\});\n", t)
        if not m:
            continue
        D = json.loads(m.group(1))
        old_through = D["months"][-1]
        # extend months
        for mo in months_between(old_through, through)[1:]:
            D["months"].append(mo)
            for k in D:
                if k != "months":
                    D[k].append(None)
        notes = []
        city = data.get(slug)
        if city:
            for metric, s in city["series"].items():
                key = CITY_KEYS[metric]
                ch, n, last = update_series(D, key, city["from"], parse(s, metric))
                notes.append(f"{metric}:{n}→{last} ({ch} chg)")
        if data.get("mls"):
            for metric, s in data["mls"]["series"].items():
                update_series(D, MLS_KEYS[metric], data["mls"]["from"], parse(s, metric))
        missing = [k for k in D if k not in ("months", "last_m") and D[k][-1] is None]
        t = t[:m.start(1)] + json.dumps(D, separators=(",", ":")) + t[m.end(1):]

        # fixed-pattern month stamps
        if old_through != through:
            oE, nE, oZ, nZ = en_month(old_through), en_month(through), zh_month(old_through), zh_month(through)
            reps = [
                (f"Data through <b>{oE}</b>", f"Data through <b>{nE}</b>"),
                (f"data through {oE}", f"data through {nE}"),
                (f"comparison data through {oE}", f"comparison data through {nE}"),
                (f"The CRMLS line runs through {oE}.", f"The CRMLS line runs through {nE}."),
                (f"January 2023 to {oE}", f"January 2023 to {nE}"),
                (f"数据截至 <b>{oZ}</b>", f"数据截至 <b>{nZ}</b>"),
                (f"数据截至{oZ}", f"数据截至{nZ}"),
                (f"2023年1月至{oZ}", f"2023年1月至{nZ}"),
            ]
            for a, b in reps:
                t = t.replace(a, b)
            # seasonality table closings window = last 36 months
            w0 = months_between("2000-01", through)[-36]
            t = re.sub(r"Closings averaged over \w+ \d{4} to \w+ \d{4}\.", f"Closings averaged over {en_month(w0)} to {nE}.", t)
            t = re.sub(r"成交量为\d{4}年\d{1,2}月至\d{4}年\d{1,2}月的月平均值", f"成交量为{zh_month(w0)}至{nZ}的月平均值", t)
        t = re.sub(r"Pulled <b>[A-Z][a-z]+ \d{1,2}, \d{4}</b>", f"Pulled <b>{en_date(pulled)}</b>", t)
        t = re.sub(r"Data pulled [A-Z][a-z]+ \d{1,2}, \d{4}", f"Data pulled {en_date(pulled)}", t)
        t = re.sub(r"更新于 <b>\d{4}年\d{1,2}月\d{1,2}日</b>", f"更新于 <b>{zh_date(pulled)}</b>", t)
        t = re.sub(r"数据提取于\d{4}年\d{1,2}月\d{1,2}日", f"数据提取于{zh_date(pulled)}", t)
        open(f, "w", encoding="utf-8").write(t)
        report.append(f"{rel}: {old_through}→{through}; " + ("; ".join(notes) if notes else "no city data") +
                      (f"; STILL NULL for {through}: {', '.join(missing)}" if missing else ""))
    print("\n".join(report))


if __name__ == "__main__":
    main()
