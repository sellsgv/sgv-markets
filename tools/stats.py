#!/usr/bin/env python3
"""Print the figures the report copy is written from, computed straight from a page's embedded data.

Usage:  python3 tools/stats.py arcadia          # one city
        python3 tools/stats.py --all            # cross-city table (for "highest in our reports" type claims)

Every number quoted in a page's copy should come from this output (or the raw D arrays), never estimated.
"""
import json, re, sys, os, glob, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(slug):
    t = open(os.path.join(ROOT, slug, "index.html"), encoding="utf-8").read()
    return json.loads(re.search(r"const D = (\{.*?\});\n", t).group(1))


def mean(a):
    a = [x for x in a if x is not None]
    return sum(a) / len(a) if a else None


def r(v, n=1):
    return None if v is None else round(v, n)


def city_stats(D):
    M = D["months"]
    L, P = slice(-12, None), slice(-24, -12)
    cur = M[-1]
    y, mo = int(cur[:4]), int(cur[5:])
    ytd = lambda k, yr: sum(v for m, v in zip(M, D[k]) if m.startswith(str(yr)) and int(m[5:]) <= mo and v is not None)
    yr_avg = lambda k, yr: r(mean([v for m, v in zip(M, D[k]) if m.startswith(str(yr))]))
    last3 = lambda k, off=0: [v for v in D[k][len(M) - 3 - off:len(M) - off]]
    out = {"through": cur}
    for k, lab in [("price_a", "median price"), ("ppsf_a", "price/sqft"), ("pct_a", "% of original list"), ("last_a", "% of final list")]:
        a, b = mean(D[k][L]), mean(D[k][P])
        out[lab] = {"12mo_avg": r(a), "prior_12mo_avg": r(b), "chg_pct": r((a / b - 1) * 100) if a and b else None,
                    "years": {yr: yr_avg(k, yr) for yr in range(2023, y)},
                    "last_3_months": last3(k), "same_3_months_last_year": last3(k, 12),
                    "this_year_months": [v for m, v in zip(M, D[k]) if m.startswith(str(y))]}
    out["% of original list"]["months_at_or_above_100_of_12"] = sum(1 for v in D["pct_a"][L] if v is not None and v >= 100)
    pm = mean(D["price_m"][L])
    out["vs CRMLS"] = {"price_ratio_12mo": r(out["median price"]["12mo_avg"] / pm, 2) if pm else None,
                       "crmls_price_12mo": r(pm, 0), "crmls_ppsf_12mo": r(mean(D["ppsf_m"][L]), 0),
                       "crmls_pct_12mo": r(mean(D["pct_m"][L])), "crmls_latest": {k: D[k][-1] for k in ("price_m", "dom_m", "mos_m", "ppsf_m", "pct_m")}}
    for k in ("new", "pending", "closed"):
        out[k] = {"ytd": {yr: ytd(k, yr) for yr in range(2023, y + 1)}, "last_3": sum(v or 0 for v in last3(k)),
                  "same_3_last_year": sum(v or 0 for v in last3(k, 12)), "latest": D[k][-1],
                  "12mo_range": [min(v for v in D[k][L] if v is not None), max(v for v in D[k][L] if v is not None)]}
    act = [(v, m) for m, v in zip(M, D["active"]) if m >= "2023" and v is not None]
    out["active"] = {"latest": D["active"][-1], "year_ago": D["active"][-13], "max_since_2023": max(act), "min_since_2023": min(act),
                     "this_year": [v for m, v in zip(M, D["active"]) if m.startswith(str(y))]}
    mos = [(v, m) for m, v in zip(M, D["mos"]) if m >= "2023" and v is not None]
    out["months supply"] = {"latest": D["mos"][-1], "prior_month": D["mos"][-2], "year_ago": D["mos"][-13],
                            "max_since_2023": max(mos), "min_since_2023": min(mos),
                            "last_14": list(zip(M[-14:], D["mos"][-14:]))}
    out["days on market"] = {"latest": D["dom_a"][-1], "prior_month": D["dom_a"][-2],
                             "12mo_median": st.median([v for v in D["dom_a"][L] if v is not None]),
                             "prior_12mo_median": st.median([v for v in D["dom_a"][P] if v is not None])}
    yrs = [(m, i) for i, m in enumerate(M) if "2023" <= m < "2026"]
    seas = {}
    for k in range(12):
        idx = [i for m, i in yrs if int(m[5:]) == k + 1]
        pv = [D["pct_a"][i] for i in idx if D["pct_a"][i] is not None]
        dv = sorted(D["dom_a"][i] for i in idx if D["dom_a"][i] is not None)
        cv = [D["closed"][i] for i in idx if D["closed"][i] is not None]
        seas[MON[k]] = {"pct_avg": r(mean(pv)), "dom_median": dv[len(dv) // 2] if dv else None, "closed_avg": r(mean(cv))}
    out["seasonality 2023-2025 (by closing month)"] = seas
    return out


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--all":
        rows = []
        for f in sorted(glob.glob(os.path.join(ROOT, "*", "index.html"))):
            slug = f.split(os.sep)[-2]
            if slug == "zh":
                continue
            s = city_stats(load(slug))
            rows.append((slug, s["median price"]["12mo_avg"], s["price/sqft"]["12mo_avg"], s["% of original list"]["12mo_avg"],
                         s["months supply"]["latest"], s["days on market"]["latest"], s["active"]["latest"]))
        print(f"{'city':16}{'price12':>12}{'ppsf12':>8}{'pct12':>7}{'mos':>6}{'dom':>6}{'active':>8}")
        for row in rows:
            print(f"{row[0]:16}{row[1]:>12,.0f}{row[2]:>8.0f}{row[3]:>7.1f}{row[4]:>6}{row[5]:>6}{row[6]:>8}")
        for i, lab in [(2, "price/sqft"), (3, "% of original list"), (4, "months supply")]:
            srt = sorted(rows, key=lambda x: -x[i])
            print(f"\nRank by {lab}: " + ", ".join(f"{x[0]} {x[i]}" for x in srt))
        return
    print(json.dumps(city_stats(load(sys.argv[1])), indent=1, default=str))


if __name__ == "__main__":
    main()
