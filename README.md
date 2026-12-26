# FTQC Atlas

[Open FTQC Atlas](https://ftqc-outreach.github.io/ftqc-atlas/)

FTQC Atlas organises research in fault-tolerant quantum computing by the role of time in **Codes**, the tasks performed by **Protocols**, and the objects studied in **Systems**. Its bibliography covers work from 1996 onwards. The first edition contains 306 results from 289 papers.

Curated by [Sarah Meng Li](https://sarahmengli.com/) and ChatGPT Astra 6.3.

## Website

GitHub Pages serves the static files in `docs/` on `main`. Open `docs/index.html` to browse the site locally. The pages have no external runtime dependencies.

- Edit `layout.html` for the shared navigation and `build.py` for the individual pages.
- Edit `docs/atlas.css`, `docs/navigation.js` and `docs/search.js` for styles, menus and search. `docs/lookup.js` is generated and loads on the first search.
- The cover uses separate AI-generated landscape and portrait compositions. The 3840 × 2160 and 1440 × 2560 AVIFs are scaled exports of the 1672 × 941 and 941 × 1672 originals. WebP provides fallbacks.
- `content/catalogue.json` holds the featured results, aliases and version references. The search tests use the current edition as a baseline.
- Edit `content/taxonomy.json` to revise categories. Keep branch IDs stable so bookmarks still work.

## Illustrations and further reading

- Each branch in Codes, Protocols and Systems has one example in `content/figures.json`. Its key selects a labelled SVG in `content/figures/` and its result ID must belong to that branch. Keep drawings self-contained, with a viewBox and an accessible name. The builder embeds them only on pages that use them.
- `content/reading.json` lists result IDs under short research themes. Each adjacent pair links in both directions inside the expanded entries. The links group related work without implying a citation, priority or identical experimental conditions. New papers can enter the catalogue before a curator places them on a reading list.
- The three comparisons in `build.py` use the same illustrations and results. Each panel links directly to the result and the result links back. Run the build from a full checkout, including both content subdirectories and files. The single-file edition includes all diagrams.

## Build and check

Run with Python 3.10 or later, using only the standard library. The single-file edition is optional.

```sh
python3 build.py
python3 check.py
node test-search.cjs  # optional ranking tests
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
node test-search.cjs  # optional ranking tests
```
