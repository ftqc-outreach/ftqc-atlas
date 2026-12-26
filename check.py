"""Verify the published pages, search destinations and offline file without a server."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree


class Audit(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.urls = set(), []
        self.catalogue = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        key = attrs.get("id")
        if key:
            assert key not in self.ids, f"Duplicate id {key}"
            self.ids.add(key)
        for field in ("href", "src"):
            if field in attrs:
                self.urls.append(attrs[field])
        for option in attrs.get("srcset", "").split(","):
            if option and not attrs.get("srcset", "").startswith("data:"):
                self.urls.append(option.strip().split()[0])
        self.catalogue = key in ('catalogue', 'offline-data')

    def handle_data(self, data):
        if self.catalogue:
            self.urls.extend(row[0] for row in json.loads(data))
            self.catalogue = False


def check(files):
    pages = {file: Audit(file) for file in files}
    for file, page in pages.items():
        if file.name == 'index.html' and len(pages)>1:
            raw = (file.parent/'lookup.js').read_text(encoding='utf-8')
            page.urls.extend(r[0] for r in json.loads(raw.removeprefix('ftqcLookup(').removesuffix(')')))
    count = 0
    for path, doc in pages.items():
        for url in doc.urls:
            if url.startswith(("data:", "https://arxiv.org/abs/")):
                continue
            if url in ('https://arxiv.org/pdf/2404.16728#page=6', 'https://qc-outreach.github.io/rewrite-zoo/',
                       'https://github.com/ftqc-outreach/ftqc-atlas', 'https://sarahmengli.com/'):
                continue
            link = urlsplit(url)
            assert not link.scheme and not link.netloc, url
            dest = path.parent / link.path if link.path else path
            assert dest.is_file(), (path, url)
            if link.fragment:
                assert link.fragment in pages[dest].ids, (path, url)
            if len(pages) == 1:
                assert path == dest, f"Offline dependency on {url}"
            count += 1
    print(f"Verified {count} local references across {len(pages)} file(s)")


def check_illustrations(root):
    data = root / "content"
    figures = json.loads((data / "figures.json").read_text(encoding="utf-8"))
    topics = json.loads((data / "taxonomy.json").read_text(encoding="utf-8"))
    assert set(figures) == {b["id"] for layer in topics for b in layer["branches"]}
    routes = json.loads((data / "reading.json").read_text(encoding="utf-8"))
    pairs = [frozenset((a, b)) for ids in routes.values() for a, b in zip(ids, ids[1:])]
    assert len(set(pairs)) == len(pairs), "Duplicate reading link"
    for file in (data / "figures").glob("*.svg"):
        svg = ElementTree.parse(file).getroot()
        assert svg.get("role") == "img" and svg.get("aria-label") and svg.get("viewBox"), file
    for layer in topics:
        page = (root / "docs" / (layer["name"].lower() + ".html")).read_text(encoding="utf-8")
        for branch in layer["branches"]:
            key = branch["id"]
            item = figures[key]
            drawing = (data / "figures" / (key + ".svg")).read_text(encoding="utf-8")
            assert f'href="#result-{item["result"]}">{drawing}' in page, item
        assert page.count('class="feature-link"') == 1
    for slug in ("connections", "teleportation", "scale"):
        page = (root / "docs" / (slug + ".html")).read_text(encoding="utf-8")
        assert page.count('class="source"') == page.count('<svg xmlns=') == 3, slug
    home = (root / "docs/index.html").read_text(encoding="utf-8")
    assert 'Inspired by <a href="https://qc-outreach.github.io/rewrite-zoo/">Quantum Circuit Rewrite Zoo</a>.' in home


check_illustrations(Path(__file__).parent)
check(Path(__file__).parent.joinpath("docs").glob("*.html"))
if len(sys.argv) > 1:
    check([Path(sys.argv[1])])
