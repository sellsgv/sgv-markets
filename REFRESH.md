# Monthly refresh playbook

How to bring every Selling SGV market report up to the latest month. Written so a fresh session with no memory of past work can do it end to end. Follow it in order.

**Site:** https://reports.selling-sgv.com (GitHub Pages from `sellsgv/sgv-markets`, branch `main`, embedded in selling-sgv.com via Wix).
**Pages:** 13 English city reports (`<slug>/index.html`), the hub (`index.html`), and Chinese pages under `zh/` (currently `zh/arcadia/`).
**Data:** CRMLS via InfoSparks share links. IDs are in `tools/links.json` (master copy: Stan's "Market Reports for Website" Google Sheet). Single-family residential only.

## 0. Ground rules

- **Never invent a number.** Every figure in the copy comes from `tools/stats.py` output or the page's data. If a value is missing, say less, don't estimate.
- **Never invent contact details.** Phone is 626-696-0397, Jackie Lee, REALTOR®, CA DRE #02073304, Real Brokerage Technologies, Inc. These are already on every page; leave them alone.
- **Don't publish half-updated pages.** If a city's data for the new month is incomplete, leave that city on the previous month (don't put it in the data file) and report it.
- You can only fetch InfoSparks URLs that appear in your task instructions (or that you found on a fetched page). The full URL list is in the task prompt. Base: `https://crmls.stats.10kresearch.com/infoserv/s-v1/<id>`.

## 1. Pull the data

For each of the 14 columns (`mls` + 13 cities) and each metric except `total_closed` and `volume`:

1. WebFetch the share page. Ask for: page title (metric + geography), "Data is from" date, and the CSV download link. **Check the title matches the city and metric** you expect (the sheet could have a pasted-wrong link). The CSV link ID differs from the page ID.
2. WebFetch the CSV. Ask for: the "Data from" date and every monthly value from January 2023 through the last month, as one space-separated line exactly as written.
3. **Staleness:** InfoSparks often serves an old cached CSV (its "Data from" date is weeks old and the newest month is missing). Re-fetch with a cache-buster: `<csv>?v=1`, `?v=2`, ... Each round usually frees one or two files. Try up to ~20 rounds total per file, interleaving files. If it's still stale, that metric is unavailable this run.
4. The newest month should be the month that just ended. If InfoSparks has no data for it yet (pages generated today still end a month earlier), stop and report: the run should be retried a few days later.

Sanity-check values against last month's page data (`tools/stats.py <slug>` before applying): prior months should match or differ only slightly (revisions). A wildly different series means a wrong link or a transcription slip; re-fetch.

The `mls` column needs only `price, dom, mos, ppsf, pct, last`.

## 2. Apply the data

Write `tools/data/<YYYY-MM>.json` in the format documented at the top of `tools/apply_data.py` (values exactly as in the CSVs, `from: "2023-01"`). Then:

```
python3 tools/apply_data.py tools/data/<YYYY-MM>.json
```

It extends every page's data to the new month, applies revisions, updates the CRMLS lines, and updates the fixed-pattern date stamps ("Data through", "Pulled", footer dates, chart captions, seasonality table window), English and Chinese. Its output lists anything still null for the new month.

If a single metric for a city is missing (e.g. pending sales), the city can still be published: the chart line just ends a month early. Say so in that section's text, chart caption, and footer (see how Alhambra handled pending in November 2026 in git history: commit "Refresh Alhambra report to October 2026 data").

## 3. Rewrite the copy (every page)

The narrative is hand-written and month-specific. For each city run `python3 tools/stats.py <slug>`, and once `python3 tools/stats.py --all` for cross-city claims. Then edit the page's text in place (between `<main` and `</footer>`), updating **every** month-specific statement:

- Hero/pulse: verdict headline (seller's / balanced / buyer's by months supply: <4 seller, 4–6 balanced, >6 buyer), the months-supply paragraph (vs CRMLS latest month), gauge `aria-label`, the four tiles (12-mo median price + % chg, 12-mo sale-to-original-list + CRMLS 12-mo, 12-mo price/sqft + % chg, latest days on market + prior month + CRMLS latest).
- Six chapters (ids c1–c6, charts ch-price, ch-ppsf, ch-flow, ch-mos, ch-pct, ch-season; order varies by city, keep the city's order unless the story clearly changed). Each chapter's headline should state that chapter's current finding.
- FAQ (6 Q&As), and anything in the CTA that references numbers.
- Re-check comparative claims ("highest in our reports", "since at least 2023", "fewest since…") against the data every month; they expire. Cross-city claims must use the "--all" output and say "in our reports".
- Revisit open threads from last month's copy (e.g. "we will watch whether November confirms…") and resolve them.
- The seasonality chapter (2023–2025 averages) only changes when the window changes; leave it unless needed.

**Voice and style** (Jackie Lee / Selling SGV): plain, direct sentences; no hype, no em dashes, no exclamation marks. Explain what a number means for a buyer or seller. Small samples: when a month has few sales, say so ("on just 5 sales") and lean on 12-month figures. Prefer "about" with rounded figures in prose ($1.87 million, 4.8 months). Use "single-family" where it matters. Keep each paragraph roughly the length it was.

**Chinese pages (`zh/<slug>/`)**: same data, Simplified Chinese copy. Rewrite to match the new English copy (natural Chinese real-estate terms: 托管, 库存月数, 卖方市场/买方市场/平衡市场, 成交价/原始挂牌价, 每平方英尺价格). Prices in 万 format ($187万). Headings use `<wbr>` at phrase boundaries (the CSS uses `word-break:keep-all`), so add `<wbr>` in new headings.

**Chart ranges:** if new values fall outside a chart's range, adjust in the page script: price `yMin`, ch-pct `yMin/yMax`, seasonality `lo/hi` and its tick array. The checks and screenshots will show clipping.

## 4. Hub (`index.html`)

- `Latest data <b>Month YYYY</b>` stamp.
- Featured city panel (Arcadia): months supply, median price, sale vs list, days on market, and the short blurb.
- Each city card's `meta:"X.X months of supply · Seller's market|Balanced|Buyer's market"` in the `CITIES` array.

## 5. Check

```
python3 tools/check_pages.py
```

Fix every reported problem (overflow, JS errors, nulls, stale month text). Then look at a sample of the screenshots in `tools/_shots/` (desktop + phone for at least 3 cities and the zh page) for clipped axes or colliding labels. Grep each page's body for the previous month's name to catch stale phrases the checker missed. Re-read every changed number against the stats output.

## 6. Publish

```
git add -A
git commit -m "Monthly refresh: data through <Month YYYY>"   # plus the attribution lines your instructions give
git fetch origin main && git rebase origin/main && git push origin HEAD:main
```

GitHub Pages updates within a minute or two. Nothing needs to change in Wix.

## 7. Report back

A short summary for Stan: which cities moved between seller's / balanced, notable shifts (biggest changes in sale-to-list, supply, prices), anything held back or missing (stale InfoSparks files: list the exact share links that need him to open them and click the CSV icon), and anything you weren't sure about.

## Page anatomy (for reference)

- Each page is self-contained HTML: inline CSS, the text, then one `<script>` whose first line is `const D = {...};` (the data: `months` from 2021-01, city series `price_a dom_a ppsf_a pct_a last_a new active pending closed mos`, CRMLS series `price_m dom_m ppsf_m pct_m last_m mos_m`). Charts start at 2023-01 (`start:24`) and use 3-month rolling averages for price and price/sqft.
- New city or new Chinese page: copy an existing page as the shell, replace the body and data, and the city name in the script (series names, aria labels). For Chinese, start from `zh/arcadia/index.html`. Add the hreflang links and the EN/中文 toggle on both language versions.
