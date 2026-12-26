# FTQC Atlas

[Open FTQC Atlas](https://ftqc-outreach.github.io/ftqc-atlas/)

FTQC Atlas organises research in fault-tolerant quantum computing by the role of time in **Codes**, the tasks performed by **Protocols**, and the objects studied in **Systems**. Its bibliography covers work from 1996 onwards. The first collection of papers is under review.

## Website

GitHub Pages serves the static files in `docs/` on `main`. Open `docs/index.html` to browse the site locally. The pages have no external runtime dependencies.

- Edit `layout.html` for the shared navigation and `build.py` for the individual pages.
- Edit `docs/atlas.css` and `docs/search.js` for styles and search.
- The two WebP sizes share an original AI-generated mountain landscape. The large version is an upscale of the 1672 × 941 image.
- Edit `content/taxonomy.json` to revise categories. Keep branch IDs stable so bookmarks still work.

## Build and check

Run with Python 3.10 or later, using only the standard library. The single-file edition is optional.

```sh
python3 build.py
python3 check.py
python3 standalone.py FTQC-Atlas.html
python3 check.py FTQC-Atlas.html
```

Commit regenerated pages with their source changes. The checks cover links, local assets, search destinations and duplicate anchors.

## Adding reviewed research

A review export contains `taxonomy.json`, `papers.csv` and `results.csv`. The two CSV header rows follow these formats.

```csv
id,year,credit,title,submitted,doi,metadata
id,paper,branch,also,evidence,topic,finding,scope,locator
```

A research result references a paper by arXiv identifier. Its primary branch holds the entry. Secondary branches, the paper index and search point to that same entry. A paper may contribute multiple results.

Import a complete, reviewed export into `content/results.json` before rebuilding. The importer validates the relationships and topic IDs. Scientific review takes place separately.

```sh
python3 import_review.py --approved path/to/review-export
python3 build.py
python3 check.py
```
