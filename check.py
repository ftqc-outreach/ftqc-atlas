"""Verify the published pages, search destinations and offline file without a server."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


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
            if option:
                self.urls.append(option.strip().split()[0])
        self.catalogue = key == "catalogue"

    def handle_data(self, data):
        if self.catalogue:
            self.urls.extend(row[0] for row in json.loads(data))
            self.catalogue = False


def check(files):
    pages = {file: Audit(file) for file in files}
    count = 0
    for path, doc in pages.items():
        for url in doc.urls:
            if url.startswith(("data:", "https://arxiv.org/abs/")):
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


check(Path(__file__).parent.joinpath("docs").glob("*.html"))
if len(sys.argv) > 1:
    check([Path(sys.argv[1])])
