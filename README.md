# SGV Markets

Selling SGV market report pages, served at https://reports.selling-sgv.com/

- `index.html`: hub page listing every city
- `arcadia/index.html`: Arcadia single-family market report
- `zh/arcadia/index.html`: Arcadia report, Simplified Chinese (toggle from the English page)
- `alhambra/index.html`: Alhambra single-family market report
- `altadena/index.html`: Altadena single-family market report
- `monrovia/index.html`: Monrovia single-family market report
- `montebello/index.html`: Montebello single-family market report
- `monterey-park/index.html`: Monterey Park single-family market report
- `pasadena/index.html`: Pasadena single-family market report
- `rosemead/index.html`: Rosemead single-family market report
- `san-gabriel/index.html`: San Gabriel single-family market report
- `san-marino/index.html`: San Marino single-family market report
- `sierra-madre/index.html`: Sierra Madre single-family market report
- `south-pasadena/index.html`: South Pasadena single-family market report
- `temple-city/index.html`: Temple City single-family market report

Data: California Regional Multiple Listing Service via InfoSparks, refreshed monthly.

## Monthly refresh

See `REFRESH.md`. Tools live in `tools/`: `links.json` (InfoSparks link IDs), `apply_data.py` (updates every page's data and date stamps from a month's pulled data in `tools/data/`), `stats.py` (figures for the copy), `check_pages.py` (render and sanity checks).
